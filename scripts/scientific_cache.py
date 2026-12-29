#!/usr/bin/env python3
"""Private, non-authoritative reuse controls. No network, credentials or approvals.

Immutable public bytes require independently pinned hashes. Project-specific
search reuse points to original local export + receipt; it never duplicates
the source transcript or manufactures a fresh search event.
"""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from methodology_snapshot import PINNED_CORPUS, CATALOG_SHA256
from methodology_receipt import source_pins
from transaction_coordinator import MGMT, project_binding, matrix_stage_state, require_no_conflict

SCHEMA = "RC7_PRIVATE_SEARCH_REUSE_V1"
TTL_HOURS = 24
EMPTY_TTL_HOURS = 1
MAX_ENTRY = 1_000_000
MAX_BLOB = 24_000_000
MAX_ITEMS = 1000
MAX_TOTAL_BYTES = 128_000_000
SEARCH_FIELDS = ("title","doi","authors","year","source","source_id","journal","document_type","language","landing_url")
CONNECTOR_CONTRACT_SHA256 = "de3d0eab5f474b34a750be43ba83daf1ec3cd0821573db6fb733b2b71203893e"
PROVIDERS = {"openalex","crossref","semantic_scholar"}
SHA = re.compile(r"[a-f0-9]{64}\Z")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()


def private_dir(path, root=None):
    p=Path(path).absolute()
    if not p.is_dir() or p.is_symlink() or p.resolve()!=p:
        raise ValueError("CACHE_REQUIRES_EXISTING_AUTHORIZED_PRIVATE_DIRECTORY")
    if os.name!="nt" and p.stat().st_mode & 0o077:
        raise ValueError("CACHE_DIRECTORY_MUST_BE_PRIVATE")
    if root is not None:
        r=Path(root).resolve()
        stage=matrix_stage_state(r)
        original=Path(stage["root"]).resolve() if stage else r
        if any(p==q or p.is_relative_to(q) or q.is_relative_to(p) for q in (r,original)):
            raise ValueError("CACHE_OUTSIDE_CANONICAL_PROJECT_REQUIRED")
    return p


def read_bytes(p, cap):
    p=Path(p)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>cap:
        raise ValueError("CACHE_ARTIFACT_UNSAFE_OR_OVERSIZED")
    with p.open("rb") as f:
        raw=f.read(cap+1)
    if len(raw)>cap: raise ValueError("CACHE_ARTIFACT_OVERSIZED")
    return raw


def publish(p, raw, *, replace=False):
    # Cache writes are private and atomic. Explicitly reject symlink targets.
    if p.is_symlink(): raise ValueError("CACHE_SYMLINK_BLOCKED")
    fd,temp=tempfile.mkstemp(prefix=".reuse-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        if replace:
            os.replace(temp,p)
        else:
            try: os.link(temp,p)
            except FileExistsError:
                if read_bytes(p,len(raw))!=raw: raise ValueError("CACHE_CONCURRENT_CONTENT_CONFLICT")
    finally:
        Path(temp).unlink(missing_ok=True)


def room(directory, new_size):
    # Conservative bounded private store; no automatic deletion.
    files=list(directory.iterdir())
    return (len(files)<MAX_ITEMS and
            sum(f.stat().st_size for f in files if f.is_file() and not f.is_symlink())+new_size<=MAX_TOTAL_BYTES)


class PinnedBytes:
    def __init__(self,directory):
        self.path=private_dir(directory)
        self.cache_hits=0
        self.upstream_fetch_calls=0
        self.upstream_bytes=0
        self.cache_bytes=0
        self.not_stored=0

    def wrap(self, fetch):
        def get(ref,path,cap):
            expected=None
            if ref==PINNED_CORPUS:
                expected=CATALOG_SHA256.get(path)
                if not expected:
                    pin=source_pins().get(path)
                    # Excluded records never enter cache.
                    if pin and pin[3]: expected=pin[2]
            if expected:
                dest=self.path/f"public-{ref}-{expected}.cache"
                if dest.exists() or dest.is_symlink():
                    data=read_bytes(dest,min(cap,MAX_BLOB))
                    if digest(data)!=expected:
                        raise ValueError("PINNED_CACHE_DIGEST_MISMATCH")
                    self.cache_hits+=1;self.cache_bytes+=len(data)
                    return data
            self.upstream_fetch_calls+=1
            data=fetch(ref,path,cap)
            if not isinstance(data,bytes) or len(data)>cap:
                raise ValueError("CACHE_UPSTREAM_RESPONSE_INVALID")
            self.upstream_bytes+=len(data)
            if expected:
                if digest(data)!=expected: raise ValueError("PINNED_CACHE_ORIGIN_DIGEST_MISMATCH")
                if len(data)<=MAX_BLOB and room(self.path,len(data)):
                    try: publish(dest,data)
                    except OSError: self.not_stored+=1
                else: self.not_stored+=1
            return data
        return get

    def stats(self):
        return {"cache_hits":self.cache_hits,"upstream_fetch_calls":self.upstream_fetch_calls,
                "cache_bytes":self.cache_bytes,"upstream_bytes":self.upstream_bytes,
                "not_stored_capacity":self.not_stored,"pinned_corpus":PINNED_CORPUS}


def scope(root, provider, query, limit, intent, *, commit_local=False):
    root=Path(root).resolve()
    require_no_conflict(root)
    if provider not in PROVIDERS or not isinstance(query,str) or not query.strip() or len(query)>600 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("SEARCH_SCOPE_INVALID")
    if intent not in {"DISCOVERY","COUNTER_EVIDENCE","REPLICATION","UPDATE"}:
        raise ValueError("SEARCH_INTENT_INVALID")
    # Configuration may change for unrelated UI/task reasons; scope binds
    # project identity, actual method profile and protocol, not changing logs.
    config=json.loads(read_bytes(root/MGMT/"PROJECT_CONFIG.json",MAX_ENTRY))
    profile=read_bytes(root/MGMT/"METHOD_PROFILE.json",MAX_ENTRY)
    protocol=read_bytes(root/MGMT/"PROTOCOLO.md",MAX_ENTRY)
    identity=digest(canonical({k:config.get(k) for k in
                      ("project_name","created","research_input","google_drive_workspace_url",
                       "storage_mode","fallback_authorized","fallback_authorized_by")}))
    # Version of the actual connector logic, not merely release label.
    source=Path(__file__).with_name("bibliographic_connectors.py")
    connector=CONNECTOR_CONTRACT_SHA256
    # Gemini Web omits the network helper. The pinned contract remains
    # shared, allowing read-only local reuse with the same verified profile.
    if source.exists() or source.is_symlink():
        if digest(read_bytes(source,MAX_ENTRY))!=connector:
            raise ValueError("CONNECTOR_CONTRACT_CHANGED_REBUILD_CACHE_PROFILE")
    return {"schema":SCHEMA,"project_binding":project_binding(root),"identity_sha256":identity,
            "method_sha256":digest(profile),"protocol_sha256":digest(protocol),
            "provider":provider,"literal_query_sha256":digest(query.encode()),
            "limit":limit,"intent":intent,"provider_contract_sha256":connector,
            "commit_local":bool(commit_local),"filters":"PROVIDER_DEFAULT_BOUNDED_METADATA"}


def key_for(s): return digest(canonical(s))


def _time(value):
    result=datetime.fromisoformat(value)
    if result.tzinfo is None: raise ValueError("CACHE_TIMESTAMP_OFFSET_REQUIRED")
    return result.astimezone(timezone.utc)


def artifact(path, expected_sha, cap=16_000_000):
    """Verify exact retained bytes; a match proves neither reading nor appraisal."""
    if not isinstance(expected_sha,str) or not SHA.fullmatch(expected_sha):
        raise ValueError("ARTIFACT_DIGEST_REQUIRED")
    p=Path(path)
    raw=read_bytes(p,cap)
    if digest(raw)!=expected_sha: raise ValueError("RETAINED_ARTIFACT_CHANGED")
    return {"sha256":expected_sha,"bytes":len(raw),"status":"EXACT_BYTES_MATCH",
            "scientific_validation":False,"source_reading_verified":False}


def _receipt(root, rel, expected, s, query):
    import csv, io
    root=Path(root).resolve()
    p=root/rel
    if (Path(rel).is_absolute() or ".." in Path(rel).parts or p.resolve()!=p or
        not p.resolve().is_relative_to(root) or p.name!="retrieval_receipt.json"):
        raise ValueError("CACHE_RECEIPT_OUTSIDE_PROJECT")
    raw=read_bytes(p,MAX_ENTRY)
    if digest(raw)!=expected: raise ValueError("CACHE_RECEIPT_CHANGED")
    r=json.loads(raw)
    if (r.get("reuse_scope")!=s or r.get("provider")!=s["provider"] or
        r.get("literal_query")!=query or r.get("search_intent")!=s["intent"] or
        r.get("status")!="COMPLETE" or r.get("error_code") is not None or
        r.get("kind")!="LOCAL_EXECUTION_RECORD_NOT_INDEPENDENT_PROVIDER_RECEIPT" or
        r.get("coverage_scope")!="BOUNDED_PROVIDER_RESPONSE_NOT_EXHAUSTIVE_LITERATURE" or
        r.get("scientific_validation") is not False or
        r.get("export_file")!=s["provider"]+"_metadata.csv" or
        type(r.get("records_received")) is not int or not 0<=r["records_received"]<=s["limit"] or
        type(r.get("pages_received")) is not int or r["pages_received"]<1):
        raise ValueError("CACHE_RECEIPT_SCOPE_OR_COMPLETENESS_MISMATCH")
    export=p.parent/r["export_file"]
    proof=artifact(export,r["export_sha256"])
    raw_export=read_bytes(export,16_000_000)
    if digest(raw_export)!=proof["sha256"]: raise ValueError("CACHE_EXPORT_CHANGED_DURING_READ")
    reader=csv.DictReader(io.StringIO(raw_export.decode("utf-8-sig")))
    rows=list(reader)
    if reader.fieldnames!=list(SEARCH_FIELDS) or len(rows)!=r["records_received"] or any(None in row or None in row.values() for row in rows):
        raise ValueError("CACHE_EXPORT_SCHEMA_MISMATCH")
    return p,r,export


def _registered(root, receipt, export, registered):
    import matrix_workspace as mx
    root=Path(root).resolve()
    if not isinstance(registered,dict) or set(registered)!={"Search_ID","Trace_ID"}: return False
    sid,tid=registered.get("Search_ID"),registered.get("Trace_ID")
    if not (isinstance(sid,str) and re.fullmatch(r"SEARCH-API-[0-9]{6,8}",sid) and
            isinstance(tid,str) and re.fullmatch(r"TRACE-API-[0-9]{6,8}",tid)): return False
    require_no_conflict(root)
    files=[f"{MGMT}/{name}" for name in ("02_Search_Log.csv","13_Traceability_Log.csv","03_Screening.csv")]
    if mx.projection_required(root):
        p=mx.workbook_path(root)
        if any((root/rel).exists() or (root/rel).is_symlink() for rel in mx.schema()): return False
        h=mx.digest(p); data=mx.read_workbook(p)
        if mx.digest(p)!=h: return False
    else:
        h={rel:mx.digest(root/rel) for rel in files}
        data={rel:mx.read_csv(root/rel,mx.schema()[rel]) for rel in files}
        if any(mx.digest(root/rel)!=v for rel,v in h.items()): return False
    sr,tr,screen=[[dict(zip(mx.schema()[rel],r)) for r in data[rel]] for rel in files]
    searchrows=[r for r in sr if r["Search_ID"]==sid]
    traces=[r for r in tr if r["Trace_ID"]==tid]
    records=[r for r in screen if r["Search_ID"]==sid]
    if len(searchrows)!=1 or len(traces)!=1 or len(records)!=receipt["records_received"]: return False
    s,t=searchrows[0],traces[0]
    import csv, io
    exported=list(csv.DictReader(io.StringIO(read_bytes(export,16_000_000).decode("utf-8-sig"))))
    from collections import Counter
    if Counter((r["Other_identifier"],r["DOI"]) for r in records)!=Counter((r["source_id"],r["doi"]) for r in exported):
        return False
    return (s["Status"]=="COMPLETE" and s["Literal_query"]==receipt["literal_query"] and
            s["Database_or_source"]==receipt["provider"] and s["Date"]==receipt["executed_at"] and
            s["Export_file_or_URL"]==export.relative_to(root).as_posix() and
            s["Records_exported"]==str(receipt["records_received"]) and
            f'Export_SHA256={receipt["export_sha256"]};' in s["Notes"] and
            t["Related_Search_IDs"]==sid and t["Action_type"]=="BIBLIOGRAPHIC_METADATA_RETRIEVAL" and
            f'LocalExport_SHA256={receipt["export_sha256"]};' in t["Notes"])

def register(directory,root,s,query,receipt_path,*,registered=None,now=None):
    # Only ordinary discovery is eligible; updates, replication and counter-
    # evidence require their own search. No partials or failed responses.
    if s["intent"]!="DISCOVERY": return False
    d=private_dir(directory,root)
    root=Path(root).resolve()
    original=Path(receipt_path).absolute()
    if original.is_symlink() or original.resolve()!=original: return False
    p=original.resolve()
    if not p.is_relative_to(root): return False
    if scope(root,s["provider"],query,s["limit"],s["intent"],commit_local=s["commit_local"])!=s:
        return False
    try:
        sha=digest(read_bytes(p,MAX_ENTRY))
        _,rec,_=_receipt(root,p.relative_to(root).as_posix(),sha,s,query)
        _time(rec["executed_at"])
        if s["commit_local"]:
            if not registered or not _registered(root,rec,p.parent/rec["export_file"],registered): return False
    except (ValueError,OSError,TypeError,KeyError): return False
    entry={"schema":SCHEMA,"scope":s,"receipt":p.relative_to(root).as_posix(),"receipt_sha256":sha,"registered":registered if s["commit_local"] else None}
    raw=canonical(entry)
    if not room(d,len(raw)): return False
    try: publish(d/f"search-{key_for(s)}.json",raw,replace=True)
    except (OSError,ValueError): return False
    return True


def lookup(directory,root,s,query,*,now=None):
    if s["intent"]!="DISCOVERY":
        return {"status":"FRESH_SEARCH_REQUIRED","reason":"EXPLICIT_FRESH_INTENT"}
    d=private_dir(directory,root)
    fresh_scope=scope(root,s["provider"],query,s["limit"],s["intent"],commit_local=s["commit_local"])
    if fresh_scope!=s: return {"status":"MISS","reason":"SCOPE_CHANGED"}
    p=d/f"search-{key_for(s)}.json"
    if not p.exists() and not p.is_symlink(): return {"status":"MISS","reason":"NO_EXACT_SCOPE"}
    try:
        e=json.loads(read_bytes(p,MAX_ENTRY))
        if e.get("schema")!=SCHEMA or e.get("scope")!=s: raise ValueError("CACHE_SCOPE_MISMATCH")
        receipt,r,export=_receipt(root,e["receipt"],e["receipt_sha256"],s,query)
        if s["commit_local"] and not _registered(root,r,export,e.get("registered")):
            return {"status":"MISS","reason":"CANONICAL_REGISTRATION_NOT_VERIFIED"}
        age=((now or datetime.now(timezone.utc))-_time(r["executed_at"])).total_seconds()
        ttl=(EMPTY_TTL_HOURS if r["records_received"]==0 else TTL_HOURS)*3600
        if age<0 or age>=ttl: return {"status":"MISS","reason":"EXPIRED_OR_FUTURE_TIMESTAMP"}
        if scope(root,s["provider"],query,s["limit"],s["intent"],commit_local=s["commit_local"])!=s:
            return {"status":"MISS","reason":"SCOPE_CHANGED_DURING_REUSE"}
        return {"status":"REUSED_LOCAL_EXPORT","provider":s["provider"],
                "original_execution_at":r["executed_at"],"records_received":r["records_received"],
                "reported_total":r["reported_total"],"original_receipt":str(receipt),
                "original_export":str(export),"export_sha256":r["export_sha256"],
                "network_called":False,"new_search_event":False,"project_registry_updated":False,
                "existing_registration":e.get("registered") if s["commit_local"] else None,
                "scientific_validation":False,"coverage_scope":r["coverage_scope"]}
    except (OSError,ValueError,KeyError,TypeError):
        return {"status":"MISS","reason":"STALE_OR_INVALID_LOCAL_PROOF"}


def similar(directory,root,s,query):
    """Scope-only cache candidates are not semantic equivalence.

    Inspect existing canonical search ledger via scientific_memory, which
    already implements lexical candidates and exact row references. No
    different literal query may bypass a new search automatically.
    """
    from scientific_memory import view
    return view(root,query=query,limit=5)

def history(root, query, *, provider=None, filters=None, intent="DISCOVERY", limit=5):
    """Bounded provider-neutral ledger lookup; never a verified cache hit.

    Historical native web searches lack a connector export receipt. Even an
    exact recorded query/source/filter match is only an original-record
    review candidate; do not replay or authenticate it here.
    """
    from scientific_memory import load, terms, row_digest
    from scientific_context import valid_id, _references
    import matrix_workspace as mx
    root=Path(root).resolve()
    if not isinstance(query,str) or not query.strip() or len(query)>800 or type(limit) is not int or not 1<=limit<=20:
        raise ValueError("HISTORY_QUERY_INVALID")
    if any(v is not None and (not isinstance(v,str) or len(v)>800) for v in (provider,filters)):
        raise ValueError("HISTORY_SCOPE_INVALID")
    if intent not in {"DISCOVERY","UPDATE","REPLICATION","COUNTER_EVIDENCE"}:
        raise ValueError("HISTORY_INTENT_INVALID")
    data,_,_,matrix,_=load(root)
    rel=f"{MGMT}/02_Search_Log.csv"
    trace_rel=f"{MGMT}/13_Traceability_Log.csv"
    qterms=terms(query)
    candidates=[]; seen=set(); trace_links={}
    for values in data[trace_rel]:
        if not any(values): continue
        row=dict(zip(mx.schema()[trace_rel],values))
        tid=row["Trace_ID"]
        if not valid_id(tid,"Trace_ID"): continue
        ids,bad=_references(row.get("Related_Search_IDs"),"Search_ID")
        if bad: continue
        for sid in ids: trace_links.setdefault(sid,set()).add(tid)
    for i,values in enumerate(data[rel],2):
        if not any(values): continue
        row=dict(zip(mx.schema()[rel],values)); sid=row["Search_ID"]
        if not valid_id(sid,"Search_ID") or sid in seen:
            raise ValueError("HISTORY_SEARCH_ID_INVALID_OR_DUPLICATE")
        seen.add(sid)
        exact=row["Literal_query"]==query
        overlap=qterms & terms(row["Literal_query"])
        if not exact and (not qterms or len(overlap)/len(qterms)<0.5): continue
        source_equal=provider is not None and row["Database_or_source"]==provider
        filters_equal=filters is not None and row["Filters"]==filters
        rank=0 if exact and source_equal and filters_equal else 1 if exact and source_equal else 2 if exact else 3 if source_equal else 4
        loc=f"{MGMT}/{matrix}#02_Search_Log" if matrix else rel
        original_status=row["Status"]
        safe_status=original_status if re.fullmatch(r"[A-Z][A-Z0-9_ -]{0,79}",original_status) else None
        ids=sorted(trace_links.get(sid,set()))
        result={"search_id":sid,"locator":loc,"row_at_read":i,"row_sha256":row_digest(row),
                "match":"EXACT_LITERAL" if exact else "LEXICAL_ONLY",
                "provider_match":source_equal if provider is not None else None,
                "filters_match":filters_equal if filters is not None else None,
                "recorded_status":safe_status,"trace_ids":ids[:10],"trace_count":len(ids),
                "original_records_required":True,"reuse_verified":False}
        candidates.append(((rank,-len(overlap),sid),result))
    matches=[v for _,v in sorted(candidates)]
    return {"schema":"RC7_PROVIDER_NEUTRAL_HISTORY_V1","status":"HISTORICAL_CANDIDATES_REVIEW_ORIGINAL" if matches else "NO_MATCH_NOT_PROOF_OF_ABSENCE",
            "intent":intent,"fresh_search_required":intent!="DISCOVERY",
            "query_sha256":digest(query.encode()),"matches":matches[:limit],
            "historical_search_count":len(seen),"matching_count":len(matches),"truncated":len(matches)>limit,
            "network_called":False,"new_search_event":False,"cache_hit":False,
            "automatic_search_suppression":False,"scientific_validation":False,
            "original_records_required":True,"canonical_state_modified":False}


def trace_reuse(root, trace_id, arguments_sha256):
    """Conservative prior local artifact reuse; no automatic scientific analysis.

    Only receipts bound to unchanged inputs (including method/protocol),
    actual executable version and arguments qualify. Older incomplete scope
    receipts remain candidates for manual review, not automatic hits.
    """
    import matrix_workspace as mx
    root=Path(root).resolve()
    require_no_conflict(root)
    if not re.fullmatch(r"TRACE-[0-9]{4,8}",trace_id or "") or not SHA.fullmatch(arguments_sha256 or ""):
        raise ValueError("TRACE_REUSE_SCOPE_INVALID")
    rel=f"{MGMT}/TRACE_RECEIPTS/{trace_id}.json"
    path=root/rel
    if path.resolve()!=path: raise ValueError("TRACE_PATH_UNSAFE")
    raw=read_bytes(path,MAX_ENTRY)
    receipt=json.loads(raw)
    trace_rel=f"{MGMT}/13_Traceability_Log.csv"
    if mx.projection_required(root):
        wb=mx.workbook_path(root)
        if any((root/r).exists() or (root/r).is_symlink() for r in mx.schema()): raise ValueError("DUPLICATE_AUTHORITY")
        h=mx.digest(wb)
        values=mx.read_workbook(wb)[trace_rel]
        if mx.digest(wb)!=h: raise ValueError("WORKBOOK_CHANGED")
    else:
        p=root/trace_rel;h=mx.digest(p)
        values=mx.read_csv(p,mx.schema()[trace_rel])
        if mx.digest(p)!=h: raise ValueError("REGISTER_CHANGED")
    matching=[dict(zip(mx.schema()[trace_rel],r)) for r in values if r[0]==trace_id]
    scripts={"dedupe_records.py","validate_project.py","verify_sources.py"}
    if (len(matching)!=1 or matching[0]["Status"]!="CONFIRMED" or
        matching[0]["Reproducibility_information"]!=f"receipt={rel};sha256={digest(raw)}" or
        receipt.get("trace_id")!=trace_id or receipt.get("status")!="CONFIRMED" or
        receipt.get("exit_code")!=0 or receipt.get("timed_out") is not False or
        receipt.get("arguments_sha256")!=arguments_sha256 or receipt.get("script") not in scripts):
        raise ValueError("TRACE_REUSE_NOT_VERIFIED")
    script=Path(__file__).with_name(receipt["script"])
    if digest(read_bytes(script,MAX_ENTRY))!=receipt.get("script_sha256"): raise ValueError("TRACE_EXECUTABLE_CHANGED")
    inputs=receipt.get("inputs_after")
    outputs=receipt.get("outputs_after")
    if not isinstance(inputs,list) or inputs!=receipt.get("inputs_before") or not isinstance(outputs,list) or not outputs:
        raise ValueError("TRACE_INPUT_OUTPUT_SCOPE_INCOMPLETE")
    required={f"{MGMT}/METHOD_PROFILE.json",f"{MGMT}/PROTOCOLO.md",f"{MGMT}/PROJECT_CONFIG.json"}
    paths={r.get("path") for r in inputs}
    if not required.issubset(paths) or not paths-required: raise ValueError("TRACE_SCIENTIFIC_SCOPE_INCOMPLETE")
    for r in [*inputs,*outputs]:
        p=root/r["path"]
        if p.resolve()!=p or not p.resolve().is_relative_to(root) or r.get("exists") is not True:
            raise ValueError("TRACE_ARTIFACT_PATH_INVALID")
        proof=artifact(p,r["sha256"],cap=100_000_000)
        if proof["bytes"]!=r.get("bytes"): raise ValueError("TRACE_ARTIFACT_SIZE_CHANGED")
    require_no_conflict(root)
    return {"status":"REUSE_VERIFIED_LOCAL_ARTIFACT_CANDIDATE","trace_id":trace_id,
            "outputs":[{"path":r["path"],"sha256":r["sha256"]} for r in outputs],
            "network_called":False,"new_execution":False,"scientific_validation":False,
            "human_review_required":True}

def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("lookup",help="Read-only reuse check, no provider calls")
    q.add_argument("project",type=Path)
    q.add_argument("--cache-dir",required=True,type=Path)
    q.add_argument("--provider",required=True,choices=sorted(PROVIDERS))
    q.add_argument("--query",required=True)
    q.add_argument("--limit",type=int,default=50)
    q.add_argument("--intent",choices=["DISCOVERY","COUNTER_EVIDENCE","REPLICATION","UPDATE"],default="DISCOVERY")
    q.add_argument("--registered",action="store_true")
    q.add_argument("--similar",action="store_true",help="Show lexical canonical candidates only on miss")
    h=sub.add_parser("history",help="Provider-neutral canonical search candidates, never a cache hit")
    h.add_argument("project",type=Path)
    h.add_argument("--query",required=True)
    h.add_argument("--provider",help="Exact original Database_or_source label, optional")
    h.add_argument("--filters",help="Exact original Filters value, optional")
    h.add_argument("--intent",choices=["DISCOVERY","COUNTER_EVIDENCE","REPLICATION","UPDATE"],default="DISCOVERY")
    h.add_argument("--limit",type=int,default=5)
    a=sub.add_parser("artifact",help="Verify retained local original bytes against prior required digest")
    a.add_argument("project",type=Path)
    a.add_argument("relative_path")
    a.add_argument("--sha256",required=True)
    t=sub.add_parser("trace-reuse",help="Verify previous local script output and complete scope")
    t.add_argument("project",type=Path)
    t.add_argument("--trace-id",required=True)
    t.add_argument("--arguments-sha256",required=True)
    args=p.parse_args(argv)
    try:
        if args.command=="trace-reuse":
            result=trace_reuse(args.project,args.trace_id,args.arguments_sha256)
        elif args.command=="history":
            result=history(args.project,args.query,provider=args.provider,filters=args.filters,intent=args.intent,limit=args.limit)
        elif args.command=="artifact":
            root=args.project.resolve()
            path=root/args.relative_path
            if Path(args.relative_path).is_absolute() or ".." in Path(args.relative_path).parts or not path.resolve().is_relative_to(root) or path.resolve()!=path:
                raise ValueError("ARTIFACT_OUTSIDE_PROJECT")
            result=artifact(path,args.sha256,cap=100_000_000)
        else:
            s=scope(args.project,args.provider,args.query,args.limit,args.intent,commit_local=args.registered)
            result=lookup(args.cache_dir,args.project,s,args.query)
            if args.similar and result["status"]!="REUSED_LOCAL_EXPORT":
                try: result["lexical_candidates"]=similar(args.cache_dir,args.project,s,args.query)
                except (ValueError,OSError,KeyError,TypeError): result["lexical_candidates"]={"status":"UNAVAILABLE_RECONCILE"}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError):
        print(json.dumps({"status":"UNAVAILABLE_RECONCILE","network_called":False}))
        return 2

if __name__=="__main__": raise SystemExit(main())

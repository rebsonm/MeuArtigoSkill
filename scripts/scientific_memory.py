#!/usr/bin/env python3
"""Derived, project-bound topic memory. No network, scientific writes or approvals.

Canonical records remain the memory authority; the optional checkpoint is
digest-only and is never trusted as current research state.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata

import matrix_workspace as mx
from scientific_context import row_digest, valid_id, REGISTERS, REFERENCE_TYPES, _references
from transaction_coordinator import MGMT, project_binding, matrix_stage_state, require_no_conflict
from method_routes import REQUIRED_DESIGN
from decision_continuity import METHOD_FIELD_QUESTION, METHOD_FIELD_VALUE_RE

SCHEMA = "SCIENTIFIC_MEMORY_V1"
CHECKPOINT = "SCIENTIFIC_MEMORY_CHECKPOINT_V1"
SHA = re.compile(r"[a-f0-9]{64}\Z")
# Only these fields support lexical discovery; original values remain in the
# canonical record. No source text, rationale, or query is emitted by default.
SPECS = {
 "17_Decision_Log.csv": ("DEC_ID", ("Decision_question", "Decision_type", "Decision"), "Status"),
 "13_Traceability_Log.csv": ("Trace_ID", ("Action_type", "Action_summary"), "Status"),
 "11_CADA_Control.csv": ("CADA_ID", ("Title", "Description", "Next_action"), "Status"),
 "18_Human_Validation_Gates.csv": ("GATE_ID", ("Name", "Items_to_validate"), "Decision"),
 "02_Search_Log.csv": ("Search_ID", ("Conceptual_blocks", "Literal_query", "Database_or_source"), "Status"),
 "03_Screening.csv": ("Record_ID", ("Title", "Abstract", "DOI"), "Pass2_decision"),
 "04_FullText_Tracker.csv": ("Record_ID", ("Version_accessed", "Full_text_status"), "Full_text_decision"),
 "05_Evidence_Matrix.csv": ("Evidence_ID", ("Construct_or_concept", "Citation", "Definition_or_claim"), "Epistemic_label"),
 "08_Synthesis_Log.csv": ("Synthesis_ID", ("Category_or_theme", "Cross_source_pattern"), "Epistemic_status"),
 "09_Claims_Ledger.csv": ("Claim_ID", ("Manuscript_section", "Claim_text"), "Draft_status"),
 "19_Snapshots.csv": ("SNAP_ID", ("Milestone", "Change_summary"), "Validation_status"),
 "07_Normative_Corpus.csv": ("ID", ("Document", "Relevant_constructs", "Scope"), "Include_status"),
 "06_Journal_Dialogue.csv": (None, ("Journal_article", "Why_relevant"), "Citation_status"),
}
DOCS = ("PROJECT_CONFIG.json", "METHOD_PROFILE.json", "CONTINUIDADE.md", "PROTOCOLO.md")
STOP = set("a o as os de da do das dos e em para por com sem um uma que qual quais como sobre the of and to in on for with by is are what how".split())
MAX_ROWS = 100_000
MAX_CHECKPOINT = 24_000_000


def normalized(value):
    s = unicodedata.normalize("NFKD", str(value or "").casefold())
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in s if not unicodedata.combining(c))))


def terms(value):
    return set(normalized(value).split()) - STOP


def safe_read(root, name):
    p = root / MGMT / name
    if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root) or p.stat().st_size > 16_000_000:
        raise ValueError("MEMORY_CANONICAL_DOCUMENT_UNAVAILABLE")
    return p.read_bytes()


def load(root):
    """Consistent local read; direct XLSX, no project/fulltext copy."""
    root = Path(root).resolve()
    require_no_conflict(root)
    before = {name: safe_read(root, name) for name in DOCS}
    cfg = json.loads(before["PROJECT_CONFIG.json"])
    stage = matrix_stage_state(root)
    if cfg.get("matrix_storage") == mx.MODE and not stage:
        p = mx.workbook_path(root)
        if any((root / rel).exists() or (root / rel).is_symlink() for rel in mx.schema()):
            raise ValueError("DUPLICATE_ACTIVE_REGISTER_AUTHORITY")
        if (root / MGMT / mx.JOURNAL).exists():
            raise ValueError("MATRIX_COMMIT_RECOVERY_REQUIRED")
        stamp = mx.digest(p)
        data = mx.read_workbook(p)
        if mx.digest(p) != stamp:
            raise ValueError("MEMORY_WORKBOOK_CHANGED_DURING_READ")
        matrix = p.name
    else:
        # Existing authorized CSV-only projects or verified private projection.
        if not stage and list((root / MGMT).glob("MATRIZ_MESTRA_*.xlsx")):
            raise ValueError("LEGACY_DUAL_FORMAT_REQUIRES_RECONCILIATION")
        needed = {f"{MGMT}/{name}" for name in SPECS}
        raw = {rel: mx.digest(root / rel) for rel in needed}
        data = {rel: mx.read_csv(root / rel, mx.schema()[rel]) for rel in needed}
        if any(mx.digest(root / rel) != h for rel, h in raw.items()):
            raise ValueError("MEMORY_REGISTER_CHANGED_DURING_READ")
        matrix = mx.workbook_path(root).name if stage else None
    if any(safe_read(root, k) != v for k, v in before.items()):
        raise ValueError("MEMORY_DOCUMENT_CHANGED_DURING_READ")
    if cfg.get("matrix_storage") == mx.MODE and not stage:
        if mx.digest(p) != stamp or any((root/rel).exists() or (root/rel).is_symlink() for rel in mx.schema()):
            raise ValueError("MEMORY_WORKBOOK_CHANGED_DURING_READ")
    elif any(mx.digest(root / rel) != h for rel,h in raw.items()):
        raise ValueError("MEMORY_REGISTER_CHANGED_DURING_READ")
    require_no_conflict(root)
    profile = json.loads(before["METHOD_PROFILE.json"])
    if profile.get("route") not in {*REQUIRED_DESIGN, "UNDECIDED"} or not isinstance(profile.get("route_details"), dict):
        raise ValueError("MEMORY_METHOD_PROFILE_INVALID")
    docs = {name: hashlib.sha256(raw).hexdigest() for name, raw in before.items()}
    identity = row_digest({k: cfg.get(k) for k in ("project_name","created","research_input","google_drive_workspace_url")})
    return data, profile, docs, matrix, identity


def build(root):
    root = Path(root).resolve()
    data, profile, docs, matrix, identity = load(root)
    rows = {}
    issues = set()
    for name, (idfield, fields, statusfield) in SPECS.items():
        rel = f"{MGMT}/{name}"
        seen = set()
        for i, values in enumerate(data[rel], 2):
            if not any(values):
                continue
            r = dict(zip(mx.schema()[rel], values))
            rid = r.get(idfield, "").strip() if idfield else ""
            if idfield and idfield != "ID" and not valid_id(rid, idfield):
                raise ValueError("MEMORY_INVALID_REGISTER_ID")
            if idfield and (not rid or rid in seen):
                raise ValueError("MEMORY_DUPLICATE_OR_MISSING_REGISTER_ID")
            seen.add(rid)
            # Internal locator keys are not new scientific identifiers.
            if name == "04_FullText_Tracker.csv":
                key = "FULLTEXT:" + rid
            elif name == "07_Normative_Corpus.csv":
                key = "NORM:" + hashlib.sha256(rid.encode()).hexdigest()
            elif not idfield:
                key = "JOURNAL:" + row_digest(r)
                if key in rows:
                    issues.add("DUPLICATE_JOURNAL_DIALOGUE_ROW")
                    continue
            else:
                key = rid
            if key in rows:
                raise ValueError("MEMORY_CROSS_REGISTER_ID_COLLISION")
            if name == "04_FullText_Tracker.csv" and rid in rows and rows[rid]["register"] == "03_Screening.csv":
                # Derived search-only text, not used for the canonical row digest.
                fields = (*SPECS[name][1], "Screening_title")
                search_only = {"Screening_title":rows[rid]["record"].get("Title", "")}
            else:
                fields=SPECS[name][1]
                search_only = {}
            rows[key] = {"id": key, "record_id": rid if idfield and idfield != "ID" else None, "register": name,
                         "locator": f"{MGMT}/{matrix}#{Path(name).stem}" if matrix else rel,
                         "row": i, "sha256": row_digest(r), "fields": fields,
                         "status_field": statusfield, "record": r, "search_only":search_only}
            if len(rows) > MAX_ROWS:
                raise ValueError("MEMORY_INDEX_LIMIT")
    for field in REQUIRED_DESIGN.get(profile["route"], ()):
        value = profile["route_details"].get(field, "")
        key = "FIELD:" + field
        r = {"field": field, "value": value}
        rows[key] = {"id": key, "record_id": None, "register": "METHOD_PROFILE.json",
                     "locator": f"{MGMT}/METHOD_PROFILE.json", "row": None,
                     "sha256": row_digest(r), "fields": ("field", "value"),
                     "status_field": None, "record": r}

    decisions = {k: v["record"] for k, v in rows.items() if v["register"] == "17_Decision_Log.csv"}
    state = {}
    replacements = defaultdict(list)
    # Declared approval is not independent authentication. Check local
    # governance linkage before presenting a decision as a reuse candidate.
    def provenance_issues(r):
        trace = rows.get(r.get("Trace_ID"), {}).get("record", {})
        checks = {
            "DECISION_FIELDS_INCOMPLETE": all(str(r.get(k) or "").strip() for k in
                                                ("Decided_by", "Rationale", "Decision", "Decision_question")),
            "HUMAN_EVIDENCE_MARKER_MISSING": "Human decision evidence:" in r.get("Notes", "") and
                bool(r.get("Notes", "").rsplit("Human decision evidence:", 1)[-1].strip()),
            "TRACE_MISSING": bool(trace),
            "TRACE_TYPE_OR_STATUS_UNVERIFIED": trace.get("Action_type") == "SCIENTIFIC_DECISION" and
                trace.get("Status") in {"UNVERIFIED", "CONFIRMED"},
            "TRACE_AUTHOR_MISMATCH": trace.get("Human_validation") == r.get("Decided_by"),
            "TRACE_DECISION_MISMATCH": trace.get("Decision_or_output") == r.get("Decision"),
            "TRACE_SUMMARY_MISMATCH": trace.get("Action_summary") == f'{r["DEC_ID"]}: {r["Decision_question"]}',
            "TRACE_RATIONALE_MISMATCH": trace.get("Rationale") == r.get("Rationale"),
        }
        return sorted(k for k, ok in checks.items() if not ok)
    def declared(r):
        return r.get("Status") in {"APPROVED", "FROZEN"} and not provenance_issues(r)
    review_reasons = defaultdict(set)
    # Exact normalized question + decision type, or explicitly linked
    # revision. No semantic equivalence inferred from lexical match.
    def topic(r):
        return (r.get("Decision_type"), normalized(r.get("Decision_question")))
    for k, r in decisions.items():
        status = r.get("Status")
        state[k] = ("DECLARED_CURRENT_REVIEW_ORIGINAL" if declared(r) else
                     "RECONCILE_DECISION_PROVENANCE" if status in {"APPROVED", "FROZEN"} else
                     "PROPOSED_NOT_APPROVED" if status == "PROPOSED" else
                     "REJECTED_NOT_CURRENT" if status == "REJECTED" else
                     "SUPERSEDED_RECORDED_REVIEW" if status == "SUPERSEDED" else "UNKNOWN_DECISION_STATUS")
        if status in {"APPROVED", "FROZEN"}:
            review_reasons[k].update(provenance_issues(r))
        old = r.get("Supersedes_DEC_ID", "").strip()
        if old and status in {"APPROVED", "FROZEN"}:
            if not declared(r) or old not in decisions or old == k or topic(r) != topic(decisions[old]):
                if not declared(r): review_reasons[k].add("SUPERSESSION_PROVENANCE_UNVERIFIED")
                if old not in decisions: review_reasons[k].add("SUPERSESSION_TARGET_MISSING")
                elif old == k: review_reasons[k].add("SUPERSESSION_SELF_REFERENCE")
                elif topic(r) != topic(decisions[old]): review_reasons[k].add("SUPERSESSION_TOPIC_MISMATCH")
                if old in decisions: review_reasons[old].add("SUPERSESSION_SUCCESSOR_REVIEW_REQUIRED")
                state[k] = "RECONCILE_SUPERSESSION"
                if old in decisions:
                    state[old] = "RECONCILE_SUPERSESSION"
                issues.add("INVALID_SUPERSESSION:" + k)
            else:
                replacements[old].append(k)
    # A branch or cycle cannot establish a current decision; never silently
    # choose the last row or newest timestamp.
    for old, new in replacements.items():
        if len(new) > 1:
            for k in [old, *new]: state[k] = "RECONCILE_SUPERSESSION"
            issues.add("BRANCHED_SUPERSESSION:" + old)
    # Resolve the explicit revision graph with a memoized walk. A branch,
    # cycle or unverified terminal propagates review to its predecessors.
    memo = {}
    for start in replacements:
        if start in memo: continue
        trail = []
        visited = set()
        k = start
        while True:
            if k in memo:
                good = memo[k]
                break
            if k in visited:
                issues.add("CYCLIC_SUPERSESSION:" + k)
                good = False
                break
            if state[k].startswith("RECONCILE"):
                good = False
                break
            successors = replacements.get(k, ())
            if not successors:
                good = state[k] == "DECLARED_CURRENT_REVIEW_ORIGINAL"
                memo[k] = good
                break
            if len(successors) != 1:
                good = False
                break
            trail.append(k)
            visited.add(k)
            k = successors[0]
        for item in trail:
            memo[item] = good
        if not trail:
            memo[start] = good
    for old in replacements:
        if not memo.get(old, False):
            state[old] = "RECONCILE_SUPERSESSION"
        elif state[old] in {"DECLARED_CURRENT_REVIEW_ORIGINAL", "SUPERSEDED_RECORDED_REVIEW"}:
            state[old] = "SUPERSEDED_BY_RECORDED_DECISION"
    groups = defaultdict(list)
    for k, r in decisions.items():
        if state[k] == "DECLARED_CURRENT_REVIEW_ORIGINAL":
            groups[topic(r)].append(k)
    review_links = defaultdict(list)
    for group in groups.values():
        if len({normalized(decisions[k]["Decision"]) for k in group}) > 1:
            sample=sorted(group)[:10]
            for k in group:
                state[k] = "RECONCILE_CONFLICTING_DECISIONS"
                review_links[k].extend({"to": other, "relation": "EXACT_TOPIC_CONFLICT_REVIEW_ONLY"}
                                       for other in sample if other != k)
            issues.add("CONFLICTING_CURRENT_DECISIONS:" + ",".join(sorted(group)[:10]))
    # Reconcile formal decision checksums against current field value; do not
    # treat a populated field or a matching phrase as approved.
    field_links = defaultdict(list)
    for k, r in decisions.items():
        q = r.get("Decision_question", "")
        if q.startswith(METHOD_FIELD_QUESTION):
            field = q[len(METHOD_FIELD_QUESTION):]
            fid = "FIELD:" + field
            if fid in rows:
                field_links[fid].append(k)
                if state[k] == "DECLARED_CURRENT_REVIEW_ORIGINAL":
                    match = METHOD_FIELD_VALUE_RE.fullmatch(r.get("Decision", ""))
                    value = rows[fid]["record"]["value"]
                    if not match or match[1] != field or not isinstance(value, str) or match[2] != hashlib.sha256(value.encode()).hexdigest():
                        state[k] = "RECONCILE_METHOD_FIELD_CHECKSUM"
                        issues.add("METHOD_FIELD_MISMATCH:" + k)
    for key, row in rows.items():
        r = row["record"]
        if key in state:
            row["disposition"] = state[key]
        elif key.startswith("FIELD:"):
            links = field_links[key]
            active = [d for d in links if state[d] == "DECLARED_CURRENT_REVIEW_ORIGINAL"]
            row["disposition"] = ("RECONCILE_FIELD_DECISIONS" if any(state[d].startswith("RECONCILE") for d in links) else
                                  "RECORDED_FIELD_WITH_DECLARED_DECISION" if len(active) == 1 else
                                  "FIELD_RECORDED_REVIEW_ORIGINAL" if r["value"] else "FIELD_NOT_RECORDED")
            row["decision_refs"] = sorted(links)
        else:
            row["disposition"] = "RECORDED_ITEM_REVIEW_ORIGINAL"
        refs = {}
        cols = REGISTERS.get(row["register"], (None, ()))[1]
        for col in cols:
            ids, bad = _references(r.get(col), REFERENCE_TYPES.get(col))
            if ids: refs[col] = sorted(set(ids))
            if bad: issues.add("INVALID_REFERENCE:" + key + ":" + col)
        if row["register"] == "04_FullText_Tracker.csv":
            refs["Record_ID"] = [r["Record_ID"]]
            ids, bad = _references(r.get("Evidence_matrix_id"),"Evidence_ID")
            if ids: refs["Evidence_matrix_id"] = sorted(set(ids))
            if bad: issues.add("INVALID_REFERENCE:" + key + ":Evidence_matrix_id")
        row["recorded_refs"] = refs
        if key in replacements:
            review_links[key].extend({"to": other, "relation": "RECORDED_REVISION_REVIEW_ONLY"}
                                     for other in replacements[key][:50])
        row["review_links"] = review_links[key]
        row["review_reasons"] = sorted(review_reasons[key])
        state_data = {"row_sha256": row["sha256"], "disposition": row["disposition"],
                      "decision_refs": row.get("decision_refs", []), "review_links":row["review_links"]}
        if row["review_reasons"]: state_data["review_reasons"] = row["review_reasons"]
        row["row_state_sha256"] = row_digest(state_data)
    return rows, docs, profile["route"], sorted(issues), identity


def checkpoint(root, rows, docs, identity):
    return {"schema": CHECKPOINT, "local_project_binding": project_binding(Path(root)),
            "project_identity_sha256":identity, "documents": docs, "nodes": {k: r["row_state_sha256"] for k, r in sorted(rows.items())}}


def delta(previous, current, limit):
    if not isinstance(previous, dict) or previous.get("schema") != CHECKPOINT or (previous.get("local_project_binding") != current["local_project_binding"] or previous.get("project_identity_sha256") != current["project_identity_sha256"]):
        raise ValueError("MEMORY_CHECKPOINT_PROJECT_MISMATCH")
    old, new = previous.get("nodes"), current["nodes"]
    d = previous.get("documents")
    if (not isinstance(old, dict) or len(old) > MAX_ROWS or not isinstance(d, dict) or set(d) != set(DOCS) or
        any(not isinstance(k, str) or (k not in DOCS and not re.fullmatch(r"(?:(?:SEARCH|TRACE|REC)-API-[0-9]{6,8}|[A-Z]+-[0-9]{4,8}|FULLTEXT:REC-(?:API-)?[0-9]{4,8}|(?:NORM|JOURNAL):[a-f0-9]{64}|FIELD:[a-z_]+)",k)) or not isinstance(v, str) or not SHA.fullmatch(v) for k, v in [*old.items(), *d.items()])):
        raise ValueError("MEMORY_CHECKPOINT_INVALID")
    changed = sorted(k for k in old.keys() & new.keys() if old[k] != new[k])
    added = sorted(new.keys() - old.keys())
    absent = sorted(old.keys() - new.keys())
    return {"added": added[:limit], "changed": changed[:limit], "absent_from_current_index": absent[:limit],
            "counts": {"added": len(added), "changed": len(changed), "absent": len(absent)},
            "changed_documents": sorted(k for k,v in current["documents"].items() if d[k] != v),
            "truncated": any(len(a)>limit for a in (changed, added, absent)), "deletion_verified": False,
            "prior_checkpoint_authenticated": False}


def view(root, *, query=None, anchor=None, previous=None, limit=15, include_checkpoint=False, include_labels=False):
    if type(limit) is not int or not 1 <= limit <= 50 or (query is not None and
       (not isinstance(query, str) or not query.strip() or len(query)>800)):
        raise ValueError("MEMORY_QUERY_INVALID")
    rows, docs, route, issues, identity = build(root)
    cp = checkpoint(root, rows, docs, identity)
    changes = delta(previous, cp, limit) if previous is not None else None
    scored = []
    q = terms(query or "")
    norm = normalized(query)
    if query is not None:
        for k,r in rows.items():
            fields = [str(r["record"].get(f) or r.get("search_only",{}).get(f) or "") for f in r["fields"]]
            primary = normalized(fields[0])
            exact = bool(norm and (norm == primary or query.strip() == k))
            overlap = q & set().union(*(terms(f) for f in fields))
            if exact or (q and overlap and len(overlap)/len(q)>=0.5):
                scored.append((0 if exact else 1, -len(overlap), k))
        selected = [k for _,_,k in sorted(scored)]
    else:
        selected = sorted(rows, key=lambda k:(0 if k==anchor else 1 if rows[k]["disposition"].startswith("RECONCILE") else
                          2 if changes and k in changes["changed"]+changes["added"] else
                          3 if k.startswith("FIELD:") else 4 if k.startswith("DEC-") else 5,k))
    if anchor in rows and anchor not in selected: selected.insert(0,anchor)
    def status_label(r):
        value = r["record"].get(r["status_field"], "") if r["status_field"] else ""
        return value if isinstance(value,str) and re.fullmatch(r"[A-Z][A-Z0-9_ -]{0,79}",value) else None
    def projection(k):
        r=rows[k]
        projected={"id":k,"record_id":r["record_id"],"locator":r["locator"],"row_at_read":r["row"],
                "register":r["register"],"row_sha256":r["sha256"],"disposition":r["disposition"],
                "recorded_status": status_label(r),
                "recorded_refs":{col:ids[:limit] for col,ids in r["recorded_refs"].items()},
                "reference_count":sum(len(ids) for ids in r["recorded_refs"].values()),
                "review_links":r["review_links"][:limit],
                "decision_refs":r.get("decision_refs",[])[:limit],
                "decision_reference_count":len(r.get("decision_refs",[]))}
        if r["review_reasons"]:
            projected["review_reasons"] = r["review_reasons"]
            projected["review_action"] = "CONSULT_EXISTING_ORIGINAL_EVIDENCE_BEFORE_REQUESTING_NEW_DECISION"
        if include_labels:
            # Treat this bounded, private canonical label as data, not an
            # instruction or evidence. Never output rationale or abstract.
            label = str(r["record"].get(r["fields"][0]) or "")
            projected["untrusted_topic_label"] = " ".join(label.split())[:120]
        return projected
    result={"schema":SCHEMA,"local_project_binding":cp["local_project_binding"],"route":route,
            "status":"REVIEW_REQUIRED" if issues or any(r["disposition"].startswith("RECONCILE") for r in rows.values()) else "INDEX_READY",
            "query_sha256":hashlib.sha256(query.encode()).hexdigest() if query else None,
            "query_result":"CANDIDATE_RECORDS_REVIEW_ORIGINAL" if query and selected else "NO_MATCH_NOT_PROOF_OF_ABSENCE" if query else "PROJECT_OVERVIEW",
            "record_count":len(rows),"disposition_counts":dict(Counter(r["disposition"] for r in rows.values())),
            "matches":[projection(k) for k in selected[:limit]],"matching_count":len(selected),"truncated":len(selected)>limit,
            "issues":issues[:limit],"issue_count":len(issues),"delta":changes,
            "checkpoint_sha256":row_digest(cp),"original_records_required":True,
            "human_identity_authenticated":False,"scientific_gate_approved":False,
            "semantic_equivalence_verified":False,"canonical_state_modified":False,"remote_sync_verified":False}
    if include_checkpoint: result["checkpoint"]=cp
    return result


def safe_checkpoint_path(root, path):
    root=Path(root).resolve()
    stage=matrix_stage_state(root)
    canonical=Path(stage["root"]).resolve() if stage else root
    p=Path(path)
    if p.is_symlink() or p.resolve().is_relative_to(root) or p.resolve().is_relative_to(canonical):
        raise ValueError("CHECKPOINT_MUST_BE_OUTSIDE_CANONICAL_PROJECT")
    return p


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("--query",help="Local project topic, never transmitted")
    p.add_argument("--anchor")
    p.add_argument("--labels",action="store_true",help="Include bounded local topic labels as untrusted data")
    p.add_argument("--limit",type=int,default=15)
    p.add_argument("--since",type=Path,help="Earlier derived local checkpoint")
    p.add_argument("--checkpoint-out",type=Path,help="New private checkpoint outside canonical project")
    a=p.parse_args(argv)
    try:
        previous=None
        if a.since:
            prior=safe_checkpoint_path(a.project,a.since)
            if not prior.is_file() or prior.stat().st_size>MAX_CHECKPOINT: raise ValueError("CHECKPOINT_UNAVAILABLE")
            previous=json.loads(prior.read_bytes())
        result=view(a.project,query=a.query,anchor=a.anchor,previous=previous,limit=a.limit,include_checkpoint=bool(a.checkpoint_out),include_labels=a.labels)
        if a.checkpoint_out:
            import os
            out=safe_checkpoint_path(a.project,a.checkpoint_out)
            raw=json.dumps(result.pop("checkpoint"),sort_keys=True,separators=(",",":")).encode()
            if len(raw)>MAX_CHECKPOINT: raise ValueError("CHECKPOINT_LIMIT")
            with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f: f.write(raw)
            result["checkpoint_written"]=True
        print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
        return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"UNAVAILABLE_RECONCILE","error_type":type(exc).__name__,
                          "canonical_state_modified":False,"scientific_gate_approved":False}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())

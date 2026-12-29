"""Read-only graph derived from canonical research records and method routes.
No private prose is transmitted, no database or new canonical register is needed.
Potential review edges are explicitly distinguished from recorded references.
"""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
import re
from method_routes import MGMT, REQUIRED_DESIGN
from transaction_coordinator import project_binding
from method_change_impact import ROUTE_REVIEW_HINTS
from methodology_receipt import validate, PINNED_CORPUS

ID = re.compile(r"(?:(?:TRACE|REC|SEARCH)-API-[0-9]{6,8}|(?:DEC|TRACE|CADA|GATE|EVD|EVID|EV|REC|SNAP|CLAIM|SYN|SEARCH|BUSCA|CLM|S)-[0-9]{4,8})\Z")
REF = re.compile(r"\b(?:(?:TRACE|REC|SEARCH)-API-[0-9]{6,8}|(?:DEC|TRACE|CADA|GATE|EVD|EVID|EV|REC|SNAP|CLAIM|SYN|SEARCH|BUSCA|CLM|S)-[0-9]{4,8})\b")
REGISTERS = {
    "17_Decision_Log.csv": ("DEC_ID", ("Trace_ID","CADA_ID","Gate_ID","Evidence_IDs","Record_IDs","Supersedes_DEC_ID")),
    "13_Traceability_Log.csv": ("Trace_ID", ("CADA_ID","Related_Search_IDs","Related_Record_IDs","Related_Evidence_IDs","Related_Claim_IDs")),
    "18_Human_Validation_Gates.csv": ("GATE_ID", ("DEC_IDs","CADA_IDs","Evidence_IDs","Trace_ID","Snapshot_before","Snapshot_after")),
    "11_CADA_Control.csv": ("CADA_ID", ("Dependency_IDs","Related_research_IDs")),
    "05_Evidence_Matrix.csv": ("Evidence_ID", ("Record_ID",)),
    "03_Screening.csv": ("Record_ID", ("Canonical_record_id","Search_ID")),
    "02_Search_Log.csv": ("Search_ID", ()),
    "09_Claims_Ledger.csv": ("Claim_ID", ("Evidence_IDs","Counter_Evidence_IDs","Trace_IDs","Gate_ID","Nearest_prior_Evidence_IDs","Novelty_search_ref")),
    "08_Synthesis_Log.csv": ("Synthesis_ID", ("Evidence_IDs",)),
    "19_Snapshots.csv": ("SNAP_ID", ("Gate_ID","DEC_IDs","CADA_IDs","Previous_SNAP_ID")),
}
def read_local(root, relative, limit=8_000_000):
    root=Path(root).resolve()
    p=root/relative
    if not p.resolve().is_relative_to(root) or p.is_symlink() or not p.is_file() or p.stat().st_size>limit:
        raise ValueError("CANONICAL_CONTEXT_FILE_UNAVAILABLE")
    return p.read_bytes()

# Generic search terminology for sparse field labels. These are query hints,
# not assertions that a particular card supports a study or a scientific decision.
QUERY_HINTS = {
 ("INTEGRATIVE_REVIEW","selection_logic"):"integrative literature review selection search",
 ("INTEGRATIVE_REVIEW","appraisal_logic"):"integrative review critical appraisal evidence quality",
 ("SYSTEMATIC_REVIEW","eligibility_criteria"):"systematic review inclusion exclusion screening PRISMA",
 ("SYSTEMATIC_REVIEW","comprehensive_search_plan"):"systematic review search strategy PRISMA-S",
 ("SYSTEMATIC_REVIEW","risk_of_bias_plan"):"systematic review risk of bias critical appraisal",
 ("PROBLEMATIZING_REVIEW","assumptions_to_question"):"problematization assumptions Alvesson Sandberg",
 ("PROBLEMATIZING_REVIEW","selection_logic"):"problematization literature review assumptions",
 ("PROBLEMATIZING_REVIEW","counterpositions"):"problematization rival explanations counterarguments",
 ("PROBLEMATIZING_REVIEW","interpretive_strategy"):"problematization assumptions interpretive research",
 ("CONCEPTUAL_THEORY","theoretical_problem"):"conceptual article theory contribution theoretical problem",
 ("CONCEPTUAL_THEORY","closest_prior_work"):"conceptual article theoretical contribution literature synthesis",
 ("CONCEPTUAL_THEORY","argument_strategy"):"conceptual article theory typology argument Jaakkola",
 ("CONCEPTUAL_THEORY","boundary_conditions"):"conceptual article theory boundary conditions Whetten",
 ("QUALITATIVE","material_sources"):"qualitative document analysis interviews source selection",
 ("QUANTITATIVE","population_or_unit"):"quantitative study sampling population unit analysis",
 ("QUANTITATIVE","sampling_logic"):"random sampling stratified sample survey",
 ("QUANTITATIVE","constructs_and_measures"):"survey questionnaire measurement construct validity",
 ("QUANTITATIVE","data_sources"):"public datasets reuse data quality survey",
 ("QUANTITATIVE","identification_or_inference_limits"):"causal inference identification assumptions confounding",
 ("MIXED_METHODS","meta_inference_plan"):"mixed methods integration meta inference",
 ("MIXED_METHODS","discordance_plan"):"mixed methods integration discordant findings",
 ("DESIGN_SCIENCE","problem_context"):"design science research problem identification",
 ("DESIGN_SCIENCE","artefact_type"):"design science artifact design",
 ("DESIGN_SCIENCE","construction_plan"):"design science artifact development design",
 ("DESIGN_SCIENCE","non_evaluated_claim_limits"):"design science artifact evaluation limitations",
}
def lookup_plan(route, field, previous="", proposed=None):
    if route not in REQUIRED_DESIGN or field not in REQUIRED_DESIGN[route]:
        raise ValueError("UNKNOWN_METHOD_CONTEXT")
    changed=proposed is None or str(previous or "").replace("\r\n","\n").strip()!=str(proposed or "").replace("\r\n","\n").strip()
    trigger="FIRST_METHOD_QUESTION" if not str(previous or "").strip() else (
        "COLLECTION_CHANGE" if any(t in field for t in ("sampling","sources","population","collection"))
        else "ANALYSIS_CHANGE" if any(t in field for t in ("analysis","synthesis","inference"))
        else "REVIEW_CHANGE" if "REVIEW" in route else
        "EVALUATION_CHANGE" if "evaluation" in field else "DESIGN_CHANGE")
    query=QUERY_HINTS.get((route,field),route.replace("_"," ").lower()+" "+field.replace("_"," "))
    return {"required":changed,"trigger":trigger,"generic_query":query,
            "query_sha256":hashlib.sha256(query.encode()).hexdigest(),
            "potential_review_fields":list(ROUTE_REVIEW_HINTS.get(route,{}).get(field,())),
            "dependency_coverage":"CURATED" if field in ROUTE_REVIEW_HINTS.get(route,{}) else "UNMAPPED_REVIEW_REQUIRED"}

# All edges are recorded references or explicitly marked review hints. A
# declared supporting/counter-evidence relationship is not scientific proof.
PREFIXES = {
    "DEC_ID": {"DEC"}, "Trace_ID": {"TRACE"}, "GATE_ID": {"GATE"},
    "CADA_ID": {"CADA"}, "Evidence_ID": {"EVID","EVD","EV"},
    "Record_ID": {"REC"}, "Search_ID": {"SEARCH","BUSCA","S"},
    "Claim_ID": {"CLAIM","CLM"}, "SNAP_ID": {"SNAP"}, "Synthesis_ID": {"SYN"},
}
REFERENCE_TYPES = {
    "Trace_ID":"Trace_ID","Trace_IDs":"Trace_ID","CADA_ID":"CADA_ID","CADA_IDs":"CADA_ID",
    "Gate_ID":"GATE_ID","GATE_ID":"GATE_ID","Evidence_IDs":"Evidence_ID",
    "Counter_Evidence_IDs":"Evidence_ID","Nearest_prior_Evidence_IDs":"Evidence_ID",
    "Related_Evidence_IDs":"Evidence_ID","Record_IDs":"Record_ID","Record_ID":"Record_ID",
    "Canonical_record_id":"Record_ID","Related_Record_IDs":"Record_ID",
    "Search_ID":"Search_ID","Related_Search_IDs":"Search_ID","Novelty_search_ref":"Search_ID",
    "Related_Claim_IDs":"Claim_ID","DEC_IDs":"DEC_ID","Supersedes_DEC_ID":"DEC_ID",
    "Snapshot_before":"SNAP_ID","Snapshot_after":"SNAP_ID","Previous_SNAP_ID":"SNAP_ID",
    "Evidence_matrix_id":"Evidence_ID",
}
def valid_id(value,key=None):
    return isinstance(value,str) and bool(ID.fullmatch(value)) and (
        key is None or value.split("-",1)[0] in PREFIXES[key])

def row_digest(row):
    return hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def _references(value,key=None):
    tokens=[x for x in re.split(r"[,;|\s]+",str(value or "").strip()) if x]
    return [x for x in tokens if valid_id(x,key)], any(not valid_id(x,key) for x in tokens)

def _declared_metadata(row,key):
    # Only flags and enumerated labels are exposed, never private prose.
    fields={
        "Evidence_ID": ("Supporting_locator","Limitations","Boundary_conditions","Appraisal_limitations","Appraisal_judgement","Appraisal_evidence"),
        "Claim_ID": ("Alternative_explanations","Boundary_conditions","Robustness_notes","Inference_warrant","Researcher_review_evidence"),
        "Synthesis_ID": ("Contradictions","Boundary_conditions","Inference"),
        "DEC_ID": ("Rationale","Evidence_IDs","Affected_artifacts"),
        "Record_ID": ("DOI","Pass2_decision"),
    }.get(key,())
    result={"declared_fields_present":{f:bool(str(row.get(f) or "").strip()) for f in fields}}
    if key=="Claim_ID":
        from claim_integrity import type_of
        result["declared_claim_type"]=type_of(row.get("Claim_type")) or "UNKNOWN"
    return result

def build_index(root):
    """Bounded, project-local, read-only typed index of canonical row references.

    Malformed or ambiguous registers are quarantined in memory as a whole.
    No private row text, paths from rows, or scientific inferences are returned.
    """
    import io
    root=Path(root).resolve()
    nodes={}; edges={}; issues=[]; sources={}; decisions=[]; lookup_rows={}; rows_by_key={}
    def edge(a,b,relation,file,row_id,column,*,potential=False):
        k=(a,b,relation)
        edges[k]={"from":a,"to":b,"relation":relation,"register":file,"row_id":row_id,"column":column,
                  "status":"POTENTIAL_REVIEW_ONLY" if potential else "RECORDED_REFERENCE_ONLY"}
    def read_register(file,key):
        raw=read_local(root,MGMT+"/"+file)
        reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if key not in (reader.fieldnames or ()) or len(set(reader.fieldnames or ()))!=len(reader.fieldnames or ()):
            raise ValueError("MISSING_OR_DUPLICATE_HEADER")
        records={}
        for row in reader:
            rid=str(row.get(key) or "").strip()
            if not rid and not any(str(v or "").strip() for v in row.values()): continue
            if not valid_id(rid,key) or rid in records or None in row or any(v is None for v in row.values()):
                raise ValueError("INVALID_OR_DUPLICATE_REGISTER_ROW")
            records[rid]=row
        sources[file]=hashlib.sha256(raw).hexdigest()
        return records
    for file,(key,refs) in REGISTERS.items():
        try:
            records=read_register(file,key)
            if set(records)&nodes.keys(): raise ValueError("CROSS_REGISTER_ID_COLLISION")
            rows_by_key[key]=records
            for rid,row in records.items():
                nodes[rid]={"kind":key,"artifact":file,"row_sha256":row_digest(row),**_declared_metadata(row,key)}
                if key=="DEC_ID" and row.get("Decision_type")=="METHOD":
                    field=re.fullmatch(r"Researcher methodological detail: ([a-z_]+)",row.get("Decision_question") or "")
                    if field: decisions.append((rid,field.group(1),row.get("Notes") or ""))
                if key=="Trace_ID" and row.get("Action_type")=="METHODOLOGY_LOOKUP_ATTEMPT" and row.get("Status")=="CONFIRMED":
                    lookup_rows[rid]=row
                for col in refs:
                    ids,bad=_references(row.get(col),REFERENCE_TYPES.get(col))
                    if bad: issues.append("INVALID_REFERENCE:"+rid+":"+col)
                    for ref in ids:
                        edge(rid,ref,"RECORDED_"+col.upper(),file,rid,col)
        except (OSError,ValueError,UnicodeError,csv.Error):
            issues.append("REGISTER_UNAVAILABLE:"+file)
    # Full-text tracker shares Record_ID with screening. Use an internal view
    # key, not a new canonical identifier, and bind evidence only when unique.
    trackers={}
    try:
        file="04_FullText_Tracker.csv"
        trackers=read_register(file,"Record_ID")
        links={}
        for rid,row in trackers.items():
            nid="FULLTEXT:"+rid
            nodes[nid]={"kind":"FULLTEXT_TRACKER_VIEW","artifact":file,"record_id":rid,
                       "row_sha256":row_digest(row),
                       "declared_fields_present":{f:bool(str(row.get(f) or "").strip()) for f in
                              ("Version_accessed","File_or_URL","Source_sha256","Rights_basis","Full_text_decision")}}
            edge(nid,rid,"RECORDED_TRACKER_RECORD",file,rid,"Record_ID")
            ids,bad=_references(row.get("Evidence_matrix_id"),"Evidence_ID")
            if bad: issues.append("INVALID_REFERENCE:"+rid+":Evidence_matrix_id")
            for eid in ids:
                links.setdefault(eid,set()).add(rid)
                if eid not in nodes: issues.append("UNKNOWN_TRACKER_EVIDENCE:"+eid)
        for eid,row in rows_by_key.get("Evidence_ID",{}).items():
            direct,bad=_references(row.get("Record_ID"),"Record_ID")
            linked=links.get(eid,set())|set(direct)
            if bad or len(linked)>1:
                issues.append("AMBIGUOUS_EVIDENCE_RECORD:"+eid)
                for rid in direct:
                    edges.pop((eid,rid,"RECORDED_RECORD_ID"),None)
                continue
            if linked:
                rid=next(iter(linked))
                if rid in trackers:
                    edge(eid,"FULLTEXT:"+rid,"RECORDED_EVIDENCE_TRACKER",file,rid,"Evidence_matrix_id" if rid in links.get(eid,set()) else "Record_ID")
                else:
                    issues.append("TRACKER_UNAVAILABLE_FOR_EVIDENCE:"+eid)
    except (OSError,ValueError,UnicodeError,csv.Error):
        issues.append("REGISTER_UNAVAILABLE:04_FullText_Tracker.csv")
    route=None
    try:
        file="METHOD_PROFILE.json"
        raw=read_local(root,MGMT+"/"+file)
        sources[file]=hashlib.sha256(raw).hexdigest()
        profile=json.loads(raw); route=profile["route"]
        if route not in REQUIRED_DESIGN and route!="UNDECIDED":
            route=None; raise ValueError("METHOD_ROUTE_INVALID")
        details=profile["route_details"]
        if not isinstance(details,dict): raise ValueError("METHOD_PROFILE_INVALID")
        for f in REQUIRED_DESIGN.get(route,()):
            key="FIELD:"+f; value=details.get(f)
            nodes[key]={"kind":"METHOD_FIELD","artifact":file,"recorded":bool(str(value or "").strip()),
                        "row_sha256":row_digest({"field":f,"value":value})}
            for target in ROUTE_REVIEW_HINTS.get(route,{}).get(f,()):
                edge(key,"FIELD:"+target,"POTENTIAL_REVIEW",file,key,"route_details",potential=True)
            if valid_id(profile.get("route_decision_id"),"DEC_ID"):
                edge(key,profile["route_decision_id"],"ROUTE_DECISION",file,key,"route_decision_id")
    except (OSError,ValueError,KeyError,TypeError):
        issues.append("METHOD_PROFILE_UNAVAILABLE")
    for rid,field,note in decisions:
        if "FIELD:"+field in nodes:
            edge("FIELD:"+field,rid,"RECORDED_FIELD_DECISION","17_Decision_Log.csv",rid,"Decision_question")
        try:
            marker=note.split("Methodology consultation: ",1)[1].split("\nHuman decision evidence:",1)[0]
            linked=json.loads(marker).get("trace_id")
            if valid_id(linked,"Trace_ID"):
                edge(rid,linked,"DECLARED_METHOD_LOOKUP_REFERENCE","17_Decision_Log.csv",rid,"Notes")
        except (IndexError,ValueError,TypeError,AttributeError): pass
    for cid,row in rows_by_key.get("Claim_ID",{}).items():
        support=set(_references(row.get("Evidence_IDs"),"Evidence_ID")[0])
        counter=set(_references(row.get("Counter_Evidence_IDs"),"Evidence_ID")[0])
        if support & counter: issues.append("SUPPORT_COUNTER_OVERLAP:"+cid)
        if support and not counter: issues.append("COUNTER_EVIDENCE_NOT_RECORDED:"+cid)
    # Verify that the register bytes did not change during the read pass.
    for file,digest in sources.items():
        try:
            if hashlib.sha256(read_local(root,MGMT+"/"+file)).hexdigest()!=digest:
                raise ValueError("CHANGED")
        except (OSError,ValueError):
            issues.append("REGISTER_CHANGED_DURING_INDEX:"+file)
    return nodes,edges,issues,sources,route,lookup_rows

def graph(root, *, anchor=None, depth=3, limit=40, direction="context"):
    from matrix_workspace import projection_required, readonly_projection
    if projection_required(root):
        with readonly_projection(root) as staged: return graph(staged,anchor=anchor,depth=depth,limit=limit,direction=direction)
    if not 0<=depth<=(8 if direction=="impact" else 3) or not 1<=limit<=100 or direction not in ("context","impact"):
        raise ValueError("CONTEXT_BOUNDS_INVALID")
    nodes,edges,issues,sources,route,lookup_rows=build_index(root)
    # Fail closed for unstable reads; no mixed-version projection.
    unstable=any(i.startswith("REGISTER_CHANGED_DURING_INDEX:") for i in issues)
    if unstable: nodes={}; edges={}; lookup_rows={}
    selected={anchor} if anchor in nodes else set()
    if anchor and not selected: issues.append("ANCHOR_NOT_FOUND")
    truncated=False
    # Build an adjacency index once. Preserve direction for impact analysis.
    adjacency={}
    for a,b,r in edges:
        if direction=="context" or r!="POTENTIAL_REVIEW":
            adjacency.setdefault(b,set()).add(a)
        if direction=="context" or r in {"POTENTIAL_REVIEW","RECORDED_FIELD_DECISION"}:
            adjacency.setdefault(a,set()).add(b)
        # A full-text tracking reference is a declared provenance dependency,
        # never an assertion of literal reading or support.
    frontier=set(selected)
    for level in range(1,depth+1):
        related=set().union(*(adjacency.get(k,set()) for k in frontier))
        candidates=sorted((related & nodes.keys())-selected)
        room=max(0,limit-len(selected))
        truncated|=len(candidates)>room
        frontier=set(candidates[:room])
        selected.update(frontier)
    depth_limited=bool((set().union(*(adjacency.get(k,set()) for k in frontier)) & nodes.keys())-selected)
    if not anchor:
        selected=set(sorted(nodes)[:limit]); truncated=len(nodes)>limit; depth_limited=False
    for rid in sorted(selected & lookup_rows.keys()):
        try:
            lookup=read_trace_lookup(root,rid,rows=[lookup_rows[rid]])
            if lookup["commit"]!=PINNED_CORPUS:
                issues.append("LOOKUP_SOURCE_PIN_NOT_VERIFIED:"+rid); continue
            for hit in lookup["hits"]:
                source=hit["source_id"] or hit["path"]; node="SOURCE:"+source
                if len(selected)>=limit and node not in selected:
                    truncated=True; break
                nodes[node]={"kind":hit["kind"],"artifact":hit["path"],"sha256":hit["sha256"],"grade":hit["evidence_grade"]}
                selected.add(node)
                edges[(rid,node,"VERIFIED_LOOKUP_OUTPUT")]={"from":rid,"to":node,"relation":"VERIFIED_LOOKUP_OUTPUT","register":"13_Traceability_Log.csv","row_id":rid,"column":"Reproducibility_information","status":"LOCAL_LOOKUP_OUTPUT_VERIFIED"}
        except (ValueError,OSError,KeyError,TypeError):
            issues.append("LOOKUP_TRACE_UNVERIFIED:"+rid)
    if truncated: issues.append("CONTEXT_LIMIT_REACHED")
    selected_edges=sorted(e for e in edges if e[0] in selected and e[1] in selected)
    unresolved=sorted({b for a,b,r in edges if a in selected and b not in nodes})
    all_issues=sorted(set(issues))
    # Prioritize global integrity failures and selected neighborhood issues.
    # The remainder is counted, not copied into the model-facing projection.
    local_issues=[i for i in all_issues if ":" not in i or i.startswith(("REGISTER_","METHOD_PROFILE_"))
                  or i.split(":",2)[1] in selected]
    displayed_issues=local_issues[:limit]
    return {"schema":"MEU_ARTIGO_SCIENTIFIC_CONTEXT_V1","route":route,
        "direction":direction,"anchor":anchor if anchor in nodes else None,"depth_limit":depth,"node_limit":limit,
        "local_project_binding":project_binding(root),
        "nodes":[dict(id=k,**nodes[k]) for k in sorted(selected)],
        "edges":[list(e) for e in selected_edges],
        "edge_provenance":[edges[e] for e in selected_edges],
        "unresolved_references":unresolved[:limit],"unresolved_reference_count":len(unresolved),
        "truncated":truncated,"depth_limited":depth_limited,"record_hashes":sources,"issues":displayed_issues,
        "project_issue_count":len(all_issues),"issues_omitted":len(all_issues)-len(displayed_issues),
        "recorded_links_only":True,"source_verification_performed":False,"impact_is_review_candidate_only":direction=="impact",
        "canonical_state_modified":False,"scientific_gate_approved":False,"semantic_dependencies_verified":False}

def compare_context(before,after):
    """Compare two bounded projections; never conclude a missing node was deleted."""
    if (before.get("schema")!="MEU_ARTIGO_SCIENTIFIC_CONTEXT_V1" or before.get("schema")!=after.get("schema")
        or not before.get("local_project_binding")
        or any(before.get(k)!=after.get(k) for k in ("local_project_binding","anchor","direction","depth_limit","node_limit"))):
        raise ValueError("COMPARABLE_CONTEXTS_REQUIRED")
    old={n["id"]:n.get("row_sha256",n.get("sha256")) for n in before["nodes"]}
    new={n["id"]:n.get("row_sha256",n.get("sha256")) for n in after["nodes"]}
    return {"changed_node_digests":sorted(k for k in old.keys()&new.keys() if old[k] and new[k] and old[k]!=new[k]),
            "no_longer_in_projection":sorted(old.keys()-new.keys()),"new_in_projection":sorted(new.keys()-old.keys()),
            "changed_registers":sorted(k for k in before["record_hashes"].keys()|after["record_hashes"].keys()
                         if before["record_hashes"].get(k)!=after["record_hashes"].get(k)),
            "comparison_limited":bool(before.get("truncated") or after.get("truncated") or before.get("issues") or after.get("issues") or before.get("depth_limited") or after.get("depth_limited")),
            "semantic_impact_verified":False,"deletion_proven":False,"scientific_gate_approved":False}

def read_trace_lookup(root, trace_id, *, rows=None):
    """Read existing TRACE and verify its local output."""
    from trace_execution import trace_rows, file_state, RECEIPTS
    if not re.fullmatch(r"TRACE-[0-9]{4,8}",trace_id or ""): raise ValueError("METHOD_LOOKUP_TRACE_REQUIRED")
    relative=f"{RECEIPTS}/{trace_id}.json"
    raw=read_local(root,relative)
    trace=json.loads(raw)
    proof=f"receipt={relative};sha256={hashlib.sha256(raw).hexdigest()}"
    rows=[r for r in (trace_rows(Path(root)) if rows is None else rows) if r.get("Trace_ID")==trace_id]
    if (len(rows)!=1 or rows[0].get("Status")!="CONFIRMED" or rows[0].get("Reproducibility_information")!=proof
        or trace.get("trace_id")!=trace_id or trace.get("status")!="CONFIRMED"
        or trace.get("local_project_binding")!=project_binding(root)
        or trace.get("exit_code")!=0 or trace.get("timed_out") is not False
        or trace.get("script")!="consult_live_methodology.py" or trace.get("methodology_output_valid") is not True):
        raise ValueError("METHOD_LOOKUP_TRACE_UNVERIFIED")
    outputs=trace.get("outputs_after",[])
    if len(outputs)!=1 or file_state(Path(root),outputs[0]["path"])!=outputs[0]:
        raise ValueError("METHOD_LOOKUP_OUTPUT_CHANGED")
    receipt=json.loads(read_local(root,outputs[0]["path"]))
    if not validate(receipt):
        raise ValueError("METHOD_LOOKUP_RECEIPT_INVALID")
    return receipt

def verify_consultation(root, plan, trace_id):
    receipt=read_trace_lookup(root,trace_id)
    if receipt["trigger"]!=plan["trigger"] or receipt["query_sha256"]!=plan["query_sha256"]:
        raise ValueError("METHOD_LOOKUP_CONTEXT_MISMATCH")
    return {"trace_id":trace_id,"status":receipt["status"],"pinned_corpus_verified":receipt["commit"]==PINNED_CORPUS,
            "source_ids":[h["source_id"] or h["path"] for h in receipt["hits"]],"application_assessed":False}


def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description="Read-only scientific context or impact review")
    parser.add_argument("project",type=Path)
    parser.add_argument("--anchor",required=True)
    parser.add_argument("--direction",choices=("context","impact"),default="context")
    parser.add_argument("--depth",type=int,default=3)
    parser.add_argument("--limit",type=int,default=40)
    parser.add_argument("--compare-before",help="Prior project-relative context JSON; read-only comparison")
    a=parser.parse_args(argv)
    result=graph(a.project,anchor=a.anchor,direction=a.direction,depth=a.depth,limit=a.limit)
    if a.compare_before:
        result["comparison"]=compare_context(json.loads(read_local(a.project,a.compare_before)),result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["anchor"] else 2

if __name__=="__main__":
    raise SystemExit(main())

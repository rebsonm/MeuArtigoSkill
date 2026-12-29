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
from method_change_impact import ROUTE_REVIEW_HINTS
from methodology_receipt import validate, PINNED_CORPUS

ID = re.compile(r"(?:DEC|TRACE|CADA|GATE|EVD|EVID|EV|REC|SNAP|CLAIM|SYN|SEARCH|BUSCA|CLM)-[0-9]{4,8}\Z")
REF = re.compile(r"\b(?:DEC|TRACE|CADA|GATE|EVD|EVID|EV|REC|SNAP|CLAIM|SYN|SEARCH|BUSCA|CLM)-[0-9]{4,8}\b")
REGISTERS = {
    "17_Decision_Log.csv": ("DEC_ID", ("Trace_ID","CADA_ID","Gate_ID","Evidence_IDs","Record_IDs","Supersedes_DEC_ID")),
    "13_Traceability_Log.csv": ("Trace_ID", ("CADA_ID","Related_Record_IDs","Related_Evidence_IDs","Related_Claim_IDs")),
    "18_Human_Validation_Gates.csv": ("GATE_ID", ("DEC_IDs","CADA_IDs","Evidence_IDs","Trace_ID","Snapshot_before","Snapshot_after")),
    "11_CADA_Control.csv": ("CADA_ID", ("Dependency_IDs","Related_research_IDs")),
    "05_Evidence_Matrix.csv": ("Evidence_ID", ()),
    "03_Screening.csv": ("Record_ID", ("Canonical_record_id","Search_ID")),
    "02_Search_Log.csv": ("Search_ID", ()),
    "09_Claims_Ledger.csv": ("Claim_ID", ("Evidence_IDs","Counter_Evidence_IDs","Trace_IDs","Gate_ID","Nearest_prior_Evidence_IDs")),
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

def graph(root, *, anchor=None, depth=3, limit=40):
    if not 0<=depth<=3 or not 1<=limit<=100: raise ValueError("CONTEXT_BOUNDS_INVALID")
    nodes={}; edges=set(); issues=[]; sources={}
    def edge(a,b,relation):
        edges.add((a,b,relation))
    method_decisions=[]; lookup_rows={}
    for file,(key,refs) in REGISTERS.items():
        try:
            raw=read_local(root,MGMT+"/"+file)
            sources[file]=hashlib.sha256(raw).hexdigest()
            import io
            reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            if key not in (reader.fieldnames or ()): raise ValueError("MISSING_REGISTER_ID")
            seen=set()
            for row in reader:
                rid=row.get(key,"") or ""
                if not rid: continue
                if not ID.fullmatch(rid) or rid in seen or None in row: raise ValueError("INVALID_REGISTER_ROW")
                seen.add(rid)
                nodes[rid]={"kind":key,"artifact":file}
                if key=="DEC_ID" and row.get("Decision_type")=="METHOD":
                    field=re.fullmatch(r"Researcher methodological detail: ([a-z_]+)",row.get("Decision_question") or "")
                    if field: method_decisions.append((rid,field.group(1),row.get("Notes") or ""))
                if key=="Trace_ID" and row.get("Action_type")=="METHODOLOGY_LOOKUP_ATTEMPT" and row.get("Status")=="CONFIRMED":
                    lookup_rows[rid]=row
                for col in refs:
                    for ref in REF.findall(row.get(col) or ""):
                        edge(rid,ref,"RECORDED_"+col.upper())
        except (OSError,ValueError,UnicodeError,csv.Error):
            issues.append("REGISTER_UNAVAILABLE:"+file)
    route=None
    try:
        raw=read_local(root,MGMT+"/METHOD_PROFILE.json")
        sources["METHOD_PROFILE.json"]=hashlib.sha256(raw).hexdigest()
        profile=json.loads(raw); route=profile["route"]
        for f in REQUIRED_DESIGN.get(route,()):
            key="FIELD:"+f
            nodes[key]={"kind":"METHOD_FIELD","recorded":bool(str(profile["route_details"].get(f) or "").strip())}
            for target in ROUTE_REVIEW_HINTS.get(route,{}).get(f,()):
                edge(key,"FIELD:"+target,"POTENTIAL_REVIEW")
            if profile.get("route_decision_id") in nodes:
                edge(key,profile["route_decision_id"],"ROUTE_DECISION")
    except (OSError,ValueError,KeyError,TypeError):
        issues.append("METHOD_PROFILE_UNAVAILABLE")
    for rid,field,note in method_decisions:
        if "FIELD:"+field in nodes:
            edge("FIELD:"+field,rid,"RECORDED_FIELD_DECISION")
        # Only the structured writer's own JSON marker establishes a declared link.
        try:
            marker=note.split("Methodology consultation: ",1)[1].split("\nHuman decision evidence:",1)[0]
            linked=json.loads(marker).get("trace_id")
            if isinstance(linked,str) and linked in nodes:
                edge(rid,linked,"DECLARED_METHOD_LOOKUP_REFERENCE")
        except (IndexError,ValueError,TypeError,AttributeError): pass
    # Traverse only explicit links, never infer that an absent referenced record exists.
    selected=set([anchor]) if anchor in nodes else set()
    if anchor and not selected: issues.append("ANCHOR_NOT_FOUND")
    for _ in range(depth):
        related={b if a in selected else a for a,b,_ in edges if a in selected or b in selected}
        selected.update(sorted((related & nodes.keys())-selected)[:max(0,limit-len(selected))])
    if not anchor: selected=set(sorted(nodes)[:limit])
    # Read receipts only for the selected neighborhood; avoid repeatedly
    # reopening the project's full method consultation history.
    for rid in sorted(selected & lookup_rows.keys()):
        try:
            lookup=read_trace_lookup(root,rid,rows=[lookup_rows[rid]])
            if lookup["commit"]!=PINNED_CORPUS:
                issues.append("LOOKUP_SOURCE_PIN_NOT_VERIFIED:"+rid)
                continue
            for hit in lookup["hits"]:
                source=hit["source_id"] or hit["path"]
                node="SOURCE:"+source
                if len(selected)>=limit and node not in selected:
                    issues.append("CONTEXT_LIMIT_REACHED")
                    break
                nodes[node]={"kind":hit["kind"],"artifact":hit["path"],"sha256":hit["sha256"],
                             "grade":hit["evidence_grade"]}
                selected.add(node)
                edge(rid,node,"VERIFIED_LOOKUP_OUTPUT")
        except (ValueError,OSError,KeyError,TypeError):
            issues.append("LOOKUP_TRACE_UNVERIFIED:"+rid)
    return {"schema":"MEU_ARTIGO_SCIENTIFIC_CONTEXT_V1","route":route,
        "nodes":[dict(id=k,**nodes[k]) for k in sorted(selected)],
        "edges":[list(e) for e in sorted(edges) if e[0] in selected and e[1] in selected],
        "unresolved_references":sorted({b for a,b,r in edges if a in selected and b not in nodes})[:limit],
        "record_hashes":sources,"issues":issues,"canonical_state_modified":False,
        "scientific_gate_approved":False,"semantic_dependencies_verified":False}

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
        or trace.get("local_project_binding")!=hashlib.sha256(str(Path(root).resolve()).encode()).hexdigest()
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

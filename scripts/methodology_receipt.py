"""Minimal evidence of a methodology lookup; never a proof of scientific application."""
import hashlib
import json
import re
from datetime import datetime, timezone

TRIGGERS={"FIRST_METHOD_QUESTION","DESIGN_CHANGE","COLLECTION_CHANGE","ANALYSIS_CHANGE","REVIEW_CHANGE","EVALUATION_CHANGE"}
STATES={"RETRIEVED_WITH_REVIEW_REQUIRED","BIBLIOGRAPHIC_LEADS_ONLY","NO_MATCH","PARTIAL_OR_UNAVAILABLE","UNAVAILABLE_OR_BLOCKED"}
SHA=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")

def build(question,trigger,result):
    if not isinstance(trigger,str) or trigger not in TRIGGERS: raise ValueError("INVALID_METHODOLOGY_TRIGGER")
    method=result.get("methodology",{})
    channels={"editorial":method.get("card_status","UNAVAILABLE_OR_BLOCKED"),"pdf":method.get("pdf_status","UNAVAILABLE_OR_BLOCKED"),"lead":result.get("bibliographic_leads",{}).get("status","UNAVAILABLE_OR_BLOCKED")}
    hits=[]
    for kind,records in (("EDITORIAL",method.get("card_hits",[])),("PDF",method.get("pdf_hits",[])),("LEAD",result.get("bibliographic_leads",{}).get("hits",[]))):
        for hit in records:
            hits.append(dict(kind=kind,path=hit.get("path"),sha256=hit.get("sha256") or hit.get("origin_sha256"),pdf_page=hit.get("pdf_page"),evidence_grade=hit.get("citation_grade"),source_id=hit.get("canonical_id") or hit.get("source_id"),commit=hit.get("github_commit")))
    return dict(schema="MEU_ARTIGO_METHOD_LOOKUP_V1",trigger=trigger,attempted=True,recorded_at=datetime.now(timezone.utc).isoformat(),query_sha256=hashlib.sha256(question.encode()).hexdigest(),commit=result.get("commit"),commit_resolution=result.get("commit_resolution"),status=result.get("status"),channels=channels,hits=hits,application_status="NOT_ASSESSED",scientific_gate_approved=False,claims_full_text_read=False)

def validate(receipt):
    if not isinstance(receipt,dict): return False
    if receipt.get("schema")!="MEU_ARTIGO_METHOD_LOOKUP_V1" or not isinstance(receipt.get("trigger"),str) or receipt.get("trigger") not in TRIGGERS or not isinstance(receipt.get("status"),str) or receipt.get("status") not in STATES or receipt.get("attempted") is not True: return False
    if not isinstance(receipt.get("query_sha256"),str) or not SHA.fullmatch(receipt["query_sha256"]): return False
    if receipt.get("scientific_gate_approved") is not False or receipt.get("claims_full_text_read") is not False or receipt.get("application_status")!="NOT_ASSESSED": return False
    if not isinstance(receipt.get("channels"),dict) or set(receipt["channels"])!={"editorial","pdf","lead"}: return False
    if not isinstance(receipt.get("hits"),list): return False
    commit=receipt.get("commit")
    if receipt["hits"] and (not isinstance(commit,str) or not COMMIT.fullmatch(commit)): return False
    if receipt["status"] in {"RETRIEVED_WITH_REVIEW_REQUIRED","BIBLIOGRAPHIC_LEADS_ONLY"} and not receipt["hits"]: return False
    if receipt["status"] in {"NO_MATCH","UNAVAILABLE_OR_BLOCKED"} and receipt["hits"]: return False
    for h in receipt["hits"]:
        if not isinstance(h,dict) or h.get("kind") not in ("EDITORIAL","PDF","LEAD") or not isinstance(h.get("path"),str) or not h["path"].startswith("knowledge/methodology/") or h.get("commit")!=commit or not isinstance(h.get("sha256"),str) or not SHA.fullmatch(h["sha256"]): return False
        if h["kind"]=="PDF" and (type(h.get("pdf_page")) is not int or h["pdf_page"]<1): return False
    return True

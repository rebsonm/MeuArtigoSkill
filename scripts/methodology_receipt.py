"""Minimal evidence of a methodology lookup; never a proof of scientific application."""
import hashlib
import json
import re
from pathlib import Path
from functools import lru_cache
from methodology_snapshot import PINNED_CORPUS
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
            if "evidence_state" in hit: hits[-1]["evidence_state"]=hit["evidence_state"]
            if hit.get("retrieval_basis"): hits[-1]["retrieval_basis"]=hit["retrieval_basis"]
    receipt=dict(schema="MEU_ARTIGO_METHOD_LOOKUP_V1",trigger=trigger,attempted=True,recorded_at=datetime.now(timezone.utc).isoformat(),query_sha256=hashlib.sha256(question.encode()).hexdigest(),ranker=result.get("ranker","legacy"),commit=result.get("commit"),commit_resolution=result.get("commit_resolution"),status=result.get("status"),channels=channels,hits=hits,application_status="NOT_ASSESSED",scientific_gate_approved=False,claims_full_text_read=False)
    if "transport_cache" in result: receipt["transport_cache"]=result["transport_cache"]
    return receipt

GRADES = {"EDITORIAL":"I_EDITORIAL_SYNTHESIS_ONLY",
          "PDF":"PDF_TEXT_EXTRACTED_REVIEW_PENDING",
          "LEAD":"P_BIBLIOGRAPHIC_PROSPECTING_NOT_SOURCE_EVIDENCE"}
CHANNEL_STATES = {
 "editorial": {"RETRIEVED", "NO_MATCH_IN_CATALOG", "UNAVAILABLE_OR_BLOCKED"},
 "pdf": {"RETRIEVED_PDF_PAGES", "NO_MATCH_IN_PUBLIC_PDF_CATALOG",
         "PDF_VERIFIED_BUT_LOCAL_PDF_PARSER_UNAVAILABLE", "ENCRYPTED_PDF_REQUIRES_AUTHORIZED_ACCESS",
         "NO_MATCH_IN_EXTRACTABLE_PDF_TEXT", "NO_CONTEXT_BUDGET", "UNAVAILABLE_OR_BLOCKED"},
 "lead": {"BIBLIOGRAPHIC_LEADS_ONLY", "NO_MATCH", "UNAVAILABLE_OR_BLOCKED"},
}
@lru_cache(maxsize=1)
def source_pins():
    raw=(Path(__file__).resolve().parents[1]/"references/methodology-source-pins.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="417233b2278c55701fe8dd73bc057d15ac28cced16941ac87c1aac828a7129a6":
        raise ValueError("SOURCE_PIN_INDEX_DIGEST_MISMATCH")
    return json.loads(raw)

def pinned_hit(h):
    try:
        row=source_pins().get(h["path"])
        return bool(row and row[3] and row[1]==h["kind"] and row[2]==h["sha256"]
                    and (h["kind"]=="PDF" or row[0]==h["source_id"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False

def validate(receipt):
    if not isinstance(receipt,dict): return False
    if receipt.get("schema")!="MEU_ARTIGO_METHOD_LOOKUP_V1" or not isinstance(receipt.get("trigger"),str) or receipt.get("trigger") not in TRIGGERS or not isinstance(receipt.get("status"),str) or receipt.get("status") not in STATES or receipt.get("attempted") is not True: return False
    if not isinstance(receipt.get("query_sha256"),str) or not SHA.fullmatch(receipt["query_sha256"]): return False
    if receipt.get("scientific_gate_approved") is not False or receipt.get("claims_full_text_read") is not False or receipt.get("application_status")!="NOT_ASSESSED": return False
    if not isinstance(receipt.get("channels"),dict) or set(receipt["channels"])!={"editorial","pdf","lead"}: return False
    if any(not isinstance(v,str) or v not in CHANNEL_STATES[k] for k,v in receipt["channels"].items()): return False
    try:
        stamp=datetime.fromisoformat(receipt["recorded_at"])
        if stamp.utcoffset() is None: return False
    except (KeyError,ValueError,TypeError): return False
    if "transport_cache" in receipt:
        c=receipt["transport_cache"]
        fields={"cache_hits","upstream_fetch_calls","cache_bytes","upstream_bytes","not_stored_capacity"}
        if not isinstance(c,dict) or set(c)!=fields|{"pinned_corpus"} or c["pinned_corpus"]!=PINNED_CORPUS or any(type(c[k]) is not int or c[k]<0 for k in fields) or c["cache_hits"]+c["upstream_fetch_calls"]>10 or c["cache_bytes"]+c["upstream_bytes"]>24_000_000: return False
    if receipt.get("ranker","legacy") not in ("legacy","hybrid_experimental","progressive_experimental","quality_guarded"): return False
    if not isinstance(receipt.get("hits"),list): return False
    commit=receipt.get("commit")
    if receipt["hits"] and (not isinstance(commit,str) or not COMMIT.fullmatch(commit)): return False
    if receipt["status"] in {"RETRIEVED_WITH_REVIEW_REQUIRED","BIBLIOGRAPHIC_LEADS_ONLY"} and not receipt["hits"]: return False
    if receipt["status"] in {"NO_MATCH","UNAVAILABLE_OR_BLOCKED"} and receipt["hits"]: return False
    for h in receipt["hits"]:
        if not isinstance(h,dict) or h.get("kind") not in ("EDITORIAL","PDF","LEAD") or not isinstance(h.get("path"),str) or not h["path"].startswith("knowledge/methodology/") or h.get("commit")!=commit or not isinstance(h.get("sha256"),str) or not SHA.fullmatch(h["sha256"]): return False
        if h.get("evidence_grade")!=GRADES[h["kind"]] or h.get("source_id")=="SRC-0385": return False
        if "retrieval_basis" in h and h["retrieval_basis"] not in {"CONCEPT_FALLBACK_REVIEW_REQUIRED","RANKED_METADATA_REVIEW_REQUIRED"}: return False
        if h.get("retrieval_basis")=="CONCEPT_FALLBACK_REVIEW_REQUIRED" and (h["kind"]!="EDITORIAL" or receipt.get("ranker")!="quality_guarded" or commit!=PINNED_CORPUS): return False
        if "evidence_state" in h:
            from methodology_quality import evidence_state
            if h["evidence_state"] not in (evidence_state(h["kind"]),evidence_state(h["kind"],compact=True)): return False
        if commit==PINNED_CORPUS and not pinned_hit(h): return False
        if h["kind"]=="PDF" and (type(h.get("pdf_page")) is not int or h["pdf_page"]<1): return False
    kinds={h["kind"] for h in receipt["hits"]}
    if any((kind in kinds)!=(receipt["channels"][channel]==status)
           for kind,channel,status in (("EDITORIAL","editorial","RETRIEVED"),
             ("PDF","pdf","RETRIEVED_PDF_PAGES"),("LEAD","lead","BIBLIOGRAPHIC_LEADS_ONLY"))): return False
    if receipt["status"]=="RETRIEVED_WITH_REVIEW_REQUIRED" and not kinds.intersection({"EDITORIAL","PDF"}): return False
    if receipt["status"]=="BIBLIOGRAPHIC_LEADS_ONLY" and kinds!={"LEAD"}: return False
    return True

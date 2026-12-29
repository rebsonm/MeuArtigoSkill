"""Development-only public Python import graph comparison.

This is a small AST baseline inspired by code-graph navigation. It is not
SpannerCG, a runtime call graph, or a language-model/token benchmark.
"""
from __future__ import annotations
import ast
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

ROOT=Path(__file__).resolve().parents[2]
# Exact direct importers inspected in public source, prior to running AST query.
GOLD={
 "scientific_context":{"commit_method_field","method_fill_preflight","research_resume_brief"},
 "methodology_receipt":{"consult_live_methodology","rc6_guard","scientific_context","trace_execution"},
 "method_fill_preflight":{"build_research_workspace","commit_method_field","decision_continuity","local_research_bridge","method_routes","native_chat_dashboard","simulate_research_journeys"},
 "source_report_integrity":{"claim_source_integrity","governance_events","scientific_evidence_tiers","validate_project","verify_sources"},
 "claim_integrity":{"claim_source_integrity","governance_events","scientific_context","scientific_evidence_tiers","validate_project"},
}
def main():
    paths=subprocess.check_output(["git","ls-files","scripts/*.py"],cwd=ROOT,text=True).splitlines()
    sources={Path(p).stem:(ROOT/p).read_text(encoding="utf-8") for p in paths if Path(p).parent==Path("scripts")}
    start=time.perf_counter()
    graph={name:set() for name in sources}; provenance={}
    for name,src in sources.items():
        for item in ast.walk(ast.parse(src)):
            targets=([item.module] if isinstance(item,ast.ImportFrom) and not item.level
                     else [x.name.split(".")[0] for x in item.names] if isinstance(item,ast.Import) else [])
            for target in targets:
                if target in sources and target!=name:
                    graph[name].add(target)
                    provenance.setdefault((name,target),[]).append(item.lineno)
    index_ms=(time.perf_counter()-start)*1000
    records=[]
    for target,expected in GOLD.items():
        lexical={n for n,s in sources.items() if n!=target and re.search(r"\b"+target+r"\b",s)}
        direct={n for n,dependencies in graph.items() if target in dependencies}
        records.append({"target":target,"manual_expected":sorted(expected),"lexical":sorted(lexical),
                        "ast":sorted(direct),"lexical_true_hits":len(lexical&expected),
                        "ast_true_hits":len(direct&expected),
                        "ast_source_lines":{n:sorted(provenance[n,target]) for n in sorted(direct)}})
    def path(source,target):
        queue=deque([(source,[source])]); visited={source}
        while queue:
            n,chain=queue.popleft()
            if n==target: return chain
            for other in sorted(graph[n]-visited):
                visited.add(other); queue.append((other,chain+[other]))
        return []
    result={"scope":"tracked public scripts only","file_count":len(sources),
            "static_import_edges":sum(map(len,graph.values())),
            "source_hashes":{k:hashlib.sha256(v.encode()).hexdigest() for k,v in sorted(sources.items())},
            "index_build_ms":round(index_ms,3),"manual_expected_edges":sum(len(x) for x in GOLD.values()),
            "lexical_candidates":sum(len(x["lexical"]) for x in records),
            "ast_candidates":sum(len(x["ast"]) for x in records),
            "lexical_true_hits":sum(x["lexical_true_hits"] for x in records),
            "ast_true_hits":sum(x["ast_true_hits"] for x in records),
            "import_paths":[path("commit_method_field","methodology_receipt"),path("research_resume_brief","methodology_receipt"),
                            path("validate_project","source_report_integrity")],
            "queries":records,"actual_spannercg_executed":False,"runtime_calls_verified":False,
            "independent_gold_review":False,"token_savings_measured":False}
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()

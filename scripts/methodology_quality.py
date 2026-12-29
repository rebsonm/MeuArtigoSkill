"""Conservative bilingual concept fallback and evidence boundaries.

Pinned curated vocabulary; only a legacy miss may activate candidate ranking.
No embeddings, new source validation, or scientific judgment is implied.
"""
from methodology_rank import normalize, BLOCKED
import re

# Each pair is a specific concept family; AND across distinct concepts.
# No mappings to source IDs, filenames or benchmark query strings.
CONCEPTS = (
    ("saturation", "saturacao"),
    ("code", "codes", "codigo", "codigos", "coding", "codificacao"),
    ("meaning", "meanings", "significado", "significados"),
    ("difference in differences", "differences in differences", "diferencas em diferencas", "did"),
    ("parallel trends", "tendencias paralelas", "parallel trend"),
    ("computational reproducibility", "reprodutibilidade computacional", "computational reproducible"),
    ("input", "inputs", "insumo", "insumos", "entrada", "entradas"),
    ("output", "outputs", "resultado", "resultados", "saidas"),
    ("public dataset", "public datasets", "public data", "dados publicos", "bases publicas", "dataset public"),
    ("reuse", "reusing", "fit", "adequacao", "reutilizacao", "reutilizar", "adequado"),
    ("privacy", "private", "privacidade", "anonimizacao", "confidentiality", "confidencialidade"),
    ("human research", "pesquisa humana", "pesquisa com seres humanos", "human participants", "participantes humanos"),
    ("share", "sharing", "compartilhar", "compartilhamento", "open"),
    ("bibliometrics", "bibliometria", "bibliometric", "bibliometrica"),
    ("knowledge quality", "qualidade do conhecimento", "quality of knowledge"),
    ("responsible referencing", "referencias responsaveis", "referenciamento responsavel", "responsible reference"),
    ("prestige", "prestigio"),
    ("software test", "software tests", "testes de software", "software robustness", "robustness", "robustez de software"),
    ("scientific validation", "validacao cientifica", "scientific validity", "validade cientifica", "evidencia cientifica", "scientific evidence"),
    ("technological reflexivity", "reflexividade tecnologica"),
    ("llm", "llms", "chatbot", "chatbots", "modelos de linguagem"),
    ("commercial claims", "commercial ai", "commercial", "promessas comerciais", "alegacoes comerciais"),
    ("ai", "ia", "inteligencia artificial", "artificial intelligence", "analise automatica"),
    ("case study", "estudo de caso"),
    ("triangulation", "triangulacao"),
    ("systematic review", "revisao sistematica"),
    ("risk of bias", "risco de vies"),
    ("mixed methods", "metodos mistos"),
    ("integration", "integracao"),
)

def concepts(text):
    value=" "+normalize(text)+" "
    return {i for i, group in enumerate(CONCEPTS) if any(" "+normalize(a)+" " in value for a in group)}

def fallback(question, docs, top=2):
    # Source-ID requests must not be broadened.
    if re.search(r"\bSRC-[0-9]{4}\b",question,re.I): return []
    q=concepts(question)
    if len(q)<2: return []
    result=[]
    for d in docs:
        if d.get("operational_disposition") in BLOCKED: continue
        title=concepts(d["title"])
        meta=title|concepts(" ".join(d.get("keywords",[])))
        common=meta&q
        # Two distinct concept anchors AND at least one in title; no generic
        # lexical OR or automatic paraphrase equivalence.
        if len(common)<2 or not title&q: continue
        result.append((len(common),len(title&q),d))
    result.sort(key=lambda v:(-v[0],-v[1],v[2]["path"]))
    # Keep only ties at the best score. Ambiguous > top candidates abstain.
    if not result: return []
    best=[d for a,b,d in result if (a,b)==result[0][:2]]
    return best if len(best)<=top else []

LIMITATIONS = {
    "SRC-0466": "Underlying work and consultation scope not verified. Online interviewing requires checking access, recruitment, consent and contextual limitations; do not generalize its findings or treat its broad catalogue topic as methodological evidence.",
    "SRC-0075": "Prior PDF inspection was for identity and method only, not independent appraisal; survey/preprint rights remain unclear. Verify version, population, method and ethical scope before using any claim.",
    "SRC-0128": "Original version and reading not verified. Distinguish thematic-analysis traditions; coding agreement alone cannot establish interpretive validity. Check original pages and analytic assumptions before application.",
}
def lead_limitation(source_id):
    return LIMITATIONS.get(source_id,"Bibliographic lead only; original version, method, pages, rights and scientific appraisal require verification.")

def evidence_state(kind, *, compact=False):
    if compact:
        return {"stage":"LOCATED_METADATA_ONLY","source_text_returned":False,"scientific_validation":False}
    return {"locator_identified":True,"source_text_returned":kind=="PDF",
            "editorial_excerpt_returned":kind in {"EDITORIAL","LEAD"},
            "full_source_read":False,"scientific_interpretation_verified":False,
            "scientific_validation":False,
            "stage":"PAGE_EXTRACTED_REVIEW_REQUIRED" if kind=="PDF" else "EDITORIAL_EXCERPT_NOT_PRIMARY_SOURCE"}

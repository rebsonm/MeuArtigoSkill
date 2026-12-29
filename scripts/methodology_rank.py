"""Experimental local metadata retrieval: bilingual alias expansion, SQLite FTS5/BM25 and RRF.

No private input is sent to a provider; no embeddings or scientific claims.
The legacy engine remains the default until independent acceptance.
"""
from __future__ import annotations
import re
import sqlite3
import unicodedata

BLOCKED = {"BLOQUEADO_POR_EVIDENCIA", "EXCLUIDO_COM_JUSTIFICATIVA"}
STOP = set("the and for with from how what when which should can into does that about why are is use using do to of in a an on must need my our para como uma com qual quais sobre por del los las con una de da do das dos em o os as a e que um se no na nos nas ao aos pelo pela fazer utilizar posso deve devo ser sobre quais qual quando porque escolha".split())
# General domain vocabulary, not benchmark-specific rules or claims of equivalence.
ALIASES = (
    ("revisao sistematica", "systematic review"), ("revisao integrativa","integrative review"),
    ("revisao de escopo","scoping review"), ("revisao narrativa","narrative review"),
    ("analise tematica","thematic analysis"), ("reflexiva","reflexive"),
    ("estudo de caso","case study"), ("estudos de caso","case studies"),
    ("amostragem","sampling"), ("saturacao","saturation"), ("entrevistas","interviews"),
    ("grupo focal","focus group"), ("teoria fundamentada","grounded theory"),
    ("analise documental","document analysis"), ("analise de conteudo","content analysis"),
    ("metodos mistos","mixed methods"), ("pesquisa acao","action research"),
    ("gramatica institucional","institutional grammar"), ("analise comparativa qualitativa","qualitative comparative analysis","qca"),
    ("rastreamento de processo","process tracing"), ("diferencas em diferencas","difference in differences","did"),
    ("tendencias paralelas","parallel trends"), ("regressao descontínua","regression discontinuity","rdd"),
    ("serie temporal interrompida","interrupted time series"),
    ("meta analise","meta analysis"), ("tamanho de efeito","effect size"),
    ("validade","validity"), ("confiabilidade","reliability"),
    ("questionario","questionnaire"), ("nao resposta","nonresponse"),
    ("bibliometria","bibliometrics","bibliometric"), ("artigo conceitual","conceptual article"),
    ("tipologia","typology"), ("problematizacao","problematization"),
    ("cebola de pesquisa","research onion"), ("artefato","artifact"),
    ("avaliacao","evaluation"), ("reprodutibilidade","reproducibility"),
    ("rastreabilidade","traceability"), ("privacidade","privacy"),
    ("inteligencia artificial generativa","generative ai","genai","llm"),
    ("declaracao","disclosure"), ("reflexividade","reflexivity"),
    ("pesquisa qualitativa","qualitative research"), ("pesquisa quantitativa","quantitative research"),
)

def normalize(text):
    folded="".join(c for c in unicodedata.normalize("NFKD",str(text).casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+",folded))

def tokens(text):
    return {s for s in normalize(text).split() if len(s)>2 and s not in STOP}

def expand(question):
    q=normalize(question)
    terms=tokens(q)
    for group in ALIASES:
        if any(" "+normalize(alias)+" " in " "+q+" " for alias in group):
            terms.update(tokens(" ".join(group)))
    return terms

def rank(question, documents, legacy_score, *, top=5):
    if not isinstance(question,str) or not question.strip() or len(question)>800 or type(top) is not int or not 1<=top<=20:
        raise ValueError("INVALID_METHOD_QUERY")
    docs=[d for d in documents if d.get("operational_disposition") not in BLOCKED]
    exact=re.findall(r"\bSRC-[0-9]{4}\b",question,re.I)
    if exact:
        return [d for d in docs if d.get("source_id","").upper() in {x.upper() for x in exact}][:top]
    query=expand(question)
    original=tokens(question)
    if not query or not original:
        return []
    # A rare irrelevant term must not make a generic one-word overlap enough.
    eligible=[]
    for d in docs:
        title=tokens(d["title"]); body=tokens(" ".join(d.get("keywords",[]))+ " "+d.get("topic",""))
        merged=title|body
        overlap=query&merged
        if overlap and (len(original)==1 or len(overlap)>=2) and len(overlap)/len(original)>=0.34:
            eligible.append(d)
    if not eligible:
        return []
    by_path={d["path"]:d for d in eligible}
    lex=[d["path"] for d in sorted(eligible,key=lambda d:(-legacy_score(question,d),d["path"])) if legacy_score(question,d)>0]
    # Only normalized tokens are admitted into the MATCH expression; SQL is parameterized.
    match=" OR ".join('"'+w+'"' for w in sorted(query))
    with sqlite3.connect(":memory:") as con:
        try:
            con.execute("CREATE VIRTUAL TABLE docs USING fts5(path UNINDEXED, title, keys, tokenize='unicode61')")
        except sqlite3.OperationalError:
            return [by_path[p] for p in lex[:top]]
        con.executemany("INSERT INTO docs VALUES(?,?,?)",[(d["path"],normalize(d["title"]),normalize(" ".join(d.get("keywords",[]))+" "+d.get("topic",""))) for d in eligible])
        bm=[row[0] for row in con.execute("SELECT path FROM docs WHERE docs MATCH ? ORDER BY bm25(docs,0,4,2), path LIMIT 60",(match,))]
    scores={}
    for results in (lex,bm):
        for i,path in enumerate(results,1):
            scores[path]=scores.get(path,0)+1/(20+i)
    return [by_path[p] for p in sorted(scores,key=lambda p:(-scores[p],p))[:top]]

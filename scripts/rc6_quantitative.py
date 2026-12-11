"""Bounded original-source retrieval. No private queries are sent; only catalog URLs.
No persistence of fetched source bytes. URLs are fixed allowlisted catalog entries.
"""
import argparse, datetime, hashlib, html.parser, io, json, re, unicodedata, urllib.request, urllib.parse
from pathlib import Path
CAT=Path(__file__).resolve().parent.parent/'knowledge/quantitative/sources.json'
MAX=16*1024*1024

def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def select(topic, entries, limit=4):
    q=norm(topic); words=set(re.findall(r'\w+',q)); scored=[]
    for e in entries:
        terms=[norm(t) for t in e['topics']]; score=sum((4+len(t.split())) if re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',q) else len(set(t.split())&words)*0.2 for t in terms)
        if score: scored.append((score,e))
    return [e for _,e in sorted(scored,key=lambda x:(-x[0],x[1]['id']))[:limit]]
class Parser(html.parser.HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.skip=0; self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','footer','header'): self.skip+=1
        if not self.skip and tag in ('p','h1','h2','h3','h4','li','section','article','br'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','header'): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip(): self.parts.append(data.strip()+' ')
    def paragraphs(self): return [re.sub(r'\s+',' ',x).strip() for x in ''.join(self.parts).split('\n') if len(x.strip())>60]
class FixedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old=urllib.parse.urlparse(req.full_url); new=urllib.parse.urlparse(newurl)
        if new.scheme!='https' or new.hostname!=old.hostname or new.username or new.password or new.port not in (None,443): raise ValueError('redirect outside exact authorized source host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def retrieve(entry,topic,fetch=None):
    result={**entry,'status':'NOT_RUN','semantic_support':'NOT_ASSESSED'}
    try:
        u=urllib.parse.urlparse(entry['url']);
        if u.scheme!='https' or u.username or u.password or u.port not in (None,443): raise ValueError('invalid source URL')
        if fetch is None:
            opener=urllib.request.build_opener(FixedRedirect()); req=urllib.request.Request(entry['url'],headers={'User-Agent':'MeuArtigo/RC6 public-methodology-read'})
            with opener.open(req,timeout=12) as r: data=r.read(MAX+1); actual_url=r.geturl()
        else: data,actual_url=fetch(entry['url'])
        if len(data)>MAX: raise ValueError('byte limit exceeded')
        result.update({'content_sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'accessed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actual_url':actual_url})
        if entry['format']=='pdf':
            if not data.startswith(b'%PDF'): raise ValueError('not PDF bytes')
            try: from pypdf import PdfReader
            except ImportError: result.update(status='BYTES_ONLY_PARSER_UNAVAILABLE'); return result
            reader=PdfReader(io.BytesIO(data)); candidates=[]
            for i,page in enumerate(reader.pages):
                if i>=400: break
                text=page.extract_text() or ''
                if text.strip(): candidates.append((f'PDF page {i+1}',text))
        else:
            parser=Parser(); parser.feed(data.decode('utf-8','replace')); candidates=[(f'HTML paragraph {i+1}',p) for i,p in enumerate(parser.paragraphs())]
        terms=set(re.findall(r'\w+',norm(topic)))|{w for t in entry['topics'] for w in norm(t).split()}; terms={w for w in terms if len(w)>2 or w=='iv'}
        ranked=sorted(candidates,key=lambda x:-sum(1 for w in terms if re.search(r'\b'+re.escape(w)+r'\b',norm(x[1]))))
        excerpts=[{'locator':loc,'text':text[:1400]} for loc,text in ranked[:3] if any(re.search(r'\b'+re.escape(w)+r'\b',norm(text)) for w in terms)]
        result['excerpts']=excerpts
        result['status']=('INDEX_ONLY' if entry['format']=='index' else 'ABSTRACT_PAGE_ONLY' if entry['format']=='abstract' else 'TEXT_EXCERPTS_RETRIEVED') if excerpts else 'NO_RELEVANT_EXCERPT'
        result['limitations']='Bounded machine extraction; check actual source section/page, rights and claim support; no scientific approval. HTML paragraph is a parser-local locator.'
    except Exception as exc: result.update(status='UNAVAILABLE_OR_FAILED',error=type(exc).__name__+': '+str(exc)[:240])
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--topic',required=True);p.add_argument('--retrieve',action='store_true');p.add_argument('--limit',type=int,default=3,choices=range(1,5));a=p.parse_args();entries=json.loads(CAT.read_text()); chosen=select(a.topic,entries,a.limit)
    print(json.dumps({'scope':'ORIGINAL_SOURCE_ROUTE_NOT_VALIDATED_RAG','results':[retrieve(e,a.topic) if a.retrieve else {**e,'status':'DISCOVERY_ONLY'} for e in chosen]},ensure_ascii=False,indent=2))
if __name__=='__main__': main()

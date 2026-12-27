from pathlib import Path
import requests,time,concurrent.futures,urllib.parse
from bs4 import BeautifulSoup
import re
def parse(src):
    soup=BeautifulSoup(src,'html.parser')
    for el in soup.select('sup,style,script,.mw-editsection,.noprint,.reference'):el.decompose()
    table={tr.th.get_text(' ',strip=True):tr.td.get_text(' ',strip=True) for tr in soup.select('table.infobox tr') if tr.th and tr.td}
    paragraphs=[' '.join(p.get_text().split()) for p in soup.select('p') if not p.find_parent(['table','li','aside','figure'])]
    return table,list(dict.fromkeys(p for p in paragraphs if len(p)>=110))
def fetch(pair):
    i,name=pair
    f=Path('html')/f'{i}.html'
    url='https://en.wikipedia.org/wiki/'+urllib.parse.quote(name)
    if Path('sources.json').exists():
        url=__import__('json').loads(Path('sources.json').read_text(encoding='utf8'))[name]
    if not f.exists():
        time.sleep(1)
        resp=requests.get(url,timeout=40,headers={'User-Agent':'FilmReadingProject/1.0 (https://github.com/turukine/graph-rag-kr2)'})
        resp.raise_for_status()
        f.write_bytes(resp.content)
    t,p=parse(f.read_text(encoding='utf8'))
    print(i,name,t.get('Directed by'),t.get('Running time'),next((x for k,x in t.items() if 'Release' in k),'-')[:45],sum(map(len,p)),flush=True)
if __name__=='__main__':
    Path('html').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for fut in [pool.submit(fetch,x) for x in enumerate(Path('pages.txt').read_text(encoding='utf8').splitlines())]:
            if fut.exception():print(fut.exception())

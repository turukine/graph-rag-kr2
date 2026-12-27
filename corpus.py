from pathlib import Path
import re, json, hashlib, random
from collections import defaultdict, Counter
from itertools import combinations
def dump(file, rows):
    Path(file).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
def read(file):
    return [json.loads(l) for l in Path(file).read_text(encoding='utf8').splitlines()]
def key(s):
    return ' '.join(s.casefold().split())
def uid(s):
    return hashlib.sha256(key(s).encode()).hexdigest()[:14]
def build():
    from collect import parse,urllib
    docs=[]
    for i,name in enumerate(Path('pages.txt').read_text(encoding='utf8').splitlines()):
        html=Path(f'html/{i}.html').read_text(encoding='utf8')
        info,paras=parse(html)
        title=re.sub(r' \([^)]*\)$','',name.replace('_',' '))
        director=info['Directed by']
        year=re.search(r'(?:19|20)\d\d',next(v for k,v in info.items() if k.startswith('Release')))[0]
        minutes=re.search(r'\d+',info['Running time'])[0]
        text=[f'Фильм «{title}» вышел в {year} году. Режиссёр картины — {director}.',
              f'Хронометраж фильма «{title}» — {minutes} мин.']
        for p in paras:
            if sum(map(len,text))>=9000:break
            while len(p)>750:
                pos=p.rfind('. ',0,740)+1
                if pos<200:pos=p.rfind(' ',0,740)
                text.append(p[:pos])
                p=p[pos:].strip()
            if p:text.append(p)
        source='https://en.wikipedia.org/wiki/'+urllib.parse.quote(name)
        rev=re.search(r'"wgRevisionId":(\d+)|Special:Redirect/revision/(\d+)',html)
        if rev:source='https://en.wikipedia.org/w/index.php?oldid='+str(rev[1] or rev[2])
        if Path('sources.json').exists():source=json.loads(Path('sources.json').read_text(encoding='utf8'))[name]
        docs.append(dict(id=uid(title),title=title,text='\n\n'.join(text),source=source,lookup=name))
    assert len({d['id'] for d in docs})==len(docs)==42
    dump('corpus.jsonl',docs)
    print(len(docs),sum(len(d['text']) for d in docs))
if __name__=='__main__':build()

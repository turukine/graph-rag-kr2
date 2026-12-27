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
def build(kb):
    facts=defaultdict(lambda:defaultdict(list))
    for line in Path(kb).read_text(encoding='utf8').splitlines():
        title,rel,obj=[' '.join(x.split()) for x in line.split('|')]
        if obj not in facts[title][rel]:
            facts[title][rel].append(obj)
    docs={}
    for title,f in facts.items():
        if not (len(f['directed_by'])==len(f['release_year'])==1 and f['has_genre'] and f['starred_actors'] and f['written_by']): continue
        if any(';' in x or '«' in x or '»' in x for x in [title]+sum(f.values(),[])):continue
        paragraphs=[f"Фильм «{title}» вышел в {f['release_year'][0]} году. Режиссёр картины — {f['directed_by'][0]}.",
                    f"Жанры фильма «{title}» — {'; '.join(f['has_genre'])}. В главных ролях — {'; '.join(f['starred_actors'])}.",
                    f"Над сценарием фильма «{title}» работали — {'; '.join(f['written_by'])}."]
        docs.setdefault(uid(title),dict(id=uid(title),title=title,text='\n\n'.join(paragraphs),source='https://huggingface.co/datasets/camazlucas/MetaQA/blob/f83854092893610686ab19f2038c039afa9bc643/kb/kb.txt',lookup=title+'|'))
        if sum(len(d['text']) for d in docs.values())>=360000: break
    dump('corpus.jsonl',docs.values())
if __name__=='__main__':
    import sys
    build(sys.argv[1])


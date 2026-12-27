from corpus import *
questions=read('golden_set.jsonl')
docs={key(x['title']):x for x in read('corpus.jsonl')}
chunks={x['id']:x for x in read('chunks.jsonl')}
assert len(questions)==len({q['question'] for q in questions})==40
assert set(Counter((q['type'],q['split']) for q in questions).values())=={5}
def card(title):
    a=chunks[uid(title)+'-1']['text']
    b=chunks[uid(title)+'-2']['text']
    return re.search(r'в (\d+) году',a)[1],a.split(' — ')[1][:-1],re.search(r'(\d+) мин',b)[1]
md=['# Проверка эталонной выборки','','Все запросы относятся к этой коллекции. Для вопросов без ответа фрагментов нет. Нажмите на ID, чтобы открыть статью в соответствующей редакции.']
for q in questions:
    text=q['question']
    a=re.findall('«([^»]+)»',text)[0]
    y,d,_=card(a)
    refs=q['source_ids']
    assert all(s in chunks for s in refs)
    if q['type']=='multi':
        other=[v['title'] for v in docs.values() if v['title']!=a and card(v['title'])[1]==d]
        assert len(other)==1
        b=other[0]
        assert key(b) not in key(docs[key(a)]['text'])
        z,_,t=card(b)
        assert refs[:2]==[uid(a)+'-1',uid(b)+'-1']
        if re.search('минут|длительность|продолжительность|хронометраж',text):
            assert refs[2]==uid(b)+'-2'
            v=t+' мин'
        elif re.search('лет|разниц',text):
            gap=abs(int(y)-int(z))
            v=str(gap)+(' года' if gap in [2,3,4] else ' лет')
        else:v=z
        assert q['answer']==b+' — '+v,(q['answer'],b,v)
    elif q['type']=='overview':
        b=re.findall('«([^»]+)»',text)[1]
        z=card(b)[0]
        assert q['answer']==f'{a} — {y} | {b} — {z} | раньше — '+(a if y<z else b)
    elif q['type']=='fact':assert q['answer']==(d if 'снял' in text else y)
    else:assert not refs and q['answer']=='Недостаточно данных.'
    md+=['',f"### {q['id']} · {q['split']}",'',text,'',f"**Эталон** — {q['answer']}",'']
    for s in refs:
        c=chunks[s]
        md.append(f"- [{s}]({c['source']}) — {c['text']}")
Path('questions.md').write_text('\n'.join(md),encoding='utf8')
print('Проверено',len(questions),'вопросов, в том числе 10 переходов через режиссёра.')



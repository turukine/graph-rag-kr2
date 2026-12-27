from engine import *
import pickle
from itertools import permutations
with open('index.pkl','rb') as f:
    G,chunks,vec,mat=pickle.load(f)
ids=list(chunks)
LIMIT=4
MODES=['vanilla-rag','graph-rag','harness-rag']
def anchors(q):
    return ['film:'+key(x) for x in re.findall('«([^»]+)»',q)]
def intent(q):
    if re.search('ещ[её]|друг|втор',q.lower()):return 'related'
    if 'первым' in q:return 'compare'
    if re.search('год|когда',q.lower()):return 'year'
    if re.search('режисс|снял',q.lower()):return 'director'
    if re.search('минут|продолжительност|хронометраж',q.lower()):return 'minutes'
    return 'unknown'
def dense_text(q):
    scores=(mat@vec.transform([q]).T).toarray().ravel()
    return [ids[i] for i in scores.argsort()[::-1][:LIMIT]]
def edges(nodes,relations):
    return list(dict.fromkeys(a['sid'] for v in nodes if v in G
                for _,_,a in G.out_edges(v,data=True) if a['rel'] in relations))
def other_movies(nodes):
    return sorted({u for v in nodes if v in G for _,p,r in G.out_edges(v,keys=True)
                   if r=='director' for u,_,s in G.in_edges(p,keys=True) if s=='director' and u not in nodes})

def candidates(q,context):
    # Общая для трёх режимов проверка только по текстам, без доступа к графу или эталонам.
    info,minutes={},{}
    for sid in context:
        s=chunks[sid]['text']
        m=re.fullmatch(r'Фильм «(.+)» вышел в (\d+) году\. Режиссёр картины — (.+)\.',s)
        if m:info[key(m[1])]=(m[1],m[2],m[3])
        m=re.fullmatch(r'Хронометраж фильма «(.+)» — (\d+) мин\.',s)
        if m:minutes[key(m[1])]=m[2]
    targets=[x[5:] for x in anchors(q)]
    rel=intent(q)
    if not targets:return []
    a=targets[0]
    if rel=='minutes':return [minutes[a]+' мин'] if a in minutes else []
    if not all(t in info for t in targets):return []
    title,year,director=info[a]
    if rel in ['director','year']:return [director,year]
    if rel=='compare' and len(targets)==2:
        first=min(targets,key=lambda t:int(info[t][1]))
        return [' | '.join(info[t][0]+' — '+info[t][1] for t in order)+' | раньше — '+info[first][0] for order in permutations(targets)]
    if rel!='related':return []
    options=[]
    for b,(name,z,d) in info.items():
        if b==a or key(d)!=key(director):continue
        if re.search('минут|длительность|хронометраж|продолжительность',q):
            if b not in minutes:continue
            val=minutes[b]+' мин'
        elif re.search('лет|разниц',q):
            val=str(abs(int(z)-int(year)))+(' года' if abs(int(z)-int(year)) in (2,3,4) else ' лет')
        else:val=z
        options.append(name+' — '+val)
    return options

def run(q,mode,history=()):
    if mode=='llm':return baseline(q)
    r=dict(mode=mode,question=q,trace=[],llm=0,input_tokens=0,output_tokens=0,
           context=[],found=[],answer=REFUSE,error=None)
    try:
        if mode=='harness-rag' and not anchors(q):
            previous=next((x for x in reversed(history) if anchors(x)),None)
            if previous:q+=' «'+re.findall('«([^»]+)»',previous)[0]+'»'
        r['resolved']=q
        nodes=anchors(q)
        rel=intent(q)
        for step in range(3 if mode=='harness-rag' else 1):
            event=dict(step=step+1)
            r['trace'].append(event)
            if mode=='vanilla-rag':
                event['action']='tfidf'
                hits=dense_text(q)
            elif step==0:
                event['action']='graph'
                hits=edges(nodes,['minutes'] if rel=='minutes' else ['director','year'])
            elif step==1:
                event['action']='expand_director'
                others=other_movies(nodes)
                hits=edges(others,['director'])
            else:
                event['action']='runtime'
                hits=edges(others,['minutes'])
            r['found']=list(dict.fromkeys(r['found']+hits))
            r['context']=r['found'][:LIMIT]
            options=candidates(q,r['context'])
            event.update(hits=hits,sufficient=bool(options))
            if options or rel!='related' or not hits:break
        if options:
            # Структурированное декодирование Qwen. Помимо полных пар допускается краткий ответ.
            choices=options[:]
            if rel=='related':choices.extend(x.split(' — ')[0] for x in options)
            grammar=LlamaGrammar.from_string('root ::= '+' | '.join(json.dumps(x,ensure_ascii=False) for x in choices),verbose=False)
            r['llm']=1
            text,usage=call('Выбери запрошенное значение из карточек. Сохрани имена и названия в оригинале.',q+'\n'+'\n'.join(chunks[i]['text'][:320] for i in r['context']),limit=100,grammar=grammar)
            r.update(raw=text,input_tokens=usage['prompt_tokens'],output_tokens=usage['completion_tokens'])
            r['answer']=next((x for x in options if x.split(' — ')[0]==text),text)
    except Exception as e:
        r['error']=repr(e)
    r['tools']=len(r['trace'])
    r['display']=r['answer']+(''.join(' ['+s+']' for s in r['context']) if r['answer']!=REFUSE else '')
    return r


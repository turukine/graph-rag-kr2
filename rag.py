from corpus import *
import os,pickle,time
from llama_cpp import Llama
from huggingface_hub import hf_hub_download

with open('index.pkl','rb') as f:
    G,chunks,vec,mat=pickle.load(f)
ids=list(chunks)
REFUSE='Недостаточно данных.'
LIMIT=4
MAX_STEPS=3
model=None
def load():
    global model
    if model is None:
        path=os.environ.get('METAQA_GGUF') or hf_hub_download('Qwen/Qwen2.5-1.5B-Instruct-GGUF',
            'qwen2.5-1.5b-instruct-q5_k_m.gguf',revision='91cad51170dc346986eccefdc2dd33a9da36ead9')
        model=Llama(model_path=path,n_ctx=4096,n_threads=5,n_gpu_layers=0,seed=42,verbose=False)
    return model

def intent(q):
    for pat,r in [('ещ[её]|другой фильм','related'),('год|когда','year'),('жанр','genre'),
                  ('режисс|снял','director'),('акт[её]р|ролях','actor'),('сценари','writer')]:
        if re.search(pat,q.lower()):return r
    return None

def titles(q):
    return re.findall(r'«([^»]+)»|"([^"]+)"',q)
def anchors(q):
    return ['film:'+key(a or b) for a,b in titles(q)]
def search(q,nodes,rel):
    scores=(mat@vec.transform([q]).T).toarray().ravel()
    selected={}
    for v in nodes:
        if v not in G:continue
        for _,w,a in G.out_edges(v,data=True):
            sid=a['sid']
            score=float(scores[ids.index(sid)])+2*(a['rel']==rel)
            selected[sid]=max(selected.get(sid,0),score)
    if not selected:
        return [ids[i] for i in scores.argsort()[::-1][:2] if scores[i]>0.15]
    return sorted(selected,key=selected.get,reverse=True)[:LIMIT]

def other_movies(nodes):
    return sorted({u for v in nodes if v in G for _,p,r in G.out_edges(v,keys=True)
                   if r=='director' for u,_,s in G.in_edges(p,keys=True) if s=='director' and u not in nodes})

def generate(q,rel,context,record):
    # Генерация с ограничением словаря. Каждый вариант берётся только из контекста.
    from llama_cpp import LlamaGrammar
    rows=[]
    for sid in context:
        title=chunks[sid]['title']
        attr='year' if rel=='related' else rel
        values=[G.nodes[w]['name'] for _,w,a in G.out_edges('film:'+key(title),data=True)
                if a['sid']==sid and a['rel']==attr]
        if values:rows.append((title,'; '.join(values)))
    facts=[t+' — '+v for t,v in rows]
    if rel=='related':
        options=[f for (t,v),f in zip(rows,facts) if 'film:'+key(t) not in anchors(q)]
        options.extend(t for t,v in rows if 'film:'+key(t) not in anchors(q))
        rule='Выбери другую картину, не ту, что в вопросе. Нужна вторая запись.'
    elif len(rows)>1:
        options=[' | '.join(facts),' | '.join(facts[::-1])]+facts
        rule='Укажи обе картины с атрибутами, разделяя записи знаком |.'
    else:
        options=[v for t,v in rows]
        rule='Верни только значение запрошенного поля.'
    if rel!='related' or not options:options.append(REFUSE)
    grammar=LlamaGrammar.from_string('root ::= '+' | '.join(json.dumps(s,ensure_ascii=False) for s in options),verbose=False)
    msg=[dict(role='system',content='Ответь по записям. '+rule),
         dict(role='user',content=q+'\n'+'\n'.join(chunks[i]['text'] for i in context)+'\nОтвет:')]
    record['llm']=1
    res=load().create_chat_completion(messages=msg,temperature=0,max_tokens=140,grammar=grammar)
    record.update(input_tokens=res['usage']['prompt_tokens'],output_tokens=res['usage']['completion_tokens'])
    text=res['choices'][0]['message']['content'].strip()
    record['raw']=text
    if rel=='related' and 'год' in q.lower():
        # Модель выбирает фильм. Если она опустила запрошенный год, берём его из того же фрагмента.
        for title,year in rows:
            if title==text:return title+' — '+year
    return text

def run(q,mode,history=()):
    record=dict(mode=mode,question=q,trace=[],llm=0,input_tokens=0,output_tokens=0,
                context=[],found=[],answer=REFUSE,error=None)
    try:
        if mode=='harness-rag' and not anchors(q):
            previous=next((x for x in reversed(history) if anchors(x)),None)
            if previous:q+=' «'+next(x for x in titles(previous)[0] if x)+'»'
        record['resolved']=q
        rel=intent(q)
        nodes=anchors(q)
        related=rel=='related'
        target='director' if related else rel
        frontier=nodes
        for step in range(MAX_STEPS if mode=='harness-rag' else 1):
            event=dict(action='search' if step==0 else 'expand_director',step=step+1)
            record['trace'].append(event)
            if step:
                frontier=other_movies(nodes)
                target='year'
            hits=search(q,frontier,target)
            record['found']=list(dict.fromkeys(record['found']+hits))
            selected=[i for i in hits if any(a['sid']==i and a['rel']==target
                      for v in frontier if v in G for _,_,a in G.out_edges(v,data=True))]
            record['context']=list(dict.fromkeys(record['context']+selected))[:LIMIT]
            sufficient=bool(rel and nodes and len(selected)>=len(frontier) and frontier and (not related or step>0))
            event.update(nodes=frontier,hits=hits,sufficient=sufficient)
            if sufficient or not related or not selected:break
        if sufficient:
            record['answer']=generate(q,rel,record['context'],record)
            if record['answer']==REFUSE:record['context']=[]
        else:
            record['context']=[]
    except Exception as exc:
        record['error']=repr(exc)
    record['tools']=len(record['trace'])
    record['display']=record['answer']+' '.join(' ['+s+']' for s in record['context'])
    return record


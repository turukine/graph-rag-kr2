from corpus import *
import pandas as pd
def calculate():
    gold={q['id']:q for q in read('golden_set.jsonl') if q['split']=='test'}
    docs={d['id']:d for d in read('chunks.jsonl')}
    judgments={(x['mode'],x['id']):x for x in read('judgments.jsonl')}
    rows=[]
    def parts(s):
        return {key(p) for p in s.split(' | ')}
    for r in read('baseline.jsonl')+read('results.jsonl'):
        q=gold[r['id']]
        j=judgments[r['mode'],r['id']]
        assert j['answer']==r['answer'] and j['reference']==q['answer']
        generated=r['answer']
        failed=bool(r['error'])
        refusal=generated=='Недостаточно данных.'
        row=dict(mode=r['mode'],id=r['id'],type=q['type'],judge=j['score'],errors=int(failed))
        if q['type']=='unknown':
            row['refusal']=int(refusal and not failed)
        else:
            row['correct']=int(not failed and parts(generated)==parts(q['answer']))
            if r['mode']!='llm':
                refs=set(q['source_ids'])
                row['recall']=0 if failed else len(refs.intersection(r['found']))/len(refs)
                cited={s for s in r['context'] if '['+s+']' in r['display']}
                # Три утверждения сравнения: два года и порядок. У маршрута два: фильм и атрибут.
                n={'overview':3,'multi':2,'fact':1}[q['type']]
                supported=0
                if not failed and not refusal:
                    if q['type']=='overview':
                        a,b=generated.split(' | ')[:2]
                        years=[]
                        for part in (a,b):
                            title,y=part.split(' — ')
                            ok=any(docs[s]['title']==title and f'в {y} году' in docs[s]['text'] for s in cited)
                            supported+=int(ok)
                            years.append((int(y),title))
                        supported+=int(supported==2 and generated.endswith('раньше — '+min(years)[1]))
                    elif q['type']=='multi':
                        supported=int(refs.issubset(cited) and generated==q['answer'])*2
                    else:
                        phrase=('Режиссёр картины — '+generated+'.' if 'снял' in q['question'] else 'в '+generated+' году')
                        supported=int(any(phrase in docs[s]['text'] for s in cited&refs))
                row.update(supported=supported,claims=n if not refusal else 1)
        for k in ['llm','tools','input_tokens','output_tokens']:row[k]=r[k]
        rows.append(row)
    df=pd.DataFrame(rows)
    assert len(df)==80 and df.groupby(['mode','id']).size().eq(1).all() and df.id.nunique()==20
    output=[]
    for mode,g in df.groupby('mode'):
        for typ,s in [('all',g),*g.groupby('type')]:
            values=s[['correct','recall','refusal','judge','llm','tools','input_tokens','output_tokens']].mean().to_dict()
            if s.claims.sum():values['grounded']=s.supported.sum()/s.claims.sum()
            output.append(dict(mode=mode,type=typ,n=len(s),**values,errors=s.errors.sum()))
    report=pd.DataFrame(output).set_index(['mode','type']).round(4)
    report.to_csv('metrics.csv')
    df.to_csv('per_question.csv',index=False)
    return report
if __name__=='__main__':print(calculate().to_string())

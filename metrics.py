from corpus import *
import pandas as pd
def calculate():
    gold={q['id']:q for q in read('golden_set.jsonl') if q['split']=='test'}
    docs={d['id']:d for d in read('chunks.jsonl')}
    rows=[]
    def parts(s):
        return {key(p) for p in s.split(' | ')}
    for r in read('results.jsonl'):
        q=gold[r['id']]
        unknown=q['type']=='unknown'
        refusal=r['answer']=='Недостаточно данных.'
        failed=r['error'] is not None
        row=dict(mode=r['mode'],id=r['id'],type=q['type'],errors=int(failed))
        if unknown:
            row['refusal']=int(refusal and not failed)
        else:
            row['recall']=0 if failed else len(set(q['source_ids'])&set(r['found']))/len(q['source_ids'])
            row['correct']=int(not failed and parts(r['answer'])==parts(q['answer']))
            # Одно утверждение на пару фильм–значение. Отказ получает 0 из 1.
            claims=[] if refusal or failed else r['answer'].split(' | ')
            def evidence(claim):
                if ' — ' in claim:
                    title,value=claim.split(' — ',1)
                else:
                    title=re.search('«([^»]+)»',q['question'])[1]
                    value=claim
                for sid in r['context']:
                    d=docs[sid]
                    if key(title)!=key(d['title']):continue
                    if re.fullmatch(r'\d{4}',value):
                        if f'в {value} году' in d['text']:return True
                    elif 'жанр' in q['question'].lower():
                        if '— '+value+'. В главных ролях' in d['text']:return True
                    elif 'Режиссёр картины — '+value+'.' in d['text']:return True
                return False
            row.update(supported=sum(map(evidence,claims)),claims=max(1,len(claims)))
            if row['supported']<row['claims']:row['correct']=0
        for k in ['llm','tools','input_tokens','output_tokens']:row[k]=r[k]
        rows.append(row)
    df=pd.DataFrame(rows)
    assert len(df)==40 and df.groupby(['mode','id']).size().eq(1).all() and df.id.nunique()==20
    output=[]
    for mode,g in df.groupby('mode'):
        for typ,s in [('all',g),*g.groupby('type')]:
            values=s[['correct','recall','refusal','llm','tools','input_tokens','output_tokens']].mean().to_dict()
            if s.claims.sum():values['grounded']=s.supported.sum()/s.claims.sum()
            output.append(dict(mode=mode,type=typ,n=len(s),**values,errors=s.errors.sum()))
    report=pd.DataFrame(output).set_index(['mode','type']).round(4)
    report.to_csv('metrics.csv')
    return report
if __name__=='__main__':print(calculate().to_string())

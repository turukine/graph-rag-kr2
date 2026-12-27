from rag import *
import sys
def evaluate(split):
    questions=[q for q in read('golden_set.jsonl') if q['split']==split]
    assert Counter(q['type'] for q in questions)==dict(fact=5,multi=5,overview=5,unknown=5)
    file='results.jsonl' if split=='test' else 'dev.jsonl'
    with open(file,'w',encoding='utf8') as out:
        for q in questions:
            for m in ['classic-rag','harness-rag']:
                r=run(q['question'],m)
                out.write(json.dumps(dict(id=q['id'],**r),ensure_ascii=False)+'\n')
                out.flush()
                print(q['id'],m,r['answer'],r['error'],flush=True)
    if split=='dev':
        h=['Кто снял «Snow Dogs»?']
        dump('dialog.jsonl',[run(h[0],'harness-rag'),run('А в каком году?', 'harness-rag',h)])
if __name__=='__main__':evaluate(sys.argv[1])

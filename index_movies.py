from corpus import *
import networkx as nx
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer

def extract():
    graph=nx.MultiDiGraph()
    chunks={}
    triples=[]
    for doc in read('corpus.jsonl'):
        title=doc['title']
        film='film:'+key(title)
        graph.add_node(film,name=title,kind='film')
        for n,p in enumerate(doc['text'].split('\n\n'),1):
            sid=doc['id']+'-'+str(n)
            assert sid not in chunks
            chunks[sid]=dict(id=sid,title=title,text=p,source=doc['source'],lookup=doc['lookup'])
            if n==1:
                year,director=re.fullmatch(r'Фильм «.+?» вышел в (\d+) году\. Режиссёр картины — (.+)\.',p).groups()
                values={'year':year,'director':director}
            elif n==2:
                genre,actor=re.fullmatch(r'Жанры фильма «.+?» — (.+)\. В главных ролях — (.+)\.',p).groups()
                values={'genre':genre,'actor':actor}
            else:
                values={'writer':p.rsplit(' — ',1)[1][:-1]}
            for rel,items in values.items():
                for label in items.split('; '):
                    kind=rel if rel in ['year','genre'] else 'person'
                    node=kind+':'+key(label)
                    graph.add_node(node,name=label,kind=kind)
                    graph.add_edge(film,node,key=rel,rel=rel,sid=sid)
                    triples.append(dict(title=title,relation=rel,value=label,sid=sid))
    dump('chunks.jsonl',chunks.values())
    dump('triples.jsonl',triples)
    dump('entities.jsonl',[dict(id=v,**a) for v,a in graph.nodes(data=True)])
    nx.write_graphml(graph,'movies.graphml')
    vec=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,4),min_df=2)
    mat=vec.fit_transform([c['text'] for c in chunks.values()])
    with open('index.pkl','wb') as f:
        pickle.dump((graph,chunks,vec,mat),f)
    sample=random.Random(42).sample(triples,20)
    for t in sample:print(t['relation'],t['value'],'|',chunks[t['sid']]['text'])
    print(len(graph),graph.size(),len(chunks))
if __name__=='__main__':extract()

from corpus import *
pairs=[
('Snow Dogs','Beethoven','Brian Levant','2002','1992','Comedy','Comedy; Family'),
('The Wolf Man','Operation Pacific','George Waggner','1941','1951','Drama; Horror','War'),
('Radioland Murders','Bean','Mel Smith','1994','1997','Comedy','Comedy'),
('The Ice Storm','Hulk','Ang Lee','1997','2003','Drama','Action'),
('My Favorite Season','Alice and Martin','André Téchiné','1993','1998','Drama','Drama; Romance'),
('Captain Ron','Night of the Comet','Thom Eberhardt','1992','1984','Comedy','Horror'),
('The Shawshank Redemption','The Mist','Frank Darabont','1994','2007','Drama','Horror'),
('A Pure Formality','Malèna','Giuseppe Tornatore','1994','2000','Thriller','Drama'),
('The Accused','Love Field','Jonathan Kaplan','1988','1992','Drama','Drama'),
('Dogville','Dancer in the Dark','Lars von Trier','2003','2000','Drama','Drama; Musical')]
questions=[]
for i,(a,b,d,y,z,g,h) in enumerate(pairs):
    def add(typ,q,ans,sources):
        questions.append(dict(id=typ+str(i+1),type=typ,question=q,answer=ans,source_ids=[uid(t)+'-'+str(n) for t,n in sources],split='dev' if i<5 else 'test'))
    if i%2:add('fact',f'В каком году вышел фильм «{b}»?',z,[(b,1)])
    else:add('fact',f'Кто снял «{a}»?',d,[(a,1)])
    add('multi',f'Какой ещё фильм снял режиссёр «{a}» и в каком году он вышел?',f'{b} — {z}',[(a,1),(b,1)])
    if i%2:
        add('overview',f'Сопоставь годы выхода фильмов «{a}» и «{b}».',f'{a} — {y} | {b} — {z}',[(a,1),(b,1)])
    else:
        add('overview',f'Сравни жанры картин «{a}» и «{b}».',f'{a} — {g} | {b} — {h}',[(a,2),(b,2)])
    ask=['Каков бюджет','Каковы сборы','Кто композитор','Кто оператор','Какова длительность','Где проходили съёмки','Каков бюджет','Кто продюсер','Какой рейтинг','Сколько наград у']
    add('unknown',f'{ask[i]} фильма «{b}»?','Недостаточно данных.',[])
dump('golden_set.jsonl',questions)

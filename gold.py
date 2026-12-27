from corpus import *
pairs=[
('Snow Dogs', 'Beethoven', 'Brian Levant', '2002', '1992'),
('The Wolf Man', 'Operation Pacific', 'George Waggner', '1941', '1951'),
('Radioland Murders', 'Bean', 'Mel Smith', '1994', '1997'),
('The Ice Storm', 'Hulk', 'Ang Lee', '1997', '2003'),
('My Favorite Season', 'Alice and Martin', 'André Téchiné', '1993', '1998'),
('Captain Ron', 'Night of the Comet', 'Thom Eberhardt', '1992', '1984'),
('The Shawshank Redemption', 'The Mist', 'Frank Darabont', '1994', '2007'),
('A Pure Formality', 'Malèna', 'Giuseppe Tornatore', '1994', '2000'),
('The Accused', 'Love Field', 'Jonathan Kaplan', '1988', '1992'),
('Dogville', 'Dancer in the Dark', 'Lars von Trier', '2003', '2000')]
questions=[]
requests=[
'Какой ещё фильм снял режиссёр «Snow Dogs» и в каком году он вышел?',
'Назови другую картину постановщика «The Wolf Man» и её хронометраж в минутах.',
'Как называется вторая работа режиссёра «Radioland Murders» в каталоге и сколько лет разделяет их премьеры?',
'Какой другой фильм режиссёра «The Ice Storm» представлен в подборке и какова его длительность?',
'Найди вторую ленту режиссёра «My Favorite Season» и укажи год её выхода.',
'Какой ещё фильм снял режиссёр «Captain Ron» и в каком году он вышел?',
'Как называется другая картина режиссёра «The Shawshank Redemption» и сколько минут она идёт?',
'Назови другую ленту режиссёра «A Pure Formality» и разницу между годами их выхода.',
'Укажи название и продолжительность другого фильма постановщика «The Accused».',
'Назови второй фильм режиссёра «Dogville» из коллекции и год его премьеры.']
unknown=['Какова цена билета на первый сеанс','Сколько билетов продали в Казани на премьеру','Кто дублировал главную роль на латышском языке для показа','Какой номер был у первого съёмочного дубля','Какова себестоимость печати одной афиши','Кто проверял билеты на первом показе','Сколько зрителей в Самаре посетили первый сеанс','Какова стоимость одного билета на премьеру в Омске для','Сколько рекламных плакатов изготовили для проката','Кем был подписан первый билет на премьеру']
lengths=[87,111,89,138,120,95,126,108,102,140]
for i,(a,b,d,y,z,*_) in enumerate(pairs):
    def add(typ,q,ans,sources):
        questions.append(dict(id=typ+str(i+1),type=typ,question=q,answer=ans,source_ids=[uid(t)+'-'+str(n) for t,n in sources],split='dev' if i<5 else 'test'))
    if i%2:add('fact',f'В каком году вышел фильм «{b}»?',z,[(b,1)])
    else:add('fact',f'Кто снял «{a}»?',d,[(a,1)])
    value=[z,str(lengths[i])+' мин',str(abs(int(y)-int(z)))+(' года' if abs(int(y)-int(z)) in (2,3,4) else ' лет'),str(lengths[i])+' мин',z][i%5]
    add('multi',requests[i],b+' — '+value,[(a,1),(b,1)]+([(b,2)] if i%5 in [1,3] else []))
    add('overview',f'Сопоставь годы выхода фильмов «{a}» и «{b}». Какой вышел первым?',f'{a} — {y} | {b} — {z} | раньше — '+(a if y<z else b),[(a,1),(b,1)])
    add('unknown',f'{unknown[i]} фильма «{b}»?','Недостаточно данных.',[])
dump('golden_set.jsonl',questions)

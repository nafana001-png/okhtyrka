from copy import deepcopy
from datetime import datetime,timedelta
from .widget import *
from .live import select,SourceRejected,normalize,signals

NOW=datetime(2026,12,27,1,42,tzinfo=KYIV)
slots={'1.1':[], '1.2':[], '2.1':[], '2.2':[('22:00 – 00:00','2 год. 00 хв.')],
       '3.1':[('20:00 – 22:00','2 год. 00 хв.')],'3.2':[('18:00 – 20:00','2 год. 00 хв.')],
       '4.1':[('16:00 – 20:00','4 год. 00 хв.')],'4.2':[('14:00 – 18:00','4 год. 00 хв.')],
       '5.1':[('12:00 – 16:00','4 год. 00 хв.')],'5.2':[('10:00 – 14:00','4 год. 00 хв.')],
       '6.1':[('08:00 – 12:00','4 год. 00 хв.')],'6.2':[('08:00 – 10:00','2 год. 00 хв.')]}
data={'stamp':'Оновлено дані по відключенням на: 27.12.2026, 01:30','rows':[
      {'parts':['Черга '+q,'\n'.join(x for pair in pairs for x in pair)],'intervals':[list(p) for p in pairs]}
       for q,pairs in slots.items()]}
w=parse(data,NOW)
assert w['confirmed'] is False
assert w['rows']['2.2']=='22:00–24:00' and w['totalMinutes']['2.2']==120
assert w['rows']['2.1']=='Без планових відключень' and w['totalMinutes']['2.1']==0
assert len(normalize(w))==12
def refuse(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected refusal')
for mutation in [
    lambda d:d.update(stamp='Оновлено дані по відключенням на: 26.12.2026, 23:50'),
    lambda d:d.update(stamp='Оновлено дані по відключенням на: 27.12.2026, 00:01'),
    lambda d:d.update(stamp='Оновлено дані по відключенням на: 27.12.2026, 02:00'),
    lambda d:d['rows'].pop(),
    lambda d:d['rows'][1].update(parts=['Черга 1.1','']),
    lambda d:d['rows'][3]['intervals'][0].__setitem__(1,'3 год. 00 хв.'),
    lambda d:d['rows'][3]['parts'].__setitem__(1,'Помилка'),
    lambda d:d['rows'][3]['intervals'].append(['23:00 – 00:00','1 год. 00 хв.']),
]:
    bad=deepcopy(data);mutation(bad);refuse(lambda:parse(bad,NOW))
prior=NOW-timedelta(hours=3)
tg=[(prior,1,'графіки погодинних відключень на 27.12.2026',True)]
assert signals(tg,NOW)[0]==prior
assert signals([(prior,1,'27 грудня діятимуть графіки погодинних відключень',True)],NOW)[0]==prior
assert select(NOW,None,None,tg,widget=w)['confirmed'] is True
assert select(NOW,None,None,tg,widget=w)['channels']==['operator-widget','telegram']
refuse(lambda:select(NOW,None,None,None,widget=w))
refuse(lambda:select(NOW,None,None,[(prior,1,'графіки погодинних відключень на 26.12.2026',True)],widget=w))
refuse(lambda:select(NOW,None,None,tg+[(NOW,2,'введені графіки аварійних відключень',False)],widget=w))
refuse(lambda:select(NOW,None,None,tg+[(NOW,2,'',True)],widget=w))
refuse(lambda:select(NOW,None,None,tg,ValueError('emergency or unknown mode'),w))
r={**w,'confirmed':True,'source':'Lapka','time':'01:40'}
assert select(NOW,None,r,None,widget=w)['channels']==['operator-widget','lapka']
conflict=deepcopy(r);conflict['rows']['1.1']='00:00–01:00';conflict['totalMinutes']['1.1']=60
refuse(lambda:select(NOW,None,conflict,tg,widget=w))
empty={**w,'mode':'none','rows':{q:'Без планових відключень' for q in GROUPS},'totalMinutes':{q:0 for q in GROUPS}}
refuse(lambda:select(NOW,None,None,tg,widget=empty))
gold=deepcopy(w);gold['rows']['2.2']='22:00–23:00, 23:00–24:00'
assert select(NOW,None,r,tg,widget=gold)['confirmed'] is True
print('PASS widget current day, 12 groups, durations, midnight, malformed/stale/duplicate/conflict/emergency and independent date guards')

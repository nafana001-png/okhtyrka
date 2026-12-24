"""No network or secrets needed for deterministic regression cases."""
from copy import deepcopy
from datetime import datetime,timedelta
import json
from unittest.mock import patch
from .live import *

NOW=datetime(2026,12,24,19,0,tzinfo=KYIV)
POST=NOW.replace(hour=17,minute=58)
DAY=NOW.date().isoformat()
rows={q:'10:00–12:00' for q in GROUPS}
totals={q:120 for q in GROUPS}
primary={'date':DAY,'time':'19:00','rows':rows,'totalMinutes':totals,'source':OFFICIAL,
         'mode':'scheduled','postedAt':POST.isoformat(),'confirmed':True}
reserve={**primary,'source':'Lapka','time':'18:56'}
text='Командою НЕК "Укренерго" внесено зміни в обсяг застосування графіків погодинних відключень на 24-12-2026.'.casefold()
tg=[(POST,100,text,True)]
def refuse(fn):
    try: fn()
    except SourceRejected: return
    raise AssertionError('Expected safety refusal')
assert select(NOW,primary,reserve,tg)['source']==BOTH
assert select(NOW,primary,None,tg)['source']==TG_BOTH
assert select(NOW,None,reserve,None)['source']=='Lapka'
assert select(NOW,primary,reserve,None)['source']==BOTH
refuse(lambda:select(NOW,primary,None,None))
refuse(lambda:select(NOW,None,None,tg))
refuse(lambda:select(NOW,primary,None,[(POST-timedelta(minutes=10),100,text,True)]))
refuse(lambda:select(NOW,primary,reserve,tg+[(POST+timedelta(minutes=10),101,text,True)]))
refuse(lambda:select(NOW,primary,None,tg+[(POST+timedelta(minutes=10),101,'',True)]))
refuse(lambda:select(NOW,primary,None,tg,ValueError('emergency or unknown mode')))
refuse(lambda:select(NOW,primary,reserve,tg+[(POST+timedelta(minutes=5),101,'введені графіки аварійних відключень',False)]))
refuse(lambda:select(NOW,primary,reserve,tg+[(POST+timedelta(minutes=5),101,'скасовані ГПВ, введені графіки аварійних відключень'.casefold(),False)]))
assert select(NOW,primary,reserve,tg+[(POST+timedelta(minutes=5),101,'введені графіки аварійних відключень',False),(POST+timedelta(minutes=10),102,'графіки аварійних відключень скасовані',False)])['source']==BOTH
conflict=deepcopy(reserve);conflict['rows']['1.1']='12:00–14:00'
refuse(lambda:select(NOW,primary,conflict,tg))
merged=deepcopy(reserve);merged['rows']['1.1']='10:00–11:00, 11:00–12:00'
assert select(NOW,primary,merged,tg)['source']==BOTH
bad=deepcopy(reserve);bad['totalMinutes']['1.2']=0
refuse(lambda:select(NOW,primary,bad,tg))
# Public Telegram HTML shape. IDs and timestamps come from the message wrapper, not a client clock.
html=f'<div class="tgme_widget_message" data-post="SumyEnergo/100"><div class="tgme_widget_message_text">{text}</div><a class="tgme_widget_message_photo_wrap"></a><time datetime="{POST.isoformat()}">17:58</time></div>'
items=telegram(NOW,lambda _:html.encode())
assert items==[(POST,100,text,True)]
assert signals(items,NOW)[0]==POST
refuse(lambda:telegram(NOW,lambda _:html.replace('SumyEnergo/','OtherChannel/').encode()))
# Official current-date metadata, latest post by createdAt, all 12 rows, actual image date.
from .sumy_news import Post, Outage
old=Post(1,NEWS_URL+'/1/gpv-today',NOW.date(),POST-timedelta(hours=2),'https://www.soe.com.ua/old.png')
new=Post(2,NEWS_URL+'/2/gpv-today',NOW.date(),POST,'https://www.soe.com.ua/new.png')
seen=[]
def download(url):
    seen.append(url)
    return b'page' if url.startswith(NEWS_URL) else b'image'
with patch('power_sources.live.parse_news',return_value=([old,new],NOW.date()-timedelta(days=1))),patch('power_sources.live.parse_image',return_value=({q:(Outage(600,720),) for q in GROUPS},{})):
    result=official(NOW,download)
    assert result['rows']==rows and result['sourceUrl']==new.url and seen[-1]==new.image_url
with patch('power_sources.live.parse_news',return_value=([old,new],NOW.date()-timedelta(days=1))),patch('power_sources.live.parse_image',return_value=({q:(Outage(600,720),) for q in GROUPS[1:]},{GROUPS[0]:'unknown'})):
    refuse(lambda:official(NOW,download))
with patch('power_sources.live.parse_news',return_value=([old,new],NOW.date()-timedelta(days=1))),patch('power_sources.live.parse_image',side_effect=ValueError('wrong image day')):
    try:official(NOW,download)
    except ValueError:pass
    else:raise AssertionError('wrong date should be refused')
print('PASS official precedence, reserve, emergency, unknown revision, 12-row consistency, date and Telegram checks')

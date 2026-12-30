"""Dated Sumyoblenergo news tables, independently validated Lapka and operator Telegram.

Never use the site widget's client-generated clock or guess emergency mode.
Only the operator's public news pages and images are fetched, not its protected API.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from zoneinfo import ZoneInfo

from .sumy_news import parse_news, parse_image, NEWS_URL, GROUPS
from .widget import fetch as widget_fetch, SOURCE as WIDGET_SOURCE

KYIV=ZoneInfo('Europe/Kyiv')
TG_URL='https://t.me/s/SumyEnergo'
OFFICIAL='АТ «Сумиобленерго» · офіційна таблиця'
BOTH='АТ «Сумиобленерго» · таблиця + Лапка'
TG_BOTH='АТ «Сумиобленерго» · таблиця + Telegram'
MAX_SCAN=5

class SourceRejected(ValueError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def get(url,limit=2*1024*1024):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname not in ('www.soe.com.ua','t.me'):
        raise SourceRejected('unexpected source')
    req=Request(url,headers={'User-Agent':'OkhtyrkaDaily/8.8 (public schedule verification)',
        'Accept':'text/html,image/png;q=0.9','Cache-Control':'no-cache'})
    with build_opener(NoRedirect()).open(req,timeout=12) as r:
        raw=r.read(limit+1)
    if len(raw)>limit:
        raise SourceRejected('source too large')
    return raw

def fmt(m):
    return f'{m//60:02d}:{m%60:02d}'

def official(now, download=get):
    posts=[]
    for page in range(1,MAX_SCAN+1):
        markup=download(NEWS_URL+('' if page==1 else f'?page={page}')).decode('utf-8')
        found,last=parse_news(markup)
        posts.extend(found)
        if last is not None and last<now.date():
            break
        if not found and last is None:
            raise SourceRejected('official news not confirmed')
    else:
        raise SourceRejected('official news coverage incomplete')
    candidates={p.id:p for p in posts if p.day==now.date()}
    if not candidates:
        raise SourceRejected('no official post for date')
    post=max(candidates.values(),key=lambda p:(p.posted,p.id))
    if post.posted>now or now-post.posted>timedelta(hours=30) or not post.image_url:
        raise SourceRejected('official date or revision not confirmed')
    groups,unknown=parse_image(download(post.image_url),post.day)
    if unknown or set(groups)!=set(GROUPS):
        raise SourceRejected('official table incomplete')
    rows={}; totals={}
    for q, intervals in groups.items():
        previous=0; parts=[]; total=0
        for interval in intervals:
            start,end=interval.start,interval.end
            if not (previous<=start<end<=1440 and start%30==0 and end%30==0):
                raise SourceRejected('official interval invalid')
            parts.append(fmt(start)+'–'+fmt(end))
            total+=end-start;previous=end
        rows[q]=', '.join(parts) or 'Без планових відключень'
        totals[q]=total
    return {'date':now.date().isoformat(),'time':now.strftime('%H:%M'),
        'confirmed':True,'rows':rows,'totalMinutes':totals,
        'source':OFFICIAL,'mode':'scheduled' if any(totals.values()) else 'none',
        'postedAt':post.posted.isoformat(),'sourceUrl':post.url,'retrievedAt':now.isoformat()}

class TelegramParser(HTMLParser):
    """Use only actual message timestamps and text in the official public channel."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth=0;self.message=None;self.text_depth=None;self.messages=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=a.get('class','').split()
        if tag=='div':
            self.depth+=1
            m=re.fullmatch(r'SumyEnergo/(\d+)',a.get('data-post',''),re.I)
            if m and 'tgme_widget_message' in classes:
                self.message={'id':int(m[1]),'depth':self.depth,'text':[],'time':None,'photo':False}
            if self.message and 'tgme_widget_message_text' in classes:
                self.text_depth=self.depth
        if self.message:
            if any('tgme_widget_message_photo' in c for c in classes):
                self.message['photo']=True
            if tag=='time' and a.get('datetime'):
                self.message['time']=a['datetime']
            if tag=='br' and self.text_depth is not None:
                self.message['text'].append(' ')
    def handle_endtag(self,tag):
        if tag!='div':
            return
        if self.text_depth==self.depth:
            self.text_depth=None
        if self.message and self.message['depth']==self.depth:
            self.messages.append(self.message);self.message=None;self.text_depth=None
        self.depth-=1
    def handle_data(self,data):
        if self.message and self.text_depth is not None:
            self.message['text'].append(data)

def telegram(now,download=get):
    parser=TelegramParser()
    parser.feed(download(TG_URL).decode('utf-8'))
    result=[]
    for m in parser.messages:
        if not m['time']:
            continue
        try:
            dt=datetime.fromisoformat(m['time'].replace('Z','+00:00'))
            if dt.tzinfo is None:
                continue
            dt=dt.astimezone(KYIV)
        except (TypeError,ValueError):
            continue
        if dt<=now and dt>=now-timedelta(hours=30):
            txt=' '.join(' '.join(m['text']).casefold().split())
            result.append((dt,m['id'],txt,m['photo']))
    if not result:
        raise SourceRejected('Telegram timestamps unavailable')
    return sorted(result)

def signals(messages,now):
    """Recognise explicit dated plan revisions, and conservatively veto emergency notices."""
    target=now.strftime('%d-%m-%Y')
    target_dot=now.strftime('%d.%m.%Y')
    months=('січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня')
    plans=[]; emergency=None; emergency_dt=None; emergency_carry=False; rollover_plans=[]; unknown_photos=[]
    for dt,mid,txt,photo in messages:
        # Explicit date only; month names without year are accepted only on today's/eve's post.
        named=bool(re.search(r'(?<!\d)'+str(now.day)+r'\s+'+months[now.month-1]+r'\b',txt))
        is_today=(target in txt or target_dot in txt or now.date().isoformat() in txt or
                  (named and dt.date() in (now.date(),now.date()-timedelta(days=1))))
        explicit_plan=('графік' in txt and 'погодинн' in txt) or 'гпв' in txt
        is_revision=any(x in txt for x in ('внесено зміни','графіки погодинних відключень','графік погодинних відключень','діятимуть графіки','оновлено графік','застосування гпв','діятимуть гпв'))
        if is_today and explicit_plan and is_revision:
            plans.append(dt)
            # A new day's explicitly announced normal plan is evidence for that day,
            # not an implicit cancellation of emergency notices posted today.
            if dt.date()==now.date()-timedelta(days=1) and 'завтра' in txt and 'діятимуть графіки погодинних відключень' in txt:
                rollover_plans.append(dt)
        # Ignore generic explanatory notices; explicit active emergency is never overridden by a plan alone.
        if 'аварійн' in txt or re.search(r'\b(?:сгав|гав)\b',txt):
            cancel=bool(re.search(r'(?:скасован\w*|припинен\w*|відмінено)\s+(?:дію\s+)?(?:графік\w*\s+)?(?:аварійн\w*|с?гав\b)|(?:с?гав\b|графік\w* аварійн\w* відключен\w*)\s+(?:скасован\w*|припинен\w*|відмінено)',txt))
            active=any(x in txt for x in ('введен','запроваджен','застосован','застосовуються','діють','застосовуватимуть'))
            if active:
                emergency=True
                emergency_dt=dt
                # Cross-midnight applicability or ongoing status remains uncertain; do not expire it.
                emergency_carry=(emergency_carry or is_today or any(x in txt for x in ('завтра','наступн','до скасуван','до відмін','до окрем','до подальш','до наступ','продовж','залишаються','залишатимуть','цілодобов','невизначен','безстроков','на невизначен')) or bool(re.search(r'\bдо\s+\d{1,2}[.:]\d{2}',txt)))
            elif cancel:
                emergency=False
                emergency_dt=None
                emergency_carry=False
        if dt.date() in (now.date(),now.date()-timedelta(days=1)) and photo and not txt:
            unknown_photos.append(dt)
    # The channel is scanned for 30h to find tomorrow's dated plan. A normal
    # next-day notice posted *after* a prior-day, non-continuing emergency
    # announcement scopes that old event to the preceding edition only.
    # Never override today's notice, ongoing/explicit cross-day notices,
    # a later undated/photo revision, or Lapka's independent emergency veto.
    if (emergency is True and emergency_dt is not None and not emergency_carry
            and emergency_dt.date()==now.date()-timedelta(days=1)
            and any(p>emergency_dt for p in rollover_plans)):
        emergency='prior-day'
    return (max(plans) if plans else None),emergency,unknown_photos

def normalize(p):
    # Compare physical intervals, not punctuation or adjacent blocks.
    masks={}
    for q in GROUPS:
        row=p['rows'][q]
        mask=[0]*48
        if row!='Без планових відключень':
            for interval in row.split(', '):
                a,b=interval.split('–')
                def minute(v):
                    h,m=map(int,v.split(':'));return h*60+m
                start,end=minute(a),minute(b)
                if not (0<=start<end<=1440 and start%30==0 and end%30==0) or any(mask[start//30:end//30]):
                    raise SourceRejected('invalid comparison interval')
                mask[start//30:end//30]=[1]*((end-start)//30)
        if sum(mask)*30!=p['totalMinutes'][q]:
            raise SourceRejected('invalid comparison total')
        masks[q]=tuple(mask)
    return masks

def select(now, primary, reserve, telegram_messages, reserve_error=None, widget=None):
    """An explicit emergency/mode error or contradictory confirmed rows always blocks publication."""
    if str(reserve_error)=='emergency or unknown mode':
        raise SourceRejected('emergency or unknown mode')
    plan,emergency,unknown=(signals(telegram_messages,now) if telegram_messages is not None else (None,None,[]))
    if emergency is True:
        raise SourceRejected('official emergency notice')
    if emergency=='prior-day':
        # Require independent confirmation before disregarding a preceding-day
        # emergency: a validated normal Lapka response, or both the dated
        # operator publication and its live online rows (compared below).
        if plan is None or any(x>plan for x in unknown) or (reserve is None and (primary is None or widget is None)):
            raise SourceRejected('prior-day emergency not corroborated by current sources')
    if widget is not None:
        if widget.get('date')!=now.date().isoformat():
            raise SourceRejected('widget date mismatch')
        # A live webpage shows planned rows, not an independently dated release or emergency mode.
        # Compare with every available independently validated table; don't average conflicting plans.
        for other in (primary,reserve):
            if other is not None and (other.get('date')!=widget['date'] or
                    other['mode']!=widget['mode'] or normalize(other)!=normalize(widget)):
                raise SourceRejected('online table and confirmed schedule disagree')
        # Today is independently established by Lapka, a dated official image
        # plus Telegram, or an explicit dated operator Telegram plan. No bare client clock.
        if reserve is not None:
            if plan is not None and primary is not None and plan>datetime.fromisoformat(primary['postedAt'])+timedelta(minutes=3):
                raise SourceRejected('newer official Telegram revision')
            if plan is not None and primary is None:
                h,m=map(int,reserve['time'].split(':'))
                checked=now.replace(hour=h,minute=m,second=59,microsecond=0)
                if plan>checked+timedelta(minutes=3):
                    raise SourceRejected('newer official Telegram revision')
            channels=['operator-widget','lapka']+(['operator-news'] if primary is not None else [])+(['telegram'] if telegram_messages is not None else [])
            return {**widget,'confirmed':True,'source':WIDGET_SOURCE+' + Лапка','channels':channels}
        if plan is not None and telegram_messages is not None and not any(x>plan for x in unknown):
            if primary is not None and plan>datetime.fromisoformat(primary['postedAt'])+timedelta(minutes=3):
                raise SourceRejected('newer official Telegram revision')
            # An all-empty UI alone is ambiguous (loading/error or no plan).
            if widget['mode']=='none' and primary is None:
                raise SourceRejected('empty online schedule not independently verified')
            channels=['operator-widget','telegram']+(['operator-news'] if primary is not None else [])
            return {**widget,'confirmed':True,'source':WIDGET_SOURCE+' + Telegram','channels':channels}
        # No independent date/mode evidence: don't rely on the widget.
        # Existing rules below may still corroborate the dated news/Lapka pair.
    if primary is not None and reserve is not None:
        if primary['mode']!=reserve['mode'] or normalize(primary)!=normalize(reserve):
            raise SourceRejected('official and Lapka schedules disagree')
        posted=datetime.fromisoformat(primary['postedAt'])
        if plan is not None and plan>posted+timedelta(minutes=3):
            raise SourceRejected('newer official Telegram revision')
        return {**primary,'source':BOTH,'channels':['operator-news','lapka']+(['telegram'] if telegram_messages is not None else [])}
    if primary is not None:
        posted=datetime.fromisoformat(primary['postedAt'])
        # Only fall back without Lapka when the official dated publication is corroborated
        # by the matching operator announcement, and there is no later unresolved notice.
        if plan is None or abs(plan-posted)>timedelta(minutes=3) or any(x>plan for x in unknown):
            raise SourceRejected('official mode or revision not corroborated')
        return {**primary,'source':TG_BOTH,'channels':['operator-news','telegram']}
    if reserve is not None:
        if plan is not None:
            h,m=map(int,reserve['time'].split(':'))
            checked=now.replace(hour=h,minute=m,second=59,microsecond=0)
            if plan>checked+timedelta(minutes=3):
                raise SourceRejected('newer official Telegram revision')
        return {**reserve,'channels':['lapka']+(['telegram'] if telegram_messages is not None else [])}
    raise SourceRejected('no validated outage source')

def fetch_multi(lapka_fetch, clock=lambda:datetime.now(KYIV)):
    started=clock()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(official,started),pool.submit(lapka_fetch),pool.submit(telegram,started),pool.submit(widget_fetch,started)]
        values=[];errors=[]
        for name,future in zip(('operator news','Lapka','operator Telegram','operator online table'),futures):
            try:
                values.append(future.result());errors.append(None)
                print(name+': checked')
            except Exception as exc:
                values.append(None); errors.append(exc)
                print(name+': unavailable or rejected ('+type(exc).__name__+')')
    now=clock()
    if now.date()!=started.date():
        raise SourceRejected('schedule date mismatch')
    primary,reserve,messages,widget=values
    if reserve is not None and reserve.get('date')!=now.date().isoformat():
        raise SourceRejected('schedule date mismatch')
    try:
        selected=select(now,primary,reserve,messages,errors[1],widget)
    except SourceRejected as exc:
        # All SourceRejected messages from select/normalize are static diagnostics.
        print('Power withheld:',str(exc))
        raise
    print('Power verified via '+', '.join(selected['channels'])+' (12/12)')
    return {**selected,'time':now.strftime('%H:%M'),'retrievedAt':now.isoformat()}

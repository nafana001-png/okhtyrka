"""Read the public operator web page as rendered, not its private API.

The page's displayed clock is NOT a server-side publication timestamp.
The caller must independently corroborate the date and mode.
"""
from datetime import datetime, timedelta
import re
from zoneinfo import ZoneInfo

URL = 'https://www.soe.com.ua/consumers/shutdowns?tab=hourly-schedules'
KYIV = ZoneInfo('Europe/Kyiv')
GROUPS = tuple(f'{i}.{j}' for i in range(1,7) for j in (1,2))
SOURCE = 'АТ «Сумиобленерго» · онлайн-графік'

# Locate the rendered date line and its twelve sibling row containers; rely
# on their visible structure and labels, not generated CSS class hashes.
EXTRACT = r'''() => {
  const visible = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
  const labels = Array.from(document.querySelectorAll('p')).filter(e =>
    visible(e) && /^Оновлено дані по відключенням на:\s*/.test(e.innerText.trim()));
  if (labels.length !== 1) return null;
  const table = labels[0].parentElement.parentElement;
  const rows = Array.from(table.children).filter(e => e !== labels[0].parentElement && visible(e));
  if (rows.length !== 12) return null;
  return { stamp: labels[0].innerText.trim(), rows: rows.map(e => ({
    parts: Array.from(e.children).map(c=>c.innerText.trim()),
    intervals: e.children.length === 2 ? Array.from(e.children[1].children)
      .filter(visible).map(c => Array.from(c.children).filter(visible).map(z=>z.innerText.trim())) : null
  }))};
}'''

def minute(t):
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d|24:00',t):
        raise ValueError('invalid widget time')
    h,m=map(int,t.split(':'))
    return h*60+m

def fmt(m):
    return f'{m//60:02d}:{m%60:02d}'

def parse(snapshot,now):
    if not isinstance(snapshot,dict):
        raise ValueError('widget not rendered')
    stamp=re.fullmatch(r'Оновлено дані по відключенням на:\s*(\d{2}\.\d{2}\.\d{4}),\s*(\d{2}:\d{2})',snapshot.get('stamp',''))
    if not stamp:
        raise ValueError('widget date label missing')
    shown=datetime.strptime(' '.join(stamp.groups()),'%d.%m.%Y %H:%M').replace(tzinfo=KYIV)
    if shown.date()!=now.date() or shown>now+timedelta(minutes=1) or now-shown>timedelta(minutes=30):
        raise ValueError('widget display day or time mismatch')
    raw=snapshot.get('rows')
    if not isinstance(raw,list) or len(raw)!=12:
        raise ValueError('widget group count mismatch')
    rows={}; totals={}
    for row in raw:
        parts=row.get('parts')
        if not isinstance(parts,list) or len(parts)!=2:
            raise ValueError('widget row malformed')
        label=re.fullmatch(r'Черга\s+([1-6]\.[12])',parts[0])
        if not label or label[1] in rows:
            raise ValueError('widget duplicate or unknown group')
        q=label[1]; intervals=row.get('intervals')
        if not isinstance(intervals,list) or (not intervals and parts[1]):
            raise ValueError('widget interval cell malformed')
        previous=0; result=[]; total=0; expected=[]
        for pair in intervals:
            if not isinstance(pair,list) or len(pair)!=2:
                raise ValueError('widget interval malformed')
            interval=re.fullmatch(r'(\d{2}:\d{2})\s*[–—-]\s*(\d{2}:\d{2})',pair[0])
            duration=re.fullmatch(r'(\d{1,2})\s*год\.\s*(\d{1,2})\s*хв\.',pair[1])
            if not interval or not duration:
                raise ValueError('widget interval or duration missing')
            start,end=map(minute,interval.groups())
            if end==0 and start>0:
                end=1440
            hours,mins=map(int,duration.groups())
            if not(previous<=start<end<=1440 and start%30==end%30==0 and mins<60 and end-start==hours*60+mins):
                raise ValueError('widget interval validation failed')
            expected.extend(pair)
            result.append(fmt(start)+'–'+fmt(end));total+=end-start;previous=end
        # Refuse unexpected visible text, including a warning or changed row layout.
        if ' '.join(parts[1].split())!=' '.join(' '.join(expected).split()):
            raise ValueError('widget unexpected schedule text')
        rows[q]=', '.join(result) or 'Без планових відключень';totals[q]=total
    if set(rows)!=set(GROUPS):
        raise ValueError('widget group set mismatch')
    return {'date':now.date().isoformat(),'time':now.strftime('%H:%M'),'confirmed':False,
            'rows':rows,'totalMinutes':totals,'source':SOURCE,'mode':'scheduled' if any(totals.values()) else 'none',
            'displayedAt':shown.isoformat(),'sourceUrl':URL,'retrievedAt':now.isoformat()}

def fetch(now):
    from playwright.sync_api import sync_playwright
    import os
    from urllib.parse import urlsplit
    with sync_playwright() as p:
        opts={'headless':True}
        # On CI use the normal preinstalled Chrome. No browser spoofing,
        # CAPTCHA solving or direct request to protected endpoints.
        if os.getenv('CHROMIUM_PATH'):
            opts['executable_path']=os.environ['CHROMIUM_PATH']
        else:
            opts['channel']='chrome'
        browser=p.chromium.launch(**opts)
        try:
            page=browser.new_page(locale='uk-UA',timezone_id='Europe/Kyiv')
            response=page.goto(URL,wait_until='domcontentloaded',timeout=20000)
            if response is None or not response.ok or urlsplit(page.url).hostname!='www.soe.com.ua':
                raise ValueError('widget page unavailable')
            page.wait_for_function(EXTRACT,timeout=18000)
            data=page.evaluate(EXTRACT)
            if datetime.now(KYIV).date()!=now.date():
                raise ValueError('widget date rollover')
            return parse(data,datetime.now(KYIV))
        finally:
            browser.close()

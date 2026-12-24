"""Telegram connection, private test and guarded banner validation.
Never prints a token, chat ID, raw Telegram response or private message.
Production sends are intentionally not wired until the private test succeeds.
"""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import hashlib
import json
import os
import re
import urllib.request

KYIV=ZoneInfo('Europe/Kyiv')
VIEWER='https://nafana001-png.github.io/okhtyrka/review.html'
BASE='https://nafana001-png.github.io/okhtyrka/review/'
TARGET='@Ohturka_Portal_Ogoloshena'
MAX_PNG=10*1024*1024
TEST_TEXT='ТЕСТ • Охтирка — Інформація дня. Бот підключено. Це приватне тестове повідомлення, не графік відключень.'

class Rejected(ValueError):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def require(ok,message):
    if not ok: raise Rejected(message)

def read_public(path):
    require(path in ('latest.json','health.json','banner.png'),'invalid public path')
    stamp=str(datetime.now(KYIV).timestamp())
    req=urllib.request.Request(BASE+path+'?check='+stamp,headers={'Cache-Control':'no-cache'})
    limit=MAX_PNG if path=='banner.png' else 128*1024
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as r:
        raw=r.read(limit+1)
    require(len(raw)<=limit,'public file too large')
    return raw

def timestamp(value):
    d=datetime.fromisoformat(str(value).replace('Z','+00:00'))
    require(d.tzinfo is not None,'timestamp missing timezone')
    return d.astimezone(KYIV)

def validate(meta,health,png,now):
    require(meta.get('date')==health.get('date')==now.date().isoformat(),'wrong date')
    require(meta.get('reviewOnly') is False and meta.get('powerVerified') is True
        and health.get('ok') is True and health.get('powerVerified') is True,'not verified')
    created=timestamp(meta.get('generatedAt'));checked=timestamp(health.get('checkedAt'))
    require(created==timestamp(health.get('bannerGeneratedAt')),'health does not match image')
    require(timedelta(0)<=now-created<=timedelta(hours=4),'banner stale or future')
    require(created<=checked<=now and now-checked<=timedelta(minutes=45),'health stale or future')
    require(1000<=len(png)<=MAX_PNG and png.startswith(b'\x89PNG\r\n\x1a\n'),'bad PNG')
    return {'sha256':hashlib.sha256(png).hexdigest(),'date':meta['date'],
            'calendarPartial':meta.get('calendarPartial') is True}

def verify_release(root=Path('review'),download=read_public,clock=lambda:datetime.now(KYIV)):
    local={p:(root/p).read_bytes() for p in ('latest.json','health.json','banner.png')}
    public={p:download(p) for p in local}
    require(all(local[p]==public[p] for p in local),'public and repository edition differ')
    return validate(json.loads(local['latest.json']),json.loads(local['health.json']),local['banner.png'],clock())

def call_api(token,method,data):
    require(re.fullmatch(r'\d+:[A-Za-z0-9_-]{20,}',token or '') is not None,'missing or invalid bot token')
    require(method in ('getMe','getChat','getChatMember','getUpdates','sendMessage'),'unsupported method')
    try:
        req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,
             data=json.dumps(data).encode('utf-8'),headers={'Content-Type':'application/json'})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as response:
            raw=response.read(256*1024+1)
        require(len(raw)<=256*1024,'Telegram response too large')
        result=json.loads(raw)
        require(result.get('ok') is True and 'result' in result,'Telegram refused request')
        return result['result']
    except Rejected:
        raise
    except Exception:
        # HTTP errors may contain the token as part of the URL; never log them.
        raise Rejected('Telegram connection failed') from None

def verify_target(api):
    bot=api('getMe',{})
    require(bot.get('is_bot') is True and type(bot.get('id')) is int,'account is not a bot')
    chat=api('getChat',{'chat_id':TARGET})
    require(chat.get('type')=='supergroup' and str(chat.get('username','')).casefold()==TARGET[1:].casefold()
            and type(chat.get('id')) is int,'wrong group or not a public supergroup')
    member=api('getChatMember',{'chat_id':chat['id'],'user_id':bot['id']})
    allowed=member.get('status') in ('administrator','creator') or (
        member.get('status')=='member' and chat.get('permissions',{}).get('can_send_photos') is True)
    require(allowed,'bot is not permitted to post photos in designated group')
    return True

def private_test(api,code):
    # The owner chooses a unique code and sends /start <code> to this new bot in a private chat.
    # Only exact, recent private matches are eligible; no group or unrelated chat can be selected.
    require(re.fullmatch(r'[A-Za-z0-9_-]{12,64}',code or '') is not None,'missing unique private test code')
    updates=api('getUpdates',{'timeout':0,'limit':100,'allowed_updates':['message']})
    now=datetime.now(KYIV).timestamp()
    chats=set()
    for update in updates:
        m=update.get('message',{}); chat=m.get('chat',{}); sender=m.get('from',{})
        if (chat.get('type')=='private' and type(chat.get('id')) is int and chat['id']==sender.get('id')
            and not sender.get('is_bot') and m.get('text')=='/start '+code
            and type(m.get('date')) in (int,float) and 0<=now-m['date']<=86400):
            chats.add(chat['id'])
    require(len(chats)==1,'private test chat not uniquely verified')
    target=chats.pop()
    result=api('sendMessage',{'chat_id':target,'text':TEST_TEXT})
    require(result.get('chat',{}).get('id')==target and result.get('chat',{}).get('type')=='private'
            and type(result.get('message_id')) is int,'private test not confirmed')
    return True

def main():
    mode=os.environ.get('TELEGRAM_MODE','release_check')
    if mode=='release_check':
        verified=verify_release()
        print('Public banner verified:',verified['date'],'calendar partial:',verified['calendarPartial'])
    elif mode in ('connection_check','private_test'):
        token=os.environ.get('TELEGRAM_BOT_TOKEN','')
        api=lambda method,data:call_api(token,method,data)
        if mode=='connection_check':
            verify_target(api)
            print('Designated Telegram group verified; bot can post photos. Nothing sent.')
        else:
            private_test(api,os.environ.get('TELEGRAM_TEST_CODE',''))
            print('Private test delivered. No group publication.')
    else:
        raise Rejected('unknown mode')

if __name__=='__main__':
    try: main()
    except Rejected as e:
        print('Stopped:',str(e));raise SystemExit(1)
    except Exception:
        print('Stopped: configuration or source error');raise SystemExit(1)

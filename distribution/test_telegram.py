from telegram import *
from tempfile import TemporaryDirectory
from copy import deepcopy
now=datetime(2026,12,24,20,0,tzinfo=KYIV)
when=(now-timedelta(minutes=10)).isoformat()
meta={'date':'2026-12-24','generatedAt':when,'reviewOnly':False,'powerVerified':True,'calendarPartial':True}
health={'date':'2026-12-24','ok':True,'powerVerified':True,'checkedAt':when,'bannerGeneratedAt':when}
png=b'\x89PNG\r\n\x1a\n'+b'0'*1024
def rejects(f):
    try:f()
    except Rejected:return
    raise AssertionError('expected rejection')
assert validate(meta,health,png,now)['date']=='2026-12-24'
for field,value in [('reviewOnly',True),('powerVerified',False),('date','2026-12-23')]:
    rejects(lambda:validate({**meta,field:value},health,png,now))
rejects(lambda:validate(meta,{**health,'bannerGeneratedAt':now.isoformat()},png,now))
rejects(lambda:validate(meta,{**health,'checkedAt':(now-timedelta(hours=1)).isoformat()},png,now))
rejects(lambda:validate(meta,health,png,now+timedelta(hours=1)))
with TemporaryDirectory() as d:
    root=Path(d);files={'latest.json':json.dumps(meta).encode(),'health.json':json.dumps(health).encode(),'banner.png':png}
    for p,data in files.items():(root/p).write_bytes(data)
    assert verify_release(root,files.__getitem__,lambda:now)['calendarPartial']
    rejects(lambda:verify_release(root,lambda p:files[p]+b'X' if p=='banner.png' else files[p],lambda:now))
responses={'getMe':{'id':123,'is_bot':True},'getChat':{'id':-100123,'username':TARGET[1:],'type':'supergroup'},'getChatMember':{'status':'administrator'}}
assert verify_target(lambda m,d:responses[m])
bad=deepcopy(responses);bad['getChat']['username']='wrong_group'
rejects(lambda:verify_target(lambda m,d:bad[m]))
bad=deepcopy(responses);bad['getChatMember']['status']='left'
rejects(lambda:verify_target(lambda m,d:bad[m]))
code='test-code-12345';calls=[]
def mock(method,data):
    calls.append((method,data))
    if method=='getUpdates':
        return [{'message':{'chat':{'type':'private','id':42},'from':{'id':42,'is_bot':False},
                             'text':'/start '+code,'date':int(datetime.now(KYIV).timestamp())}}]
    return {'chat':{'type':'private','id':42},'message_id':1}
assert private_test(mock,code)
assert calls[-1][0]=='sendMessage' and calls[-1][1]['chat_id']==42
rejects(lambda:private_test(lambda m,d:[],code))
rejects(lambda:private_test(lambda m,d:[{'message':{'chat':{'type':'supergroup','id':-5},'from':{'id':42},'text':'/start '+code,'date':int(datetime.now(KYIV).timestamp())}}],code))
print('PASS verified release, stale/mismatched source blocked, designated group, permissions and private-only test')

"""Prepare v8.4 from the pinned v8.3 generator; never modify live files."""
from pathlib import Path
import re, json, zipfile, hashlib
from datetime import date, timedelta

ROOT=Path(__file__).resolve().parents[1]
archive=ROOT/'okhtyrka-v83.zip'
raw_archive=archive.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw_archive)).encode()+b'\x00'+raw_archive).hexdigest()=='3a7d907349839d8adee99419b561b3ef56a6e8f0', 'Unexpected v8.3 archive'
with zipfile.ZipFile(archive) as z:
    for n in z.namelist():
        p=Path(n)
        if p.is_absolute() or '..' in p.parts or p.parts[0]!='preview-v68':
            raise ValueError('Unexpected archive path')
    z.extractall(ROOT)
base=ROOT/'preview-v68'
def replace(s,old,new):
    if s.count(old)!=1: raise ValueError('Patch anchor not unique: '+old[:100])
    return s.replace(old,new,1)
p=base/'index.html'
s=p.read_text(encoding='utf-8')

# Retain the existing embedded panorama as a safe fallback. A supplied approved
# header image, if present, is embedded with its own lettering and no extra logo.
header=ROOT/'v84'/'header.png'
header_extra=-57
if header.exists():
    import base64
    raw=header.read_bytes()
    assert raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16]==b'IHDR'
    width=int.from_bytes(raw[16:20],'big'); height=int.from_bytes(raw[20:24],'big')
    assert width>=900 and 2.5<=width/height<=3.5, 'Expected wide approved header'
    header_extra=-57  # 150 px compact panorama; maintain aspect in separate artwork tiles
    s,n=re.subn(r'photo\.src="data:image/[^"]+";',lambda m:'photo.src="data:image/png;base64,'+base64.b64encode(raw).decode()+'";',s,count=1)
    assert n==1
    header_draw="""c.save();rect(22,18,1556,150,24);c.clip();
if(photo.naturalWidth){
  let w=photo.naturalWidth,h=photo.naturalHeight;
  c.drawImage(photo,0,h*.62,w,h*.32,22,18,1556,150);
  c.fillStyle='#07132755';c.fillRect(22,18,1556,150);
  const tile=(sx,sy,sw,sh,x,width,fl,fr)=>{
    const off=document.createElement('canvas');off.width=width;off.height=150;
    const ctx=off.getContext('2d');ctx.drawImage(photo,sx*w,sy*h,sw*w,sh*h,0,0,width,150);
    ctx.globalCompositeOperation='destination-in';const g=ctx.createLinearGradient(0,0,width,0);
    g.addColorStop(0,fl?'#0000':'#000');if(fl)g.addColorStop(fl/width,'#000');if(fr)g.addColorStop(1-fr/width,'#000');g.addColorStop(1,fr?'#0000':'#000');ctx.fillStyle=g;ctx.fillRect(0,0,width,150);c.drawImage(off,x,18);
  };
  tile(0,0,.225,.87,22,240,0,45);
  tile(.225,0,.60,.57,450,700,60,60);
  tile(.79,.38,.21,.54,1288,290,45,0);
}c.restore();"""
else:
    header_draw="""c.save();rect(22,18,1556,150,24);c.clip();if(photo.naturalWidth){let sw=photo.naturalWidth,sh=photo.naturalHeight;let left=sw*.28,w=sw-left;let crop=Math.min(sh,w*150/1556);c.drawImage(photo,left,(sh-crop)*.18,w,crop,22,18,1556,150)}let shade=c.createLinearGradient(0,18,0,168);shade.addColorStop(0,'#06102770');shade.addColorStop(.64,'#07152c10');shade.addColorStop(1,'#07132c90');c.fillStyle=shade;c.fillRect(22,18,1556,150);c.restore();
brandTitle84('Охтирка',57,79,false);brandTitle84('Інформація дня',123,48,true);"""
start=s.index("c.save();rect(22,18,1556,207,24);")
end=s.index("if(demo||!coreReady())txt(",start)
s=s[:start]+header_draw+s[end:]
if header_extra:
    s=replace(s,'C.height=horY+269;','C.height=horY+269+'+str(header_extra)+';')
    s=replace(s,',800,201,18,',',800,'+str(201+header_extra)+',18,')
    s=replace(s,"let day=val('date')?", "c.save();c.translate(0,"+str(header_extra)+");let day=val('date')?")
    s=replace(s,"1530);\n}\nconst weatherIds=", "1530);c.restore();\n}\nconst weatherIds=")
brand="""function brandTitle84(label,y,size,silver){c.save();c.font='italic 700 '+size+'px Georgia, serif';c.textAlign='center';c.textBaseline='middle';let g=c.createLinearGradient(0,y-size*.55,0,y+size*.55);for(const [pos,col] of (silver?[[0,'#ffffff'],[.38,'#d7deee'],[.5,'#818b9a'],[.68,'#f4f8ff'],[1,'#aeb8c8']]:[[0,'#fff2b0'],[.3,'#ffe09b'],[.47,'#a96b13'],[.63,'#ffdb70'],[1,'#b56b14']]))g.addColorStop(pos,col);c.shadowColor='#000b';c.shadowBlur=12;c.shadowOffsetY=4;c.lineWidth=3;c.strokeStyle=silver?'#566071':'#805000';for(let i=7;i>0;i--){c.fillStyle=silver?'#404957':'#603409';c.fillText(label,800,y+i,1050)}c.strokeText(label,800,y,1050);c.fillStyle=g;c.fillText(label,800,y,1050);c.restore()}
"""
s=replace(s,'function draw(showWatermark=true){',brand+'function draw(showWatermark=true){')
# 365 distinct original, deterministic wishes. No network or prediction claim.
openings=['Нехай сьогодні буде більше','Бажаємо вам','Хай цей день принесе','Нехай у вашому житті додасться','Зичимо вам від щирого серця','Нехай у домі буде більше','Хай у серці знайдеться місце для','Нехай цей ранок стане початком','Бажаємо сьогодні відчути більше','Хай кожен день дарує нагоду для','Нехай цей день буде сповнений','Зичимо вашій родині','Хай навколо стане більше','Бажаємо вам у цей день','Нехай доля подарує більше','Хай сьогодні вистачить сил для','Нехай у кожній миті буде більше','Зичимо всім охтирчанам','Хай день залишить по собі більше','Бажаємо віднайти сьогодні більше']
endings=['спокою й тепла','добрих новин','щирої підтримки','родинної радості','світлих надій','приємних зустрічей','взаємної поваги','душевної рівноваги','добрих справ','впевненості у завтрашньому дні','теплих розмов','порозуміння й довіри','натхнення для нових справ','щасливих митей','дружньої турботи','віри у власні сили','маленьких перемог','щирих усмішок','миру й злагоди']
# Genitive phrasing works after the first set of openings; verb-specific forms
# are avoided. Keep the 365 combinations non-repeating.
openings=['Нехай сьогодні буде більше','Бажаємо вам','Нехай у вашому житті додасться','Зичимо вам від щирого серця','Нехай у домі буде більше','Хай у серці знайдеться місце для','Нехай цей день буде сповнений','Зичимо вашій родині','Хай навколо стане більше','Бажаємо вам у цей день','Нехай доля подарує більше','Нехай у кожній миті буде більше','Зичимо всім охтирчанам','Хай день залишить по собі більше','Бажаємо віднайти сьогодні більше','Нехай цей тиждень принесе більше','Від усього серця зичимо вам','Нехай у кожній родині буде більше','Бажаємо кожному з вас','Хай завжди вистачає']
wishes=[a+' '+b+'.' for a in openings for b in endings][:365]
assert len(wishes)==len(set(wishes))==365
wish_js='const wishes84='+json.dumps(wishes,ensure_ascii=False)+';\nfunction wish84(date){let t=Date.parse(date+"T00:00:00Z"),year=Number(date.slice(0,4));if(!Number.isFinite(t))return wishes84[0];let i=Math.floor((t-Date.UTC(year,0,1))/86400000);return wishes84[(i*137)%365]||wishes84[0]}\n'
s=replace(s,'function entertainment(){',wish_js+'function entertainment(){')
s=replace(s,"$('prediction').value=lines[seed%lines.length];","$('prediction').value=wish84(val('date'));")
s=replace(s,'horY=wishY+131;','horY=wishY+189;')
s=replace(s,"panel(22,wishY,1556,112,purple,'Побажання дня',2);wrap(val('prediction'),800,wishY+82,1490,29,30,1,'center');","panel(22,wishY,1556,170,purple,'Побажання дня',2);wrap(val('prediction'),800,wishY+103,1490,36.25,40,2,'center');")
# USNO 2027 primary phase instants, UTC, verified against USNO year API.
# https://aa.usno.navy.mil/api/moon/phases/year?year=2027
months=[
'07 20:24,15 20:34,22 12:17,29 10:55',
'06 15:56,14 07:58,20 23:23,28 05:16',
'08 09:29,15 16:25,22 10:44,30 00:54',
'06 23:51,13 22:56,20 22:27,28 20:18',
'06 10:58,13 04:44,20 10:59,28 13:58',
'04 19:40,11 10:56,19 00:44,27 04:54',
'04 03:02,10 18:39,18 15:45,26 16:55',
'02 10:05,09 04:54,17 07:29,25 02:27,31 17:41',
'07 18:31,15 23:03,23 10:20,30 02:36',
'07 11:47,15 13:47,22 17:29,29 13:36',
'06 08:00,14 03:26,21 00:48,28 03:24',
'06 05:22,13 16:09,20 09:11,27 20:12']
events=[['2026-12-30T18:59:00Z',3]]
for m,row in enumerate(months,1):
    for part in row.split(','):
        d,t=part.split()
        events.append([f'2027-{m:02}-{d}T{t}:00Z',(len(events)-1)%4])
assert len(events)==50
phase_js='const moon84='+json.dumps(events)+';\n'+"""function moonFor(date){if(!/^2027-/.test(date))return moonFor83(date);let format=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Kyiv',hour:'2-digit',hourCycle:'h23'});let t=Date.parse(date+'T03:00:00Z');if(format.format(new Date(t))!=='06')t+=3600000;let i=0;while(i+1<moon84.length&&Date.parse(moon84[i+1][0])<=t)i++;let e=moon84[i],day=kyivDate(new Date(e[0]));return day===date?['Молодик','Перша чверть','Повня','Остання чверть'][e[1]]:['Зростаючий серп','Зростаючий Місяць','Спадний Місяць','Спадний серп'][e[1]];}
"""
s=replace(s,'function moonFor(', 'function moonFor83(')
s=replace(s,'function loadCalendarAstro(){',phase_js+'function loadCalendarAstro(){')

# Independently checked daily record, not a blanket verification of the year.
# https://orthodox.vinnica.ua/news/19-hrudnya-2026-roku
# https://pravoslaviavolyni.org.ua/kalendar/2026/12/
# https://www.president.gov.ua/documents/11212002-848
# https://kolosviat.com/kalendar/19-hrudnia/
s=replace(s,'function calendarFor(date){',"function calendarFor(date){if(date==='2026-12-19')return {church:'Субота перед Різдвом. Мч. Воніфатія та прп. Іллі Муромця',fast:'Різдвяний піст',holidays:'День адвокатури',names:'Ілля, Воніфатій, Тимофій, Григорій, Пров'};")
s=replace(s,"verifiedDays.has(val('date'))&&calendarAutoDate===val('date')","(verifiedDays.has(val('date'))||val('date')==='2026-12-19')&&calendarAutoDate===val('date')")
s=replace(s,"return [o?(calendar2027[date]?","return [o?(date==='2026-12-19'?'Волинська єпархія ПЦУ · Указ №1121/2002':calendar2027[date]?")

# Enlarge entertainment block without changing practical data or queue cells.
s=replace(s,'C.height=horY+269+-57;','C.height=horY+306-57;')
s=replace(s,"panel(22,horY,1556,201,cyan,","panel(22,horY,1556,238,cyan,")
s=replace(s,'horY+186','horY+223')
s=replace(s,"horY+86,31,white","horY+93,37,white")
s=replace(s,"horY+117,20,white","horY+132,22,white")
s=replace(s,"x,horY+153);","x,horY+175);")
s=replace(s,"horY+176,120,19","horY+204,120,24")
s=replace(s,"horY+185,17,gold","horY+216,20,gold")
s=replace(s,"800,horY+223,21","800,horY+260,21")
s=replace(s,"800,horY+252,19","800,horY+289,19")
# Compact vertical spacing: 8 px between outer panels, 16 px horizontally.
# Preserve all text sizes, queue rows, and panel content.
s=replace(s,'box(22,242,1556,82,purple)','box(22,241,1556,86,purple)')
s=replace(s,'[22,782,765,205,purple]','[22,771,765,208,purple]')
s=replace(s,'panel(22,782,765,205,purple,','panel(22,771,765,208,purple,')
# Move the currency contents together with their frame.
for old,new in [('405,857,20','405,849,20'),('337,883,23','337,875,23'),('609,883,23','609,875,23'),('y=919+i*44','y=911+i*44')]:
    s=replace(s,old,new)
s=replace(s,'let lowY=1006,','let lowY=987,')
s=replace(s,'calY=343+mainH+19,wishY=calY+calH+19,horY=wishY+189;','calY=343+mainH+8,wishY=calY+calH+8,horY=wishY+178;')
s=replace(s,'c.save();c.translate(0,-57);let day=', 'c.save();c.translate(0,-65);let day=')
s=replace(s,'// Main practical panel backgrounds and queue cells first; watermark below all data.','c.translate(0,-8);\n// Main practical panel backgrounds and queue cells first; watermark below all data.')
s=replace(s,'C.height=horY+306-57;','C.height=horY+306-73;')
p.write_text(s,encoding='utf-8')

# Keep all existing source validation; version the candidate only.
for filename in ('viewer.py','check_update.py','test_viewer.py','test_update.py'):
    p=base/filename
    s=p.read_text(encoding='utf-8').replace("'8.3'","'8.4'").replace('"8.3"','"8.4"')
    p.write_text(s,encoding='utf-8')

# Provide a share action without sending anything to groups automatically.
p=base/'site'/'review.html'
s=p.read_text(encoding='utf-8')
s=replace(s,'<button id="save" hidden>Зберегти PNG</button>','<button id="save" hidden>Зберегти PNG</button><button id="share" hidden>Поділитися PNG</button>')
s=replace(s,'let health=null;','let health=null,shareFile=null,shareGeneration=null;')
s=replace(s,"$('save').hidden=bad;","$('save').hidden=bad;$('share').hidden=bad||!shareFile||shareGeneration!==current.generatedAt;")
s=replace(s,"current=d;}const hr=","current=d;shareFile=null;shareGeneration=null;try{const b=await fetch(u,{cache:'no-store',signal:AbortSignal.timeout(15000)}).then(r=>{if(!r.ok)throw Error('PNG');return r.blob()});if(b.type==='image/png'){shareFile=new File([b],'Okhtyrka-'+d.date+'.png',{type:'image/png'});shareGeneration=d.generatedAt}}catch{} }const hr=")
s=replace(s,"$('refresh').onclick=refresh;","""$('share').onclick=async()=>{display();if($('share').hidden||!shareFile)return;try{if(navigator.share&&navigator.canShare?.({files:[shareFile]}))await navigator.share({files:[shareFile],title:'Охтирка • Інформація дня'});else $('save').click()}catch(e){if(e.name!=='AbortError')$('notice').textContent='Не вдалося поділитися. Збережіть PNG.'}};$('refresh').onclick=refresh;""")
p.write_text(s,encoding='utf-8')

# Existing tests must continue to pass. Add year/wish/phase checks.
p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"C.width*343","C.width*(343-73)")
anchor="    for name,expr in tests.items():"
s=replace(s,anchor,"""    tests.update({
      'verified 19 December': "calendarFor('2026-12-19').holidays==='День адвокатури'&&calendarFor('2026-12-19').church.includes('Іллі Муромця')",
      '365 distinct wishes': "new Set(Array.from({length:365},(_,i)=>wish84(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10)))).size===365",
      'moon covers 2027': "Array.from({length:365},(_,i)=>moonFor(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10))).every(Boolean)",
      '49 primary phases': "moon84.length===50&&moon84[1][0]==='2027-01-07T20:24:00Z'&&moon84.at(-1)[0]==='2027-12-27T20:12:00Z'",
      'Kyiv winter phase at 06': "moonFor('2027-01-08')==='Зростаючий серп'",
      'Kyiv summer phase at 06': "moonFor('2027-07-04')==='Спадний серп'",
      'wish font +25 percent': "draw.toString().includes('36.25,40,2')",
      'compact vertical gutters': "draw.toString().includes('calY=343+mainH+8,wishY=calY+calH+8,horY=wishY+178')&&draw.toString().includes('let lowY=987,')&&draw.toString().includes('c.translate(0,-65)')",
      'compact header': "draw.toString().includes('rect(22,18,1556,150,24)')",
      'expanded lower panels': "draw.toString().includes('1556,170,purple')&&draw.toString().includes('1556,238,cyan')"
    })
"""+anchor)
p.write_text(s,encoding='utf-8')
print('Prepared v8.4 candidate; live files unchanged; approved header included:',header.exists())

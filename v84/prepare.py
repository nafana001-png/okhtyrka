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

# Preserve the original v8.3 header, artwork, title typography and geometry.
# No external header file is required or used.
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
s=replace(s,'horY=wishY+131;','horY=wishY+169;')
s=replace(s,"panel(22,wishY,1556,112,purple,'Побажання дня',2);wrap(val('prediction'),800,wishY+82,1490,29,30,1,'center');","panel(22,wishY,1556,150,purple,'Побажання дня',2);wrap(val('prediction'),800,wishY+87,1490,36.25,40,2,'center');")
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

# v8.5 readability: preserve all data and the original header; dynamically expand queue rows.
for old,new in [["Math.max(125,...[rows[i],rows[i+6]].map(r=>r.lines.length*25+(r.total?25:0)+12))","Math.max(142,...[rows[i],rows[i+6]].map(r=>r.lines.length*32+(r.total?30:0)+18))"],["txt(q,x+32,y+18,25,cyan,'center')","txt(q,x+32,y+21,30,'#83def0','center')"],["number(v,x+67,y+15+j*25,24,'left',281)","number(v,x+67,y+18+j*32,30,'left',281)"],["txt(v,x+67,y+15+j*25,24,white,'left',700,281)","txt(v,x+67,y+18+j*32,28,white,'left',700,281)"],["txt('Разом: '+r.total,x+67,y+15+r.lines.length*25,20,'#bdc7d2','left',600,281)","txt('Разом: '+r.total,x+67,y+18+r.lines.length*32,24,'#e4edf9','left',700,281)"],["c.globalAlpha=.05;c.drawImage(seal","c.globalAlpha=.035;c.drawImage(seal"],["number(signed(val('t'+i)),x,570,47)","number(signed(val('t'+i)),x,570,52)"],["number(out(key+'1'),300,y,37);number(out(key+'2'),570,y,37)","number(out(key+'1'),300,y,40);number(out(key+'2'),570,y,40)"]]:
    s=replace(s,old,new)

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
anchor="    for name,expr in tests.items():"
s=replace(s,anchor,"""    tests.update({
      'verified 19 December': "calendarFor('2026-12-19').holidays==='День адвокатури'&&calendarFor('2026-12-19').church.includes('Іллі Муромця')",
      '365 distinct wishes': "new Set(Array.from({length:365},(_,i)=>wish84(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10)))).size===365",
      'moon covers 2027': "Array.from({length:365},(_,i)=>moonFor(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10))).every(Boolean)",
      '49 primary phases': "moon84.length===50&&moon84[1][0]==='2027-01-07T20:24:00Z'&&moon84.at(-1)[0]==='2027-12-27T20:12:00Z'",
      'Kyiv winter phase at 06': "moonFor('2027-01-08')==='Зростаючий серп'",
      'Kyiv summer phase at 06': "moonFor('2027-07-04')==='Спадний серп'",
      'original header preserved': '''draw.toString().includes("brandTitle('Охтирка',22,64,1556,110)")&&draw.toString().includes("brandTitle('Інформація дня',22,149,1556,68)")''',
      'readable queue times': "draw.toString().includes('y+18+j*32,30')&&draw.toString().includes('r.lines.length*32')",
      'subtle watermark': "draw.toString().includes('c.globalAlpha=.035')",
      'wish font +25 percent': "draw.toString().includes('36.25,40,2')"
    })
"""+anchor)
p.write_text(s,encoding='utf-8')
print('Prepared v8.4 with original v8.3 header; live files unchanged')

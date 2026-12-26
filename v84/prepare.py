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
header_extra=0
if header.exists():
    import base64
    raw=header.read_bytes()
    assert raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16]==b'IHDR'
    width=int.from_bytes(raw[16:20],'big'); height=int.from_bytes(raw[20:24],'big')
    assert width>=900 and 2.5<=width/height<=3.5, 'Expected wide approved header'
    # Full-width 1556 x 250 header; retain the lettering area of the previous 330px crop.
    # Compress that crop vertically rather than removing the subtitle.
    header_width=1556
    header_x=22
    header_extra=250-207
    s,n=re.subn(r'photo\.src="data:image/[^"]+";',lambda m:'photo.src="data:image/png;base64,'+base64.b64encode(raw).decode()+'";',s,count=1)
    assert n==1
    header_draw=f"c.save();rect({header_x},18,{header_width},{207+header_extra},24);c.clip();if(photo.naturalWidth)c.drawImage(photo,0,0,photo.naturalWidth,Math.min(photo.naturalHeight,photo.naturalWidth*330/{header_width}),{header_x},18,{header_width},{207+header_extra});c.restore();"
else:
    header_draw="""c.save();rect(22,18,1556,207,24);c.clip();if(photo.naturalWidth){let sw=photo.naturalWidth,sh=photo.naturalHeight;let left=sw*.28,w=sw-left;let crop=Math.min(sh,w*207/1556);c.drawImage(photo,left,(sh-crop)*.18,w,crop,22,18,1556,207)}let shade=c.createLinearGradient(0,18,0,225);shade.addColorStop(0,'#06102770');shade.addColorStop(.64,'#07152c10');shade.addColorStop(1,'#07132c90');c.fillStyle=shade;c.fillRect(22,18,1556,207);c.restore();
brandTitle84('Охтирка',64,103,false);brandTitle84('Інформація дня',153,63,true);"""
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

# Readability: expand rows and calendar to retain all content.
for old,new in [
  [
    "Math.max(125,...[rows[i],rows[i+6]].map(r=>r.lines.length*25+(r.total?25:0)+12))",
    "Math.max(150,...[rows[i],rows[i+6]].map(r=>r.lines.length*40+(r.total?32:0)+20))"
  ],
  [
    "txt(q,x+32,y+18,25,cyan,'center')",
    "txt(q,x+32,y+24,32,'#83def0','center')"
  ],
  [
    "number(v,x+67,y+15+j*25,24,'left',281)",
    "outage84(v,x+67,y+24+j*40)"
  ],
  [
    "txt(v,x+67,y+15+j*25,24,white,'left',700,281)",
    "txt(v,x+67,y+24+j*40,29,white,'left',800,281)"
  ],
  [
    "txt('Разом: '+r.total,x+67,y+15+r.lines.length*25,20,'#bdc7d2','left',600,281)",
    "txt('Разом: '+r.total,x+67,y+24+r.lines.length*40,26,'#e4edf9','left',700,281)"
  ],
  [
    "c.globalAlpha=.05;c.drawImage(seal",
    "c.globalAlpha=.035;c.drawImage(seal"
  ],
  [
    "number(signed(val('t'+i)),x,570,47)",
    "number(signed(val('t'+i)),x,570,56)"
  ],
  [
    "txt(['08:00','14:00','20:00','23:00'][i],x,463,21,",
    "txt(['08:00','14:00','20:00','23:00'][i],x,463,25,"
  ],
  [
    "txt('Відч. '+signed(val('feel'+i)),x,615,26,",
    "txt('Відч. '+signed(val('feel'+i)),x,615,30,"
  ],
  [
    "+'%':'—'),x,647,24,cyan",
    "+'%':'—'),x,647,27,cyan"
  ],
  [
    "number(out(key+'1'),300,y,37);number(out(key+'2'),570,y,37)",
    "number(out(key+'1'),300,y,43);number(out(key+'2'),570,y,43)"
  ],
  [
    "txt('Купівля',337,883,23,",
    "txt('Купівля',337,883,26,"
  ],
  [
    "txt('Продаж',609,883,23,",
    "txt('Продаж',609,883,26,"
  ],
  [
    ",474,27),fast=fullLines",
    ",474,32),fast=fullLines"
  ],
  [
    "474,22),holiday=fullLines",
    "474,26),holiday=fullLines"
  ],
  [
    "466,27),namesL=fullLines",
    "466,32),namesL=fullLines"
  ],
  [
    "450,28);let calH",
    "450,33);let calH"
  ],
  [
    "135+church.length*30+fast.length*26,104+holiday.length*31,104+namesL.length*32",
    "145+church.length*37+fast.length*31,114+holiday.length*37,114+namesL.length*38"
  ],
  [
    "calY+116+i*30,27,white",
    "calY+116+i*37,32,white"
  ],
  [
    "calY+122+church.length*30+i*26,22,white",
    "calY+122+church.length*37+i*31,26,white"
  ],
  [
    "calY+105+i*31,27,white",
    "calY+110+i*37,32,white"
  ],
  [
    "calY+105+i*32,28,white",
    "calY+110+i*38,33,white"
  ]
]:
    s=replace(s,old,new)
s=replace(s,'function draw(showWatermark=true){',"function outage84(v,x,y){c.save();c.font='800 44px JetBrainsMono, monospace';c.textAlign='left';c.textBaseline='middle';c.fillStyle='#ffac3b';let w=c.measureText(v).width; c.translate(x,y);c.scale(Math.min(1.14,395/Math.max(w,1)),1);c.fillText(v,0,0);c.restore()}\n"+'function draw(showWatermark=true){')

# Information-first: full-width electricity section, all 12 queues, no name-day panel.
for old,new in [
  [
    "heights=Array.from({length:6},(_,i)=>Math.max(150,...[rows[i],rows[i+6]].map(r=>r.lines.length*40+(r.total?32:0)+20)))",
    "heights=Array.from({length:4},(_,i)=>Math.max(140,...[rows[i],rows[i+4],rows[i+8]].map(r=>r.lines.length*48+(r.total?36:0)+24)))"
  ],
  [
    "let mainH=Math.max(925,150+heights.reduce((a,b)=>a+b,0));",
    "let mainH=150+heights.reduce((a,b)=>a+b,0),infoY=343+mainH+19,infoH=489;"
  ],
  [
    ",474,32),fast=fullLines",
    ",720,32),fast=fullLines"
  ],
  [
    "474,26),holiday=fullLines",
    "720,26),holiday=fullLines"
  ],
  [
    "466,32),namesL=fullLines(ok&&val('names')?out('names'):'Іменини не підтверджено',450,33);let calH=Math.max(225,145+church.length*37+fast.length*31,114+holiday.length*37,114+namesL.length*38);let calY=343+mainH+19",
    "720,32);let calH=Math.max(190,145+church.length*37+fast.length*31,114+holiday.length*37);let calY=infoY+infoH+19"
  ],
  [
    "let lowY=1006,lowH=343+mainH-lowY,extra=Math.max(0,lowH-265);",
    "let lowY=1006,lowH=265,extra=0;"
  ],
  [
    "const mainPanels=[[22,343,765,420,cyan],[803,343,775,mainH,purple],[22,782,765,205,purple],[22,lowY,342,lowH,cyan],[380,lowY,407,lowH,purple]];",
    "const mainPanels=[[22,343,1556,mainH,purple],[22,infoY,765,420,cyan],[803,infoY,765,205,purple],[803,infoY+224,342,265,cyan],[1161,infoY+224,407,265,purple]];"
  ],
  [
    "let col=i>=6?1:0,row=i%6,y=441+heights.slice(0,row).reduce((a,b)=>a+b,0),x=823+col*378,h=heights[row]-5;rect(x,y,357,h,9)",
    "let col=Math.floor(i/4),row=i%4,y=441+heights.slice(0,row).reduce((a,b)=>a+b,0),x=42+col*512,h=heights[row]-5;rect(x,y,492,h,9)"
  ],
  [
    "panel(22,343,765,420,cyan,'Прогноз погоди в Охтирці',1,true);panel(803,343,775,mainH,purple,'Відключення світла',8,true);",
    "panel(22,343,1556,mainH,purple,'Відключення світла',8,true);c.save();c.translate(0,infoY-343);panel(22,343,765,420,cyan,'Прогноз погоди в Охтирці',1,true);"
  ],
  [
    "txt(demo?'ДЕМОНСТРАЦІЙНИЙ ГРАФІК':powerValid()?'Планові години без світла':'Графік не підтверджено',1190,424,25",
    "c.restore();txt(demo?'ДЕМОНСТРАЦІЙНИЙ ГРАФІК':powerValid()?'Планові години без світла':'Графік не підтверджено',800,424,29"
  ],
  [
    "let col=i>=6?1:0,row=i%6,y=441+heights.slice(0,row).reduce((a,b)=>a+b,0),x=823+col*378,h=heights[row]-5,r=rows[i];txt(q,x+32,y+24,32,'#83def0','center');",
    "let col=Math.floor(i/4),row=i%4,y=441+heights.slice(0,row).reduce((a,b)=>a+b,0),x=42+col*512,h=heights[row]-5,r=rows[i];txt(q,x+42,y+28,38,'#83def0','center');"
  ],
  [
    "outage84(v,x+67,y+24+j*40)",
    "outage84(v,x+85,y+28+j*48)"
  ],
  [
    "txt(v,x+67,y+24+j*40,29,white,'left',800,281)",
    "txt(v,x+85,y+28+j*48,34,white,'left',800,395)"
  ],
  [
    "txt('Разом: '+r.total,x+67,y+24+r.lines.length*40,26,'#e4edf9','left',700,281)",
    "txt('Разом: '+r.total,x+85,y+28+r.lines.length*48,30,'#e4edf9','left',700,395)"
  ],
  [
    "1190,343+mainH-30,21,'#e1ca89','center',700,735",
    "800,343+mainH-30,25,'#e1ca89','center',700,1480"
  ],
  [
    "panel(22,782,765,205,purple,'Курс валют',0,true);",
    "c.save();c.translate(781,infoY-782);panel(22,782,765,205,purple,'Курс валют',0,true);"
  ],
  [
    "panel(22,lowY,342,lowH,cyan,'Магнітні бурі',3,true);",
    "c.restore();c.save();c.translate(781,infoY+224-lowY);panel(22,lowY,342,lowH,cyan,'Магнітні бурі',3,true);"
  ],
  [
    "panel(22,calY,515,calH,cyan,'Церковний календар',4);panel(553,calY,513,calH,purple,'Свята та пам’ятні дати',9);panel(1082,calY,496,calH,cyan,'Іменини (добірка)',5);",
    "c.restore();panel(22,calY,765,calH,cyan,'Церковний календар',4);panel(803,calY,775,calH,purple,'Свята та пам’ятні дати',9);"
  ],
  [
    "280,calY+82,20",
    "405,calY+82,22"
  ],
  [
    "280,calY+116+i*37,32,white,'center',700,474",
    "405,calY+116+i*37,32,white,'center',700,720"
  ],
  [
    "280,calY+122+church.length*37+i*31,26,white,'center',700,474",
    "405,calY+122+church.length*37+i*31,26,white,'center',700,720"
  ],
  [
    "809,calY+110+i*37,32,white,'center',700,466",
    "1190,calY+110+i*37,32,white,'center',700,720"
  ],
  [
    "namesL.forEach((l,i)=>txt(l,1330,calY+110+i*38,33,white,'center',700,450));",
    ""
  ],
  [
    "Графік світла може змінюватися · Іменини — добірка",
    "Графік світла може змінюватися"
  ]
]:
    s=replace(s,old,new)


# 8.5 compact layout: remove dead vertical space without reducing type sizes.
# All 12 queues, variable text lengths, and source checks are retained.
for old,new in [
    ('Math.max(140,...[rows[i],rows[i+4],rows[i+8]]','Math.max(112,...[rows[i],rows[i+4],rows[i+8]]'),
    ('infoY=343+mainH+19,infoH=489','infoY=343+mainH+8,infoH=420'),
    ('calY=infoY+infoH+19,wishY=calY+calH+19,horY=wishY+169','calY=infoY+infoH+8,wishY=calY+calH+8,wishLines=fullLines(val("prediction"),1490,36.25),wishH=112+40*(wishLines.length-1),horY=wishY+wishH+8'),
    ('Math.max(190,145+church.length*37+fast.length*31,114+holiday.length*37)','Math.max(165,120+church.length*37+fast.length*31,104+holiday.length*37)'),
    ('let lowY=1006,lowH=265,extra=0;','let lowY=1006,lowH=207,extra=0;'),
    ('[803,infoY+224,342,265,cyan],[1161,infoY+224,407,265,purple]','[803,infoY+213,342,207,cyan],[1161,infoY+213,407,207,purple]'),
    ('infoY+224-lowY','infoY+213-lowY'),
    ('lowY+110+extra*.18','lowY+88'),
    ('lowY+164+extra*.31','lowY+130'),
    ('lowY+203+extra*.41','lowY+163'),
    ('lowY+229+extra*.41','lowY+188'),
    ('lowY+91+extra*.12','lowY+82'),
    ('lowY+136+extra*.24','lowY+114'),
    ('lowY+181+extra*.36','lowY+147'),
    ('lowY+218+extra*.47','lowY+178'),
    ("panel(22,wishY,1556,150,purple,'Побажання дня',2);wrap(val('prediction'),800,wishY+87,1490,36.25,40,2,'center');","panel(22,wishY,1556,wishH,purple,'Побажання дня',2);wishLines.forEach((l,i)=>txt(l,800,wishY+85+i*40,36.25,white,'center',700,1490));")
]:
    if old in ('lowY+91+extra*.12','lowY+136+extra*.24'):
        assert s.count(old)==2, 'Expected label and number coordinates'
        s=s.replace(old,new)
    else:
        s=replace(s,old,new)

# Replace the flat gold pictograms with the matching pearl-blue icon family.
import base64
# Approved icon pair cropped from the chosen original concept sheet: church 1, holidays 2.
calendar_icons={4:"UklGRpAGAABXRUJQVlA4WAoAAAAQAAAAPwAAPwAAQUxQSJwAAAABcFtbe9N8oFqDOG7HYQbtBAs4baHKuf0VPqeKz8elT0Socds28jVmrvoEAA6YdcONlZO58jZ0s497H/UhUuAYPNxHFxsylalVErlZwKHFOtKqYqoxrtE2/sBEkRMPvkGgUWZjwOxYik6lHGc9M4XO7MdalCp1vFNsecmq7983//53611ePTfouUXPTXpu03Ojnlvl3PwF3C7/NwBWUDggzgUAABAZAJ0BKkAAQAA+dSyPRqSioSE5921QkA6JbACsOUFS3gHmZ35FqncA0+3C8yfm69Ez1N+8/z6zjR9Ke0vqsPgXaP+M4hfhjk+38Tmn9O/2vhBar96Vxc3gvsAfkr0Es/n0z7BP6z/9HsVMnRMMJN7CtClmEX+UyRega+h/S9XGKxRDmJ99PhK9kQm4PLmwQuV34AK88uDyNpButChlOt3rt5IoNz/Psjgqk64dZqYr4JFVO0cpFgXQT3YHhGYj5aVS6KeGoNVV63B5JX9/2F6gAP7/SJrC0f8aZVtmeRU0TDDw3LvjyG9u20m8/zLDIlMzBQzxNn8WDWoEr9/paCogd46/ohNsEzfRNEQaGPzmFfJSUSwiaD7sxWRuKVmHQ01smUSgKvgMzx483WGqWaO42g3/eN+i3O/+rS9OEKLLqAtBB6vyaDOCJhlAmtIsQICdKlmDRQgPIXjlAGijAW8QMJp+DMLlss91zvC3w7y8xVzr+iPFVB/KzQbmkH+Cdu4SFl+0y0xUlPZVLn4Ntbzcwxp15W59dth2Ac88ZaenCnePjlZURTHyEN+db053Qb+l7I/nc5p/N4fpufw+PyOrsmfp5ab3Ch2x+wQkCX5dmEnIZidaJGeGdzb/nOf+P38M0T2OTTT6TaHVf9a9mnM3UIK/kGm64dV+5SrW3BQpBoWc1l3EYrVlV3vwwjZxsB6UVUXT9SJ3yP7eDbb3ltqA0BvEIbVHA9sz/sTcFmRTPLbvo8rvPJliJhfj2DFc5kkNSLxEgEoZPDNwP9s6hbQECVh4x61BBziUU/m7HiMo1msm6C7L+mVuAoaeBNYYGWK8AamJqD1ZXCRcjZLcR+orl6T8zqqO6YFiDmimLXEqsZYsDda2nl10Ru/PijexDR7S8mRYINmWgJyHOeckf2O67B65zSoj5vBI0z1rwoh6s405tp/FgzHKyMl2N1MIs74dslLlrgZr/jGvi3IAoaE19/uaXUDCAP95k5Ai8j0Ac9xl/wlJmD8Agw7c+MInQ65jcBbgQFiuJP3zQjSF3NaZajVg4SVxav2yGbWMWPCC0se3yNmArt7ctuPoqgpBTPzNxTqtJ1S3nOzeOa4d4fBRXRgQFiJDuZpJ/tXqeDvEUQ/Kgbi6isfujhuIAk6NtDdUy31XAiqVzqepH4QM7H9/ftu6XYHp6yqDYFVmgL8w8q1b41WvF3LD3FL2MHAbPl8wttkprs9I4QjhzipUwkBF1Z1EbuU3NO4ytPhCjSw75KVle+NkNU6Ofz15hiBEXUC/RYs2FGdZDTAUMExXiCpWPGbPQt4YggDHA+OqNR+IaNkuk2HOGh/aqK8GVaPNT4Dfds+p/GIyNn8+CcbxWTA5sqoUOt7EKe/142RnjblQ+eoOgHhkllJN7XMra36tQkjPpI/xKC0EWGmHpYO2WLig6+5HfGuiINRE+U/DIvTf/d3Z5CwahpcdOleN2aghA3uVYv0f6z4orPY9dGaX6TDFnrVCbo83WrIut8w2pnmBsz3qMYeyu4afXJRBTuKRLtDqOskBEqw2kyg6doZ1GE/lHcLhmbA6nyI7RCuVpXtN6aoloe1U/DfsOvASs1jAylRI9sjGwHRBnhIx24XehWPMLF1515OwXHjF8ZUtJnYkq4tT7UsyZ8jH/yYeCeSykt8nL9lhJQFTodxNOeqylMmiNPuBjGvm2P0NAqNuDWQrDs073nj1qo6pkZbcUvDBsRxuWUft0jo4AFErGuGCUB5RfOmP/7IlSW4kOyxEtDoWg7b86z4cKo1oQaxXbxlfCY5553g/1xlbd12T5syEXCoBJIk+5NQg5XopQV8X5I07NO1thX3pvn0zYbX6WmqMbaXBCOyplvUxL18j+6SgSNciyuwgdN/jP/bIuUIQUQxmXU74I50pE6dSpO1t2lwjZMvU1UONPdzMQ4eyvLw6xD0qRFsznSFkIevzv+1x5kacUT/uaePar/45yL1gAAA=",9:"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"}
for icon in calendar_icons.values():
    raw_icon=base64.b64decode(icon, validate=True)
    assert raw_icon[:4]==b'RIFF' and raw_icon[8:12]==b'WEBP'
    assert int.from_bytes(raw_icon[4:8],'little')+8==len(raw_icon)
icons_js=''.join('art['+str(i)+'].src="data:image/webp;base64,'+encoded+'";' for i,encoded in calendar_icons.items())
art_anchor='].map(s=>{let i=new Image();i.src=s;return i});'
s=replace(s,art_anchor,art_anchor+icons_js)
flat_start=s.index('if(i===4||i===9){',s.index('function panel('))
flat_end=s.index('else if(hasIcon&&art[i]?.naturalWidth)',flat_start)
s=s[:flat_start]+s[flat_end+5:]

# Approved Business Contrast palette: electricity panel only.
# Keep all coordinates, fonts, source checks and warning colors unchanged.
s=replace(s,"c.fillStyle='#ffac3b';let w=c.measureText(v).width","c.fillStyle='#FFB347';let w=c.measureText(v).width")
s=replace(s,"txt(q,x+42,y+28,38,'#83def0','center')","txt(q,x+42,y+28,38,'#6FE3EE','center')")
s=replace(s,"txt('Разом: '+r.total,x+85,y+28+r.lines.length*48,30,'#e4edf9'","txt('Разом: '+r.total,x+85,y+28+r.lines.length*48,30,'#FFFFFF'")
s=replace(s,"rect(x,y,492,h,9);c.fillStyle='#213244';c.fill()","rect(x,y,492,h,9);c.fillStyle='#223345';c.fill()")
s=replace(s,"800,424,29,demo||!powerValid()?gold:cyan","800,424,29,demo||!powerValid()?gold:'#C8D5E2'")
s=replace(s,"800,343+mainH-30,25,'#e1ca89'","800,343+mainH-30,25,demo||!powerValid()?'#e1ca89':'#C8D5E2'")
s=replace(s,"function title(s,x,y,w,size=36)","function title(s,x,y,w,size=36,color='#f6f0e3')")
s=replace(s,"c.fillStyle='#f6f0e3';c.fillText(s,x+w/2,y,w-10)","c.fillStyle=color;c.fillText(s,x+w/2,y,w-10)")
s=replace(s,"title(label,px+(hasIcon?65:9),py+ph/2,pw-(hasIcon?77:18),fs)","title(label,px+(hasIcon?65:9),py+ph/2,pw-(hasIcon?77:18),fs,t==='Відключення світла'?'#FFD27A':'#f6f0e3')")
s=replace(s,"c.strokeStyle='#c8ae83';c.lineWidth=2;c.stroke();if(hasIcon","c.strokeStyle=t==='Відключення світла'?'#6C86A3':'#c8ae83';c.lineWidth=2;c.stroke();if(hasIcon")
s=replace(s,"c.strokeStyle='#9f8967';c.lineWidth=1.8","c.strokeStyle=(x===22&&y===343&&w===1556)?'#6C86A3':'#9f8967';c.lineWidth=1.8")

# Fixed electricity block height with shared adaptive typography for all queues.
# Keep 720px normally (5% below 758px); exceptionally dense schedules expand rather than lose data.
power_layout="function powerLayout85(rows){const min=23,max=50,fixedRow=142.5;const sizes=f=>({font:f,step:Math.ceil(f*1.07),total:Math.max(18,Math.floor(f*.68)),queue:Math.round(f*.86)});const need=(r,m)=>21+Math.max(1,r.lines.length)*m.step+(r.total?m.total:0);let m=sizes(max);while(m.font>min&&rows.some(r=>need(r,m)>fixedRow))m=sizes(m.font-1);const rowHeight=Math.max(fixedRow,...rows.map(r=>need(r,m)));return {...m,rowHeight,blockHeight:150+4*rowHeight}}"
s=replace(s,'function draw(showWatermark=true){',power_layout+'\n'+'function draw(showWatermark=true){')
s=replace(s,"heights=Array.from({length:4},(_,i)=>Math.max(112,...[rows[i],rows[i+4],rows[i+8]].map(r=>r.lines.length*48+(r.total?36:0)+24)))","powerMetrics=powerLayout85(rows),heights=Array(4).fill(powerMetrics.rowHeight)")
s=replace(s,"let mainH=150+heights.reduce((a,b)=>a+b,0),infoY=343+mainH+8","let mainH=powerMetrics.blockHeight,infoY=343+mainH+8")
s=replace(s,"function outage84(v,x,y){c.save();c.font='800 44px JetBrainsMono, monospace'","function outage84(v,x,y,size){c.save();c.font='800 '+size+'px JetBrainsMono, monospace'")
s=replace(s,"txt(q,x+42,y+28,38,'#6FE3EE','center')","txt(q,x+42,y+8+powerMetrics.font/2,powerMetrics.queue,'#6FE3EE','center')")
s=replace(s,"outage84(v,x+85,y+28+j*48)","outage84(v,x+85,y+8+powerMetrics.font/2+j*powerMetrics.step,powerMetrics.font)")
s=replace(s,"txt(v,x+85,y+28+j*48,34,white,'left',800,395)","txt(v,x+85,y+8+powerMetrics.font/2+j*powerMetrics.step,Math.round(powerMetrics.font*.77),white,'left',800,395)")
s=replace(s,"txt('Разом: '+r.total,x+85,y+28+r.lines.length*48,30,'#FFFFFF'","txt('Разом: '+r.total,x+85,y+8+Math.max(1,r.lines.length)*powerMetrics.step+powerMetrics.total/2,powerMetrics.total,'#FFFFFF'")

# Approved currency design: glass flag pair from option 1 and buy/sell colors.
currency_flags={ 'USD':"UklGRkQEAABXRUJQVlA4IDgEAACQEwCdASpAACUAPqlImUmmJKIhMrSZmMAVCWwAnTKEen+5eYJUn8Bt9xQa93rH5aD1h+MR60vol3l3ea/25/YCypMSnJX7fkVnB9Mvfz8E4tncH1k0nOAz8ReOD0S9CH1OScD6lw3OsUjfDhD/dbqaXVpd9+pgzbgQuGCM7BpgTNjb+EO31qMjC2U+h1jlWTfu/82/w41nENww4BLgO9QtQ3bco+QA/vtli0lpmyo2peIiYaReZTCYhVCqiKdYa1rTCevuYReHD4/yz3x+heZR0+mlxaJtXZioPVLlMWb8a3Hx2dME9FWhraQ8CNy6mXtap1C2hgJ0k2lxV0p24QoXXtBO9YvHmYKDz4p9u84s+/wjBLvjfcarPCJJ5VYsirtyRLMH4MthRHRv4pEUyEMa8X24Ysb3L+ue2/RkNIqFQfIDVsPdKnBxcwVSs6IJJP8opROcswgQP3pi7wtf4gpzfbAe7zeBWHSMWonBjD8G/bHkBH4WKASsaxnvVxLw2Ra9dNew9ny6kkRTx1wZFv4WcEiWwAhok7sN7dUQbnQVX0v+czD+1qzDzdulWs0M9ollmWrWv0nhFr9Tm95xmbLl8JO7qj86nUQpna9we+ESZp+UtXXmTGNKonb8lmhQD8ygNXjsPm9maE6Awzozbv1xy/WaOc/HoHGl2nz2F6TlGziJMOdm24OiamJPayaw8f+on0As3v7PCoi5X/Xzna34aCB/nptsV0UsJipe5d0YvF1YgTEwJ10i2FbtkufAzP7geaFsuUKgX2zUV6BQP5XzzFQTzxgSzzXh/JH+lgNQTkYK48MNjbh6o5JsPVU5XeyfkMUuavj+IREFMWZdqFlxuD5OkUtQsPTp1XDd5m/BodTK+rObIK6QqRIeJRO8wzms127YzZYKy2+faJuDaZ0HJEe4+T15FjElJLrcr+/SkZfi4Rs0RBhnKMC9uQ3MphS8YfoPLx54f/P/NvE2FPFv24ic1BaReOtfT54vTl0AS71q08Th8pv6IUvwqpaQ6CT7DItiiSexa5F677BIsl/4ZF1m5tNcJCPkBFYmEHg89Vx/9SuPgHWVnfIkZSW6Cf7ZStbv6cs+mf8ZnDH25imhx8eFOUk5s9iywpXcl0t12oLjcYLJdOmNuKe8aOASMZDnXPcYXNHr77+6i7zXT7cGTmmNoIEo+qCTjhOZ9pgQZZ70wpdjckHxtr2DnYLlcXtYjd0x7ai/F/Ys3Q/p+LF5fBZ2xr/tDwRax4IXaWmpYPJDDjgMRI1wMxfqeZpUKdvn3Dfrg4JzZiDF3/x+L7AH8nhzJAhW3Jb+CJ0K6UzeF/Qx25iXLLeA3yTXlAxynWNUlpJRTplpfbE72M54nncXy/PFxSIYMlsVXc40ZwRPsveUVOYXCJ+hr7TXP/6z7rfVRL/oz08yz0INQmqlMwJld90jeDewAAA=", 'EUR':"UklGRlwDAABXRUJQVlA4IFADAABwDwCdASpAACIAPqlInkomJCKhrVZraMAVCWwAnTLs+1/K8h/0E9ic+DkbcjzH/rX1Gv855s3Wbbyb+3v7OwPgxw6VddhFoBVXDGLOd4LsKPFzkvDYm6pDhwZpGFEJy6c6o1JFqwObgWl8cPQiS9GQCWj85gKuMm8i0Mxoq+4G9ae+3AAA/vnvfkOo4I2fR73X4BiYzZEXEePkrMP71oO7D09fR8+PHdoei4jEkS9UrFR8+8qkS1NTZg6tviRHJ1D5+7K1EEHRvLn9kud/E4uf5Le7nJN/KbYyhXbFb+3sYR05Ecz+ONKgU944slzpAo5wE1LjJvWgoK9R3WpvMfvEN0HQ2HZihuPLDkxlo/53jbi3k8O4pTA3PynDgsfzHcKxP4vq1+9zV7KW3lHwC2oPWPrOSXjwA29EJZLLiO4urfsZAWFG/m9YlFXQnrTyc9DbomBCRYcpVNPqi90yKDfDQR3igH0RDzTiboj/qu/O8ZZzcMbJS7CUybSwTXZBG/E+BvMghxY/2FnZODQRa2p67zxnuPSx4gbfH/OqLgKgW2FdbuBek+sAzolu3zzLcz0bH24jBqKnMvzVhPEWEzeafXW9lGdrMj1y2sH0IyuE6BfLHlFuT7nOCqRJ2GQD6Y8/sjBYJwWU7ZaCAoi7G3XkuwWX6oxFauACoV6uBGPjBrTvnjKiVyLd8/rrkrH0/lVfpy9Jx+une8k0+dLAGDphCe/3WkFn4treSVpp1ghlNp0eGP49ruXYvQ3kwL7jPmgcNbg25nkByikMSxYWEw2f3EYTkRleSvXVdUhUVH2fuYPfyMzW3q+fUiC8ZCcG0vOafSVE3/36NuUH6Kae1xlkTnEkbuIIGr4902zv1beeXoAmKvFo3/zTiwz0ZMVQWXvTvw0B3o+prjGxR+oAHSw8pdfs3+Jr+Eer83JVcPzhjCUggsJdBCLcpI5xe0WiQ72WKwKTIWUEXKp/BnYvBp6kZtqmg08vhZlPQw8a4GWcb2LKKCjPl7j+0u94lDAuE/AIomiwVujoY/cOU8cOWLFkqMRotZyuZ8DICjW7FgeZ8a9s8soznuZN9LxfIGaNxHmfIfho1oIPhWBdC2ZHutwNy+xIRG9kCdLhN5EYhQAAAA==" }
for encoded in currency_flags.values():
    raw_flag=base64.b64decode(encoded, validate=True)
    assert raw_flag[:4]==b'RIFF' and raw_flag[8:12]==b'WEBP'
    assert int.from_bytes(raw_flag[4:8],'little')+8==len(raw_flag)
flag_js="const currencyFlags85=Object.fromEntries(Object.entries("+json.dumps(currency_flags)+").map(([k,v])=>{let img=new Image();img.src='data:image/webp;base64,'+v;return [k,img]}));"
s=replace(s,art_anchor,art_anchor+flag_js)
s=replace(s,"function flag(x,y,which){","function flag(x,y,which){let img=currencyFlags85[which];if(img&&img.naturalWidth){let w=56,h=w*img.naturalHeight/img.naturalWidth;c.drawImage(img,x-w/2,y-h/2,w,h);return;}")
s=replace(s,"function number(s,x,y,size=40,align='center',max=9999)","function number(s,x,y,size=40,align='center',max=9999,color='#f7f3eb')")
s=replace(s,"c.fillStyle='#f7f3eb';c.fillText(String(s),x,y,max)","c.fillStyle=color;c.fillText(String(s),x,y,max)")
s=replace(s,"txt('Купівля',337,883,26,'#bbc5d1'","txt('Купівля',337,883,26,'#6FE3EE'")
s=replace(s,"txt('Продаж',609,883,26,'#bbc5d1'","txt('Продаж',609,883,26,'#FFB347'")
s=replace(s,"number(out(key+'1'),300,y,43);number(out(key+'2'),570,y,43)","number(out(key+'1'),300,y,43,'center',9999,'#6FE3EE');number(out(key+'2'),570,y,43,'center',9999,'#FFB347')")
s=replace(s,"'#df9988':d.startsWith('=')?'#c5cdd6':'#9bc8a5'):'#bbc5d1'","'#FF8585':d.startsWith('=')?'#AAB8CC':'#72E5AE'):'#AAB8CC'")

# Approved magnetic-storm palette only; preserve geometry and source logic.
kp_style85="function kpStyle85(k){const n=Number(k);if(k===null||k===undefined||String(k).trim()===''||!Number.isFinite(n)||n<0||n>9)return {color:'#C8D5E2',label:'Немає даних',valid:false};const i=Math.max(0,Math.floor(n)-3);return {color:['#32DD91','#F6C84B','#FFB347','#FF8A42','#FF655E','#E74646','#C644A2'][i],label:['Спокійна обстановка','Збурена обстановка','Слабка буря','Помірна буря','Сильна буря','Дуже сильна буря','Екстремальна буря'][i],valid:true}}"
kp_value85="""function kpValue85(k,x,y,size){const st=kpStyle85(k),v=st.valid?String(k):'—';c.save();c.font='700 '+size+'px "JetBrains Mono", "DejaVu Sans Mono", monospace';c.textBaseline='middle';c.textAlign='left';const left=x-c.measureText('Kp '+v).width/2;c.fillStyle='#C8D5E2';c.fillText('Kp',left,y);c.fillStyle=st.color;c.fillText(v,left+c.measureText('Kp ').width,y);c.restore()}"""
s=replace(s,"function kpMeter(k,x,y,w){",kp_style85+kp_value85+"function kpMeter(k,x,y,w){")
s=replace(s,"let colors=['#32dd91','#f6c84b','#ff655e'];let n=Number(k);for(let i=0;i<9;i++){let a=i<4?colors[0]:i===4?colors[1]:colors[2];","let st=kpStyle85(k),n=Number(k);for(let i=0;i<9;i++){let a=st.color;")
s=replace(s,"c.fillStyle=k&&i<Math.ceil(n)?a:'#33415f'","c.fillStyle=st.valid&&i<Math.ceil(n)?a:'#33415f'")
s=replace(s,"number(good?'Kp '+k:'Kp —',193,lowY+88,54)","kpValue85(k,193,lowY+88,54)")
s=replace(s,"!good?'Немає даних':n>=5?'Магнітна буря':n>=4?'Збурена обстановка':'Бурі немає'","kpStyle85(k).label")
s=replace(s,"!good?gold:n>=5?'#ff7777':n>=4?gold:'#5ce8ac'","!good?gold:kpStyle85(k).color")

# Approved sunrise and sunset colors; preserve coordinates, sizes and data.
s=replace(s,"txt('Схід',425,lowY+82,23,gold,'left')","txt('Схід',425,lowY+82,23,'#F6D58A','left')")
s=replace(s,"number(out('sunrise'),585,lowY+82,36)","number(out('sunrise'),585,lowY+82,36,'center',9999,'#F6D58A')")
s=replace(s,"txt('Захід',425,lowY+114,23,gold,'left')","txt('Захід',425,lowY+114,23,'#C8D5E2','left')")
s=replace(s,"number(out('sunset'),585,lowY+114,36)","number(out('sunset'),585,lowY+114,36,'center',9999,'#C8D5E2')")

# Approved compact Sun/Moon layout, natural texture from approved phase concept.
moon_texture85='UklGRngCAABXRUJQVlA4IGwCAACwDQCdASpAAEAAPqFCnEimJCMhMfcbaMAUCWkAEgz/LGYp67vqb7qi67rsSGbqZrWE+bHXmCHw1M3aatNEznmN/Dhr37CnDZ0PyjOA98O1n5VhgD393/uvBTAoXKLDHboaeNHQt93cj2TDM2RB7SUbv94X6xEAAP5sn/QvNqLCN5J4NvY27OvrglUUOWpVZBIZM9JNHHHr0oRaFP04m5vL0JUHmrahe6UhWnTevVaEtrHldB5yJiSWegzmwV+WGP2tC/Do3O3XWAYoVe8YitNlENoVhqjOqeprFf6KXRHZ4CCvOkcOAoasdhVXg3CIcqsHUfDUQUqjxSMtt25AzddPzkH1+PTzFpHJ7m6F/uqr79UnpA7p+APT2T25IOtb4ESTZ2kkl5YG0LQgmyN0G0t2e8NDCd+gHe16uk6ZFXy4avoAbADUohT4r//8QWLsgqyYsb0NckldA0PrkAE710YFsfCY/dIked9eIeuDFWuhdMMbOlNXB0wzNnX/OnMIlvhAv4BUqq9Kz9wyFml9HfrB0W7f/ZlfTxWVixtIzsNqQfOhWpAEMGPCZjqwaRkhm2FQ3rTDsxz3ETQ67c6YqS9GyRdw1PSdfzityX2LgcKohNzSzsN7JoA+Wfb1fmU6e8ld+H3M58j9+7Q44nFI/jRS+KG4Kg0yFGtoNOCBd333OpTERqNbjnU03jOALACAe3OgrnwbRn7lE+4cUzuQMJPYwr79vGr8uuewUfmReXDALQTscoXiQWr3ouuQJ/tpg8PxKb1fR/ZkOwoRwydFyXuBaKz/wqbq1OytU6w/CA5nt9DPxO+iLdI9yoAAAA=='
raw_moon=base64.b64decode(moon_texture85,validate=True)
assert raw_moon[:4]==b'RIFF' and raw_moon[8:12]==b'WEBP' and int.from_bytes(raw_moon[4:8],'little')+8==len(raw_moon)
moon_art_js="const moonArt85=new Image();moonArt85.src='data:image/webp;base64,"+moon_texture85+"';"
s=replace(s,art_anchor,art_anchor+moon_art_js)
moon_panel_js=r'''
function moonIndex85(value){
    const t=String(value??'').toLocaleLowerCase('uk-UA').trim();
    if(!t||t==='—')return -1;
    if(/молодик|новий місяць|новолун|новий місяц/.test(t))return 0;
    if(/перша чверть/.test(t))return 2;
    if(/повня|повний місяць/.test(t))return 4;
    if(/остання чверть|третя чверть/.test(t))return 6;
    if(/спад|спада|старий/.test(t))return /серп|старий/.test(t)?7:5;
    if(/зрост|молодий/.test(t))return /серп|молодий/.test(t)?1:3;
    return -1;
}
function moonDisc85(phase,x,y,r){
    const i=moonIndex85(phase);
    if(i<0)return;
    c.save();c.translate(x,y);
    c.beginPath();c.arc(0,0,r,0,Math.PI*2);c.clip();
    const textured=moonArt85.complete&&moonArt85.naturalWidth>0;
    function surface(){if(textured)c.drawImage(moonArt85,-r,-r,2*r,2*r);else{c.fillStyle='#C8D5E2';c.fillRect(-r,-r,2*r,2*r)}}
    c.fillStyle='#101D30';c.fillRect(-r,-r,2*r,2*r);
    c.globalAlpha=.14;surface();c.globalAlpha=1;
    if(i===4){surface()}else if(i!==0){
        // Trace illumination on the right for waxing, left for waning.
        // Reflect only the mask, not the lunar surface.
        c.save();c.scale(i>4?-1:1,1);c.beginPath();
        c.arc(0,0,r,-Math.PI/2,Math.PI/2,false);
        const q=i>4?8-i:i;
        if(q===2)c.lineTo(0,-r);
        else c.ellipse(0,0,r*.60,r,0,Math.PI/2,q===1?-Math.PI/2:3*Math.PI/2,q===1);
        c.closePath();c.restore();c.clip();surface();
    }
    c.restore();
}
function sunMark85(x,y,color,up){
    c.save();c.translate(x,y);c.strokeStyle=color;c.lineWidth=2;c.lineCap='round';c.lineJoin='round';c.beginPath();
    c.arc(0,4,7,Math.PI,Math.PI*2);c.moveTo(-11,7);c.lineTo(11,7);c.moveTo(-8,10);c.lineTo(8,10);
    c.moveTo(-12,2);c.lineTo(-9,2);c.moveTo(9,2);c.lineTo(12,2);
    c.moveTo(-9,-5);c.lineTo(-7,-3);c.moveTo(9,-5);c.lineTo(7,-3);
    c.moveTo(0,-16);c.lineTo(0,-7);
    if(up){c.moveTo(-4,-12);c.lineTo(0,-16);c.lineTo(4,-12)}else{c.moveTo(-4,-11);c.lineTo(0,-7);c.lineTo(4,-11)}
    c.stroke();c.restore();
}
function sunMoonDivider85(y){
    c.save();c.strokeStyle='#46586B';c.lineWidth=1;
    c.beginPath();c.moveTo(395,y+98);c.lineTo(638,y+98);c.moveTo(395,y+130);c.lineTo(638,y+130);
    c.moveTo(646,y+62);c.lineTo(646,y+193);c.stroke();c.restore();
}
'''
s=replace(s,"function kpMeter(k,x,y,w){",moon_panel_js+"function kpMeter(k,x,y,w){")
s=replace(s,"txt('Схід',425,lowY+82,23,'#F6D58A','left')","sunMoonDivider85(lowY);sunMark85(407,lowY+82,'#F6D58A',true);txt('Схід сонця',425,lowY+82,19,'#F6D58A','left',600,105)")
s=replace(s,"txt('Захід',425,lowY+114,23,'#C8D5E2','left')","sunMark85(407,lowY+114,'#C8D5E2',false);txt('Захід сонця',425,lowY+114,19,'#C8D5E2','left',600,105)")
s=replace(s,"txt('День: '+duration(),583,lowY+147,25,white,'center')","txt('Тривалість дня',516,lowY+148,19,'#C8D5E2','center',600,235);txt(duration(),516,lowY+178,26,white,'center',700,235)")
s=replace(s,"wrap('Місяць: '+out('moon'),583,lowY+178,370,22,23,2,'center')","moonDisc85(val('moon'),716,lowY+104,41);wrap(out('moon'),716,lowY+161,128,18,20,2,'center')")

# Approved project-wide heading typeface; leave body and numeric fonts unchanged.
title_start=s.index('function title(')
title_end=s.index('}',s.index('c.restore()',title_start))+1
title_body=s[title_start:title_end]
title_body=replace(title_body,'c.font=\u0060700 \u0024{size}px Montserrat, Arial, sans-serif\u0060','c.font=\u0060italic 700 \u0024{size}px "Playfair Display", Georgia, serif\u0060')
s=s[:title_start]+title_body+s[title_end:]
s=replace(s,'c.font=\u0060700 \u0024{fs}px Montserrat, Arial\u0060','c.font=\u0060italic 700 \u0024{fs}px "Playfair Display", Georgia, serif\u0060')
s=replace(s,"txt(s,x,432,28,white,'center')","title(s,x-85,432,170,28,white)")

# Georgia Bold for numeric readouts; use a licensed system font or a clear serif fallback.
# Two independent numeric functions (number and Kp) intentionally share the same family.
old='"JetBrains Mono", "DejaVu Sans Mono", monospace'
assert s.count(old)==2, 'Expected main and Kp numeric fonts'
s=s.replace(old,'Georgia, "Liberation Serif", serif')
s=replace(s,"c.font='800 '+size+'px JetBrainsMono, monospace'","c.font='700 '+size+'px Georgia, Liberation Serif, serif'")
# Preserve the original body typography; use bold serif for standalone forecast times.
s=replace(s,"txt(['08:00','14:00','20:00','23:00'][i],x,463,25,'#bbc5d1','center',400)","number(['08:00','14:00','20:00','23:00'][i],x,463,25,'center',9999,'#bbc5d1')")

# Georgia Bold Italic for the wish text only; measure and draw with the same font.
s=replace(s,'function fullLines(text,w,sz){c.save();c.font=\u0060700 \u0024{sz}px Montserrat, Arial\u0060','function fullLines(text,w,sz,font=null){c.save();c.font=font||\u0060700 \u0024{sz}px Montserrat, Arial\u0060')
wish_text85="""function wishText85(v,x,y,size,color,align,weight,max){c.save();c.font='italic '+weight+' '+size+'px Georgia, "Liberation Serif", serif';c.textBaseline='middle';c.textAlign=align;c.fillStyle=color;c.fillText(String(v),x,y,max);c.restore()}"""
s=replace(s,'function draw(showWatermark=true){',wish_text85+'\n'+'function draw(showWatermark=true){')
s=replace(s,'wishLines=fullLines(val("prediction"),1490,36.25)',"wishLines=fullLines(val('prediction'),1490,36.25,'italic 700 36.25px Georgia, Liberation Serif, serif')")
s=replace(s,"wishLines.forEach((l,i)=>txt(l,800,wishY+85+i*40,36.25,white,'center',700,1490))","wishLines.forEach((l,i)=>wishText85(l,800,wishY+85+i*40,36.25,'#E187FF','center',700,1490))")

# Approved weather palette and textured icons cropped from the approved concept.
weather_sprite85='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'
weather_raw85=base64.b64decode(weather_sprite85,validate=True)
assert weather_raw85[:4]==b'RIFF' and weather_raw85[8:12]==b'WEBP' and len(weather_raw85)==int.from_bytes(weather_raw85[4:8],'little')+8
s=replace(s,art_anchor,art_anchor+"const weatherSprite85=new Image();weatherSprite85.src='data:image/webp;base64,"+weather_sprite85+"';")
weather_js85=r'''
function temperatureColor85(value){
    const v=String(value??'').trim().replace(',','.').replace('−','-');
    if(!v||!Number.isFinite(Number(v)))return '#C8D5E2';
    return Number(v)>0?'#F6D58A':Number(v)<0?'#6FE3EE':'#C8D5E2';
}
function weather85(code,x,y,slot){
    const n=Number(code),time=['08:00','14:00','20:00','23:00'][slot];
    const rise=val('sunrise'),set=val('sunset');
    const night=/^\d{2}:\d{2}$/.test(rise)&&/^\d{2}:\d{2}$/.test(set)&&(time<rise||time>=set);
    if(![2,3,4,5].includes(n)||!weatherSprite85.naturalWidth){weather(n,x,y);return}
    c.save();
    const index=n===2?(night?2:1):0,precip=n===4||n===5;
    c.drawImage(weatherSprite85,index*36,0,36,24,x-44,y-(precip?35:27),88,58);
    if(precip){
        for(let j=-1;j<=1;j++){
            let xx=x+j*20,yy=y+28;
            if(n===5){
                c.strokeStyle='#ECF8FF';c.lineWidth=1.8;
                for(let k=0;k<3;k++){let t=k*Math.PI/3;c.beginPath();c.moveTo(xx-5*Math.cos(t),yy-5*Math.sin(t));c.lineTo(xx+5*Math.cos(t),yy+5*Math.sin(t));c.stroke()}
            }else{
                let g=c.createLinearGradient(xx,yy-7,xx,yy+6);g.addColorStop(0,'#D2F5FF');g.addColorStop(1,'#318DE8');c.fillStyle=g;c.beginPath();c.moveTo(xx,yy-8);c.bezierCurveTo(xx+11,yy+5,xx-11,yy+5,xx,yy-8);c.fill();
            }
        }
    }
    c.restore();
}
'''
s=replace(s,'function weather(i,x,y){',weather_js85+'function weather(i,x,y){')
s=replace(s,"c.translate(x,522);c.scale(1.18,1.18);weather(val('w'+i),0,0)","c.translate(x,512);c.scale(1.18,1.18);weather85(val('w'+i),0,0,i)")
s=replace(s,"number(signed(val('t'+i)),x,570,56)","number(signed(val('t'+i)),x,570,56,'center',170,temperatureColor85(val('t'+i)))")
s=replace(s,"txt('Відч. '+signed(val('feel'+i)),x,615,30,'#d0deef','center')","txt('Відч. '+signed(val('feel'+i)),x,615,30,temperatureColor85(val('feel'+i)),'center')")
# Both browser entry points must decode the new sprite before rendering.
assert s.count('...art.map(i=>i.decode())')==2, 'Unexpected image-loading entry points'
s=s.replace('...art.map(i=>i.decode())','...art.map(i=>i.decode()),weatherSprite85.decode()')

p.write_text(s,encoding='utf-8')

# Keep all existing source validation; version the candidate only.
for filename in ('viewer.py','check_update.py','test_viewer.py','test_update.py'):
    p=base/filename
    s=p.read_text(encoding='utf-8').replace("'8.3'","'8.5'").replace('"8.3"','"8.5"')
    p.write_text(s,encoding='utf-8')

# Currency freshness: compare actual published rates, not an independent cache.
p=base/'viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"'powerCheckedAt':diagnostics.get('power',{}).get('retrievedAt',dt.isoformat())","'powerCheckedAt':diagnostics.get('power',{}).get('retrievedAt',dt.isoformat()),'rateSnapshot':status.get('rateSnapshot')")
p.write_text(s,encoding='utf-8')

p=base/'check_update.py'
s=p.read_text(encoding='utf-8')
currency_check=r'''
from decimal import Decimal, ROUND_HALF_UP
from urllib.request import Request, urlopen
import math

CASH_URL='https://api.privatbank.ua/p24api/pubinfo?json&exchange&coursid=5'

def normalize_cash_rates(rows):
    if not isinstance(rows,list):
        raise ValueError('Unexpected cash rate response')
    result={}
    for code in ('USD','EUR'):
        matches=[r for r in rows if isinstance(r,dict) and r.get('ccy')==code and r.get('base_ccy')=='UAH']
        if len(matches)!=1:
            raise ValueError('Missing or duplicate cash rate')
        row=matches[0]
        if any(isinstance(row.get(k),bool) for k in ('buy','sale')):
            raise ValueError('Invalid cash rate')
        buy,sell=float(row['buy']),float(row['sale'])
        if not (math.isfinite(buy) and math.isfinite(sell) and 1<=buy<=sell<=500):
            raise ValueError('Invalid cash rate')
        for i,value in enumerate((buy,sell),1):
            # Match JavaScript toFixed(2) used by the actual renderer.
            result[code.lower()+str(i)]=str(Decimal.from_float(value).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)).replace('.',',')
    return result

def fetch_cash_rates():
    req=Request(CASH_URL,headers={'Accept':'application/json','User-Agent':'OkhtyrkaDaily/8.5'})
    with urlopen(req,timeout=10) as response:
        return normalize_cash_rates(json.loads(response.read(65536)))

def currency_changed(meta,live,day):
    # No reliable bank response: never infer a change or use invented values.
    if live is None:
        return False
    snapshot=meta.get('rateSnapshot') or {}
    return snapshot.get('date')!=day or snapshot.get('bank')!='cash' or snapshot.get('values')!=live

'''
s=replace(s,'def needs_render(',currency_check+'\ndef needs_render(')
s=replace(s,"        with open(os.environ['GITHUB_OUTPUT'],'a') as f:",r'''        try:
            live_cash=fetch_cash_rates()
            cash_changed=currency_changed(meta,live_cash,now.date().isoformat())
            print('CASH RATE CHANGED' if cash_changed else 'CASH RATE UNCHANGED')
            changed=changed or cash_changed
        except Exception as e:
            print('CASH RATE CHECK UNAVAILABLE:',type(e).__name__)
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:''')
p.write_text(s,encoding='utf-8')

p=base/'test_update.py'
s=p.read_text(encoding='utf-8')
s+=r'''
from check_update import normalize_cash_rates,currency_changed
cash_fixture=[
    {'ccy':'USD','base_ccy':'UAH','buy':'40.10000','sale':'40.40000'},
    {'ccy':'EUR','base_ccy':'UAH','buy':'44.20000','sale':'44.50000'}
]
live=normalize_cash_rates(cash_fixture)
assert live=={'usd1':'40,10','usd2':'40,40','eur1':'44,20','eur2':'44,50'}
day='2027-01-02'
published={'rateSnapshot':{'date':day,'bank':'cash','values':live}}
assert not currency_changed(published,live,day)
for key in live:
    assert currency_changed(published,{**live,key:'49,99'},day)
assert currency_changed({},live,day)
assert currency_changed(published,live,'2027-01-03')
assert currency_changed({'rateSnapshot':{**published['rateSnapshot'],'bank':'mono'}},live,day)
assert not currency_changed(published,None,day)
for rows in (cash_fixture[:1],cash_fixture+[cash_fixture[0]],[{**cash_fixture[0],'buy':'NaN'},cash_fixture[1]],[{**cash_fixture[0],'buy':'50'},cash_fixture[1]]):
    try: normalize_cash_rates(rows)
    except ValueError: pass
    else: raise AssertionError('Accepted invalid bank response')
print('PASS cash currency change detection, all four values, fallback recovery and invalid responses')
'''
p.write_text(s,encoding='utf-8')

# Persist only verified bank snapshots from successful published editions.
p=base/'check_update.py'
s=p.read_text(encoding='utf-8')
history_helper=r'''
def published_rate_history(meta):
    if not isinstance(meta,dict):
        return {}
    history=meta.get('rateHistory')
    candidates=list(history.values()) if isinstance(history,dict) else []
    candidates.append(meta.get('rateSnapshot'))
    valid={}
    for item in candidates:
        if not isinstance(item,dict) or item.get('bank') not in ('cash','mono'):
            continue
        day=item.get('date')
        values=item.get('values')
        if not isinstance(day,str) or not isinstance(values,dict):
            continue
        try:
            if datetime.strptime(day,'%Y-%m-%d').date().isoformat()!=day:
                continue
            if set(values)!= {'usd1','usd2','eur1','eur2'}:
                continue
            for key in ('usd','eur'):
                buy,sell=(Decimal(str(values[key+suffix]).replace(',','.')) for suffix in ('1','2'))
                if not (buy.is_finite() and sell.is_finite() and 1<=buy<=sell<=500):
                    raise ValueError('Invalid rate')
        except (ValueError,ArithmeticError,TypeError):
            continue
        valid[day+'|'+item['bank']]=item
    return {key:valid[key] for key in sorted(valid)[-40:]}

'''
s=replace(s,'def needs_render(',history_helper+'\ndef needs_render(')
p.write_text(s,encoding='utf-8')

p=base/'render.py'
s=p.read_text(encoding='utf-8')
s=replace(s,'from lapka import fetch','from lapka import fetch\nfrom check_update import published_rate_history')
s=replace(s,"    page.evaluate('h=>importRateHistory(h)',read(cache,{}))",r'''    try: published=read(root.parent/'review'/'latest.json',{})
    except (OSError,ValueError): published={}
    page.evaluate('h=>importRateHistory(h)',{**read(cache,{}),**published_rate_history(published)})''')
s=replace(s,"(out/'status.json').write_text", "result['rateHistory']=published_rate_history({'rateHistory':history,'rateSnapshot':result.get('rateSnapshot')})\n(out/'status.json').write_text")
p.write_text(s,encoding='utf-8')

p=base/'viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"'rateSnapshot':status.get('rateSnapshot')","'rateSnapshot':status.get('rateSnapshot'),'rateHistory':status.get('rateHistory',{})")
p.write_text(s,encoding='utf-8')

p=base/'test_update.py'
s=p.read_text(encoding='utf-8')
s+=r'''
from check_update import published_rate_history
old_day='2027-01-01'
old_rates={**live,'usd1':'40,00'}
old_snapshot={'date':old_day,'bank':'cash','values':old_rates}
new_snapshot={'date':day,'bank':'cash','values':live}
assert published_rate_history({'rateSnapshot':old_snapshot})=={old_day+'|cash':old_snapshot}
retained=published_rate_history({'rateHistory':{old_day+'|cash':old_snapshot},'rateSnapshot':new_snapshot})
assert retained[old_day+'|cash']['values']['usd1']=='40,00'
assert retained[day+'|cash']['values']['usd1']=='40,10'
assert not published_rate_history({'rateSnapshot':{**old_snapshot,'values':{'usd1':'40,00'}}})
assert not published_rate_history({'rateSnapshot':{**old_snapshot,'date':'invalid'}})
assert not published_rate_history({'rateSnapshot':{**old_snapshot,'bank':'unknown'}})
print('PASS published bank history survives fresh runner and rejects invalid snapshots')
'''
p.write_text(s,encoding='utf-8')

# Midnight-safe degraded edition: never relax the electricity-source validation.
p=base/'check_update.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"        Path('review/power-hash.txt').write_text(digest(json.loads((Path(__file__).parent/'output/power.json').read_text())))",r'''        power_file=Path(__file__).parent/'output/power.json'
        Path('review/power-hash.txt').write_text(digest(json.loads(power_file.read_text())) if power_file.exists() else 'unavailable')''')
s=replace(s,"        data=fetch(); now=datetime.now(ZoneInfo('Europe/Kyiv')); state=Path('review/power-hash.txt'); latest=Path('review/latest.json')",r'''        try:
            power_digest=digest(fetch())
        except Exception as e:
            power_digest='unavailable'
            print('POWER CHECK UNAVAILABLE:',type(e).__name__)
        now=datetime.now(ZoneInfo('Europe/Kyiv')); state=Path('review/power-hash.txt'); latest=Path('review/latest.json')''')
s=replace(s,'needs_render(digest(data),old,meta,now,','needs_render(power_digest,old,meta,now,')
p.write_text(s,encoding='utf-8')

p=base/'index.html'
s=p.read_text(encoding='utf-8')
s=replace(s,"function coreReady(){return !demo&&autoMode&&!edited&&checkedSources.has('weather')&&checkedSources.has('currency')&&checkedSources.has('kp')&&weatherIds.every(id=>!!val(id))&&currencyIds.every(id=>!!val(id))&&powerValid()&&!!val('kp')}","function otherSourcesReady85(){return !demo&&autoMode&&!edited&&checkedSources.has('weather')&&checkedSources.has('currency')&&checkedSources.has('kp')&&weatherIds.every(id=>!!val(id))&&currencyIds.every(id=>!!val(id))&&!!val('kp')}function coreReady(){return otherSourcesReady85()&&powerValid()}")
s=replace(s,"powerVerified:powerValid(),calendarReviewed:calValid()","powerVerified:powerValid(),otherSourcesReady:otherSourcesReady85(),powerOmitted:!powerValid()&&powerPresentation().every(r=>r.lines.length===1&&r.lines[0]==='—'&&!r.total),calendarReviewed:calValid()")
old="'ОСНОВНІ ДАНІ НЕ ПІДТВЕРДЖЕНО • НЕ ПУБЛІКУВАТИ'"
assert s.count(old)==2, 'Expected header and footer source warnings'
s=s.replace(old,"(otherSourcesReady85()&&!powerValid()?'ГРАФІК СВІТЛА НЕ ПІДТВЕРДЖЕНО • НЕ ВИКОРИСТОВУВАТИ ДЛЯ ПЛАНУВАННЯ':"+old+")")
p.write_text(s,encoding='utf-8')

p=base/'render.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"if 'power' in review: (out/'power.json').write_text(json.dumps(review['power'],ensure_ascii=False,indent=2),encoding='utf-8')","if 'power' in review: (out/'power.json').write_text(json.dumps(review['power'],ensure_ascii=False,indent=2),encoding='utf-8')\nelse: (out/'power.json').unlink(missing_ok=True)")
s=replace(s,"if power_status['ok'] and not result['powerVerified']: raise RuntimeError('Validated power data not rendered')","if power_status['ok'] and not result['powerVerified']: raise RuntimeError('Validated power data not rendered')\nif not power_status['ok'] and (result.get('powerVerified') or result.get('powerOmitted') is not True): raise RuntimeError('Unverified power must be omitted')")
p.write_text(s,encoding='utf-8')

p=base/'viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,r'''    if status.get('coreReady') is not True or not status.get('powerVerified') or not all(diagnostics.get(k,{}).get('ok') is True for k in ('weather','currency','kp','power')):
        raise ValueError('Core sources not verified: leave previous dated preview untouched')''',r'''    other_ok=all(diagnostics.get(k,{}).get('ok') is True for k in ('weather','currency','kp'))
    full=other_ok and status.get('coreReady') is True and status.get('powerVerified') is True and diagnostics.get('power',{}).get('ok') is True
    partial=other_ok and status.get('otherSourcesReady') is True and status.get('coreReady') is False and status.get('powerVerified') is False and status.get('powerOmitted') is True and diagnostics.get('power',{}).get('ok') is False and status['complete'] is False
    if not (full or partial):
        raise ValueError('Core sources not verified: leave previous dated preview untouched')''')
s=replace(s,"'reviewOnly':False,'calendarPartial'","'reviewOnly':partial,'powerVerified':full,'calendarPartial'")
p.write_text(s,encoding='utf-8')

p=base/'test_viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"            self.assertEqual(h,(dest/'latest.json').read_text())",r'''            self.assertEqual(h,(dest/'latest.json').read_text())
            status.update(coreReady=False,powerVerified=False,otherSourcesReady=True,powerOmitted=True)
            status['sourceDiagnostics']['power']={'ok':False}
            save(); stage(src,dest,date)
            partial=json.loads((dest/'latest.json').read_text())
            self.assertTrue(partial['reviewOnly']); self.assertFalse(partial['powerVerified'])
            status['powerOmitted']=False; save()
            with self.assertRaises(ValueError): stage(src,dest,date)
            status['powerOmitted']=True; status['sourceDiagnostics']['currency']={'ok':False}; save()
            with self.assertRaises(ValueError): stage(src,dest,date)
            status['sourceDiagnostics']['currency']={'ok':True}; status['sourceDiagnostics']['power']={'ok':True}
            status.update(coreReady=True,powerVerified=True,powerOmitted=False)''')
p.write_text(s,encoding='utf-8')

p=base/'test_update.py'
s=p.read_text(encoding='utf-8')
s+=r'''
assert needs_render('unavailable','a',meta,now,assets=True)
assert needs_render('a','unavailable',meta,now,assets=True)
assert not needs_render('unavailable','unavailable',meta,now,assets=True)
assert needs_render('unavailable','unavailable',meta,now.replace(day=3),assets=True)
print('PASS midnight rollover and power-source recovery decisions')
'''
p.write_text(s,encoding='utf-8')

# Install the actual italic heading font alongside existing body and number fonts.
p=base/'render.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"('Montserrat','https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf')","('PlayfairDisplayItalic','https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf'),('Montserrat','https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf')")
p.write_text(s,encoding='utf-8')

# Report the real installed numeric font without distributing proprietary font files.
p=base/'render.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"font_ready=setup_heading_font()","font_ready=setup_heading_font()\nnumber_font=subprocess.check_output(['fc-match','-f','%{family}','Georgia:style=Bold'],text=True)\nprint('Numeric font resolved:',number_font)\nif 'Georgia' not in number_font: print('Georgia unavailable; serif fallback is used')")
p.write_text(s,encoding='utf-8')

# Independent calendar sources: verified Ukrainian dates and dated PЦУ excerpts.
# December 2026: Parliament Information Department, published 01 Dec 2026:
# https://www.golos.com.ua/article/393696 ; international/foreign dates excluded.
# This is a selected digest, not a claim that all Ukrainian anniversaries are listed.
p=base/'calendar_sources85.py'
p.write_text(r'''
from datetime import date
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import re

MONTHS=('січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня')
STATE_DEC={1:'День працівників прокуратури',4:'День ракетних військ і артилерії',5:'День працівників статистики',6:'День Збройних Сил України',7:'День місцевого самоврядування',10:'День прав людини',11:'День пам’яті євреїв Криму і кримчаків — жертв Другої світової війни',12:'День Сухопутних військ України',13:'День благодійництва',14:'День вшанування ліквідаторів аварії на ЧАЕС',15:'День працівників суду',17:'День працівника державної виконавчої служби',19:'День адвокатури',22:'День енергетика; День працівників дипломатичної служби',24:'День працівників архівних установ',25:'Різдво Христове'}
STATE_SOURCE='https://www.golos.com.ua/article/393696'
CHURCH_ROOT='https://www.pravoslaviavolyni.org.ua'
FAST_SOURCE=CHURCH_ROOT+'/stattia/1096-rizdvianyi-pist-15-lystopada-24-hrudnia/'
def state_entry(day):
    if day.year==2026 and day.month==12:
        return {'date':day.isoformat(),'text':STATE_DEC.get(day.day,'У перевіреній добірці українських дат немає'),'source':'Голос України · довідник ВРУ','url':STATE_SOURCE}
    return None
class DayText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.hidden+=1
        if not self.hidden and tag in ('h1','h2','h3','p','div','br','li','section','article'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.hidden=max(0,self.hidden-1)
        if not self.hidden and tag in ('h1','h2','h3','p','div','li','section','article'): self.parts.append('\n')
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)
def parse_volyn(html,day):
    parser=DayText();parser.feed(html)
    lines=[' '.join(x.split()) for x in ''.join(parser.parts).splitlines() if x.strip()]
    expected=f'{day.day} {MONTHS[day.month-1]}'
    # Require a dated calendar heading and a weekday, excluding the changing site header.
    for i,part in enumerate(lines):
        if part.casefold()!=expected: continue
        window=lines[i+1:i+14]
        if not any(re.search(r'понеділок|вівторок|середа|четвер|п.ятниця|субота|неділя',x,re.I) for x in window[:3]): continue
        selected=[]
        for line in window:
            if re.search(r'День заснування храму|Попередній день|Наступний день|Сайти нашої|Наші банери|^\d{4}$',line,re.I): break
            if re.search(r'мучени|святител|преподоб|апостол|пророк|благовір|правед|собор|різдв|богородиц|передсвят|віддання|великомуч|священномуч|свят[оаі]|пам.ят|сповідник',line,re.I):
                if not re.search(r'після П.ятдесятниці',line,re.I): selected.append(line)
        text=' '.join(selected).strip()
        if 15<=len(text)<=1000:
            return {'date':day.isoformat(),'church':text,'source':'Волинська єпархія ПЦУ','url':f'{CHURCH_ROOT}/kalendar/{day:%Y/%m/%d}/'}
    raise ValueError('Dated church entry unavailable')
def church_entry(day):
    url=f'{CHURCH_ROOT}/kalendar/{day:%Y/%m/%d}/'
    try:
        with urlopen(Request(url,headers={'User-Agent':'OkhtyrkaCalendar/1.0'}),timeout=12) as resp:
            final=urlsplit(resp.geturl())
            if final.scheme!='https' or final.hostname not in ('www.pravoslaviavolyni.org.ua','pravoslaviavolyni.org.ua') or final.path.rstrip('/')!=urlsplit(url).path.rstrip('/'): raise ValueError('Unexpected calendar redirect')
            raw=resp.read(1500001)
        if len(raw)>1500000: raise ValueError('Calendar too large')
        result=parse_volyn(raw.decode('utf-8'),day)
    except Exception:
        # Independently checked, dated fallback for today's edition.
        if day.isoformat()!='2026-12-21': raise
        result={'date':day.isoformat(),'church':'Мучениці Юліанії; святителя Петра, митрополита Київського; мученика Фемістоклея; святителя Філарета Київського.','source':'Волинська єпархія ПЦУ (перевірена добірка)','url':url}
    if (day.month,day.day)>=(11,15) and (day.month,day.day)<=(12,24):
        result['fast']='Різдвяний піст';result['fastUrl']=FAST_SOURCE
    return result
if __name__=='__main__':
    sample='<h1>21 грудня</h1><p>Понеділок</p><p>Тиждень 30-й після П’ятдесятниці</p><p>Мучениці Юліанії. Святителя Петра Київського.</p><h2>День заснування храму</h2><p>Не календарна пам’ять</p>'
    d=date(2026,12,21)
    assert 'Юліанії' in parse_volyn(sample,d)['church']
    assert 'Не календарна' not in parse_volyn(sample,d)['church']
    try: parse_volyn(sample,date(2026,12,22))
    except ValueError: pass
    else: raise AssertionError('Wrong church date accepted')
    assert 'немає' in state_entry(d)['text']
    assert 'День енергетика' in state_entry(date(2026,12,22))['text']
    assert state_entry(date(2027,1,1)) is None
    print('PASS independent dated calendars and verified empty selection')
''',encoding='utf-8')

p=base/'render.py'
s=p.read_text(encoding='utf-8')
s=replace(s,'from parish import fetch_parish\nif now.year==2027:',r'''from calendar_sources85 import church_entry, state_entry
try:
    review['church85']=church_entry(now.date())
    print('Church calendar confirmed:',review['church85']['date'])
except Exception as e:
    print('Dated church calendar unavailable:',type(e).__name__)
state85=state_entry(now.date())
if state85:
    review['state85']=state85
    print('State calendar digest confirmed:',state85['date'])
from parish import fetch_parish
if now.year==2027 and 'church85' not in review:''')
p.write_text(s,encoding='utf-8')

p=base/'index.html'
s=p.read_text(encoding='utf-8')
s=replace(s,"let calendarAutoDate='';let dailyCalendarSource='';","let calendarAutoDate='';let dailyCalendarSource='';let church85Date='',state85Date='',fast85Date='';")
s=replace(s,"calendarAutoDate='';dailyCalendarSource='';$('calOK').checked=false;","calendarAutoDate='';dailyCalendarSource='';church85Date='';state85Date='';fast85Date='';$('calOK').checked=false;")
s=replace(s,"let a=review.calendar;",r'''let a=review.calendar;
let ch85=review.church85,st85=review.state85;
if(ch85?.date===val('date')&&typeof ch85.church==='string'&&ch85.church.trim()&&ch85.church.length<=1000){
    assign({church:ch85.church});church85Date=val('date');calendarAutoDate=val('date');dailyCalendarSource=ch85.source||'ПЦУ';
    if(ch85.fast==='Різдвяний піст'){assign({fast:ch85.fast});fast85Date=val('date')}
    $('sources').value=[val('sources'),dailyCalendarSource].filter(Boolean).join(' · ');
}
if(st85?.date===val('date')&&typeof st85.text==='string'&&st85.text.trim()&&st85.text.length<=500){
    assign({holidays:st85.text});state85Date=val('date');$('sources').value=[val('sources'),st85.source||'Довідник ВРУ'].filter(Boolean).join(' · ');
}''')
s=replace(s,"(ok||parishOK)&&val('church')","(ok||parishOK||church85Date===val('date'))&&val('church')")
s=replace(s,"fast=fullLines(ok?'Піст: '+out('fast'):'Піст: не підтверджено'","fast=fullLines((ok||fast85Date===val('date'))?'Піст: '+out('fast'):'Піст: не підтверджено'")
s=replace(s,"holiday=fullLines(ok&&val('holidays')","holiday=fullLines((ok||state85Date===val('date'))&&val('holidays')")
# Manual editor changes revoke independently verified calendar flags.
s=replace(s,"$('calOK').checked=false;calendarAutoDate='';}if(['currencyType'","$('calOK').checked=false;calendarAutoDate='';church85Date='';state85Date='';fast85Date='';dailyCalendarSource='';}if(['currencyType'")
p.write_text(s,encoding='utf-8')

# Run calendar parser checks as part of the existing Python test suite.
p=base/'test_update.py'
s=p.read_text(encoding='utf-8')
s+="\nimport runpy\nrunpy.run_module('calendar_sources85',run_name='__main__')\n"
p.write_text(s,encoding='utf-8')

# Provide a share action without sending anything to groups automatically.
p=base/'site'/'review.html'
s=p.read_text(encoding='utf-8')
s=replace(s,'<button id="save" hidden>Зберегти PNG</button>','<button id="save" hidden>Зберегти PNG</button><button id="share" hidden>Поділитися PNG</button>')
s=replace(s,'let health=null;','let health=null,shareFile=null,shareGeneration=null;')
s=replace(s,"current.reviewOnly?'ПЕРЕВІРОЧНИЙ БАНЕР • НЕ ПУБЛІКУВАТИ'","current.powerVerified===false?'ГРАФІК СВІТЛА НЕ ПІДТВЕРДЖЕНО':current.reviewOnly?'ПЕРЕВІРОЧНИЙ БАНЕР • НЕ ПУБЛІКУВАТИ'")
s=replace(s,"'Графік світла може змінюватися. '","current.powerVerified===false?'Актуальні години відключень відсутні. Інші дані оновлено. Не використовуйте для планування відключень. ':'Графік світла може змінюватися. '")

s=replace(s,"$('save').hidden=bad;","$('save').hidden=bad;$('share').hidden=bad||!shareFile||shareGeneration!==current.generatedAt;")
s=replace(s,"current=d;}const hr=","current=d;shareFile=null;shareGeneration=null;try{const b=await fetch(u,{cache:'no-store',signal:AbortSignal.timeout(15000)}).then(r=>{if(!r.ok)throw Error('PNG');return r.blob()});if(b.type==='image/png'){shareFile=new File([b],'Okhtyrka-'+d.date+'.png',{type:'image/png'});shareGeneration=d.generatedAt}}catch{} }const hr=")
s=replace(s,"$('refresh').onclick=refresh;","""$('share').onclick=async()=>{display();if($('share').hidden||!shareFile)return;try{if(navigator.share&&navigator.canShare?.({files:[shareFile]}))await navigator.share({files:[shareFile],title:'Охтирка • Інформація дня'});else $('save').click()}catch(e){if(e.name!=='AbortError')$('notice').textContent='Не вдалося поділитися. Збережіть PNG.'}};$('refresh').onclick=refresh;""")
for old,new in [["<button id=\"refresh\">↻ Оновити</button>","<button id=\"refresh\">↻ Оновити</button><button id=\"zoom\" aria-pressed=\"false\">🔍 Збільшити</button>"],["#banner{width:100%;height:auto;display:block;border-radius:7px}","#banner{width:100%;height:auto;display:block;border-radius:7px}#full.zoomed{overflow:auto;max-height:80vh;text-align:left;touch-action:pan-x pan-y}#full.zoomed #banner{width:180%;max-width:none}"],["$('refresh').onclick=refresh;","$('zoom').onclick=()=>{let z=$('full').classList.toggle('zoomed');$('zoom').textContent=z?'Зменшити':'🔍 Збільшити';$('zoom').setAttribute('aria-pressed',String(z))};$('full').addEventListener('click',e=>{if($('full').classList.contains('zoomed'))e.preventDefault()});$('refresh').onclick=refresh;"]]:
    s=replace(s,old,new)
p.write_text(s,encoding='utf-8')

# Existing tests must continue to pass. Add year/wish/phase checks.
p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"title.toString().includes('700 \u0024{size}px Montserrat')","title.toString().includes('Playfair Display')")
anchor="    for name,expr in tests.items():"
s=replace(s,anchor,"""    tests.update({
      'approved Georgia numeric fonts': "number.toString().includes('Georgia') && outage84.toString().includes('Georgia') && kpValue85.toString().includes('Georgia') && txt.toString().includes('Montserrat')",
      'weather image decoded': "weatherSprite85.complete && weatherSprite85.naturalWidth===108 && weatherSprite85.naturalHeight===24",
      'independent calendar display': "draw.toString().includes('church85Date') && draw.toString().includes('state85Date') && draw.toString().includes('fast85Date') && applyReview.toString().includes('review.church85') && applyReview.toString().includes('review.state85')",
      'approved weather visuals': "temperatureColor85('2')==='#F6D58A' && temperatureColor85('-2')==='#6FE3EE' && temperatureColor85('0')==='#C8D5E2' && temperatureColor85('')==='#C8D5E2' && draw.toString().includes('weather85') && draw.toString().includes('temperatureColor85')",
      'approved project heading font': "title.toString().includes('Playfair Display') && panel.toString().includes('Playfair Display') && draw.toString().includes('title(s,x-85,432,170,28,white)') && txt.toString().includes('Montserrat') && number.toString().includes('Georgia')",
      'approved sunrise sunset colors': "draw.toString().includes('lowY+82,36,') && draw.toString().includes('lowY+114,36,') && draw.toString().includes('#F6D58A') && draw.toString().includes('#C8D5E2') && draw.toString().includes('sunMark85')",
      'approved natural lunar phases': "['Молодик','Зростаючий серп','Перша чверть','Зростаючий Місяць','Повня','Спадний Місяць','Остання чверть','Спадний серп'].every((p,i)=>moonIndex85(p)===i) && moonIndex85('')===-1 && moonArt85.naturalWidth===64 && draw.toString().includes('moonDisc85') && draw.toString().includes('duration()')",
      'approved magnetic storm colors': "[0,3,4,5,6,7,8,9].map(k=>kpStyle85(k).color).join() === ['#32DD91','#32DD91','#F6C84B','#FFB347','#FF8A42','#FF655E','#E74646','#C644A2'].join() && !kpStyle85('').valid && !kpStyle85(10).valid && kpStyle85(0).valid && kpStyle85(4.9).color==='#F6C84B' && kpValue85.toString().includes('#C8D5E2') && kpMeter.toString().includes('st.color') && draw.toString().includes('kpValue85(k,193,lowY+88,54)')",
      'approved currency flags': "Object.values(currencyFlags85).length===2&&Object.values(currencyFlags85).every(img=>img.naturalWidth===64)&&flag.toString().includes('currencyFlags85')",
      'approved currency colors': "draw.toString().includes('#6FE3EE')&&draw.toString().includes('#FFB347')&&draw.toString().includes('#FF8585')&&draw.toString().includes('#72E5AE')&&draw.toString().includes('#AAB8CC')&&number.toString().includes('c.fillStyle=color')",
      'approved calendar icon pair': "art[4].src.startsWith('data:image/webp;base64,')&&art[9].src.startsWith('data:image/webp;base64,')&&art[4].naturalWidth===64&&art[9].naturalWidth===64",
      'verified 19 December': "calendarFor('2026-12-19').holidays==='День адвокатури'&&calendarFor('2026-12-19').church.includes('Іллі Муромця')",
      '365 distinct wishes': "new Set(Array.from({length:365},(_,i)=>wish84(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10)))).size===365",
      'moon covers 2027': "Array.from({length:365},(_,i)=>moonFor(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10))).every(Boolean)",
      '49 primary phases': "moon84.length===50&&moon84[1][0]==='2027-01-07T20:24:00Z'&&moon84.at(-1)[0]==='2027-12-27T20:12:00Z'",
      'Kyiv winter phase at 06': "moonFor('2027-01-08')==='Зростаючий серп'",
      'Kyiv summer phase at 06': "moonFor('2027-07-04')==='Спадний серп'",
      'adaptive orange outage times': "outage84.toString().includes('#FFB347')&&draw.toString().includes('powerMetrics.font')&&draw.toString().includes('powerMetrics.step')",
      'approved electricity palette': "draw.toString().includes('#6FE3EE')&&draw.toString().includes('#FFFFFF')&&draw.toString().includes('#223345')&&draw.toString().includes('#C8D5E2')&&panel.toString().includes('#FFD27A')&&panel.toString().includes('#6C86A3')&&box.toString().includes('#6C86A3')",
      'fixed height and adaptive font': "(()=>{let make=n=>Array.from({length:12},()=>({lines:Array(n).fill('08:00–09:00'),total:'01 год'}));let a=powerLayout85(make(1)),b=powerLayout85(make(2)),c=powerLayout85(make(4)),d=powerLayout85(make(8));return a.blockHeight===720&&b.blockHeight===720&&c.blockHeight===720&&a.font>b.font&&b.font>c.font&&c.font>=23&&d.blockHeight>720&&d.font===23&&[a,b,c,d].every((m,i)=>21+[1,2,4,8][i]*m.step+m.total<=m.rowHeight)})()",
      'full width power without name-day panel': "draw.toString().includes('panel(22,343,1556,mainH')&&!draw.toString().includes('Іменини (добірка)')&&draw.toString().includes('Math.floor(i/4)')",
      'approved italic wish text': "wishText85.toString().includes('italic') && wishText85.toString().includes('Georgia') && draw.toString().includes('wishText85(l,800,wishY+85+i*40,36.25,') && draw.toString().includes('#E187FF') && draw.toString().includes('italic 700 36.25px Georgia')",
      'wish font +25 percent': "draw.toString().includes('wishText85(l,800,wishY+85+i*40,36.25,')",
      'compact aligned information row': "draw.toString().includes('infoH=420')&&draw.toString().includes('infoY+213,342,207')&&draw.toString().includes('wishH=112+40*(wishLines.length-1)')"
    })
"""+anchor)
p.write_text(s,encoding='utf-8')
print('Prepared v8.4 candidate; live files unchanged; approved header included:',header.exists())



# Sapphire & Pearl: approved unified palette, applied after the existing layout patches.
# Keep approved raster header, flag artwork, weather sprites and calendar icons intact.
p=base/'index.html'
s=p.read_text(encoding='utf-8')
s=replace(s,"const white='#f4f0e7',gold='#e6c88f',cyan='#d5bd93',purple='#c6ab80';",r"""const white='#F4F1FF',gold='#FFE17A',cyan='#8AD8FF',purple='#B8A4FF';
const palette86=Object.freeze({background:'#071326',panel:'#101F3D',border:'#203659',silver:'#AAB9D0',pearl:'#F4F1FF',date:'#E7D3A2',weather:'#8AD8FF',currency:'#9CE6C2',magnetic:'#FFAB80',power:'#FFD078',horoscope:'#B8A4FF',holidays:'#F5B1CB',church:'#DDD0B4',names:'#9DE4DC',wish:'#E3B5FF',normal:'#65E5A3',attention:'#FFE17A',elevated:'#FFAA60',danger:'#FF6475',missing:'#A0AFC5'});
function sectionAccent86(t){if(t==='Відключення світла')return palette86.power;if(t==='Прогноз погоди в Охтирці')return palette86.weather;if(t==='Курс валют')return palette86.currency;if(t==='Магнітні бурі')return palette86.magnetic;if(t==='Сонце і Місяць')return palette86.date;if(t==='Церковний календар')return palette86.church;if(t==='Свята та пам’ятні дати')return palette86.holidays;if(t.startsWith('Іменини'))return palette86.names;if(t==='Побажання дня')return palette86.wish;if(t.startsWith('Гороскоп'))return palette86.horoscope;return palette86.pearl;}
""")
# Repaint only Canvas design functions; never replace embedded image payloads or API values.
for old,new in [
    ("g.addColorStop(0,'#1b2a3b');g.addColorStop(.5,'#142334');g.addColorStop(1,'#111e2b')","g.addColorStop(0,'#142746');g.addColorStop(.5,'#101F3D');g.addColorStop(1,'#0C1932')"),
    ("c.strokeStyle=(x===22&&y===343&&w===1556)?'#6C86A3':'#9f8967'","c.strokeStyle=palette86.border"),
    ("col='#586474'","col='#203659'"),
    ("g.addColorStop(0,'#304154');g.addColorStop(1,'#152332')","g.addColorStop(0,'#203659');g.addColorStop(1,'#101F3D')"),
    ("c.strokeStyle=t==='Відключення світла'?'#6C86A3':'#c8ae83'","c.strokeStyle=sectionAccent86(t)+'90'"),
    ("t==='Відключення світла'?'#FFD27A':'#f6f0e3'","sectionAccent86(t)"),
    ("color='#f6f0e3'","color='#F4F1FF'"),
    ("color='#f7f3eb'","color='#F4F1FF'"),
    ("bg.addColorStop(0,'#0b1928');bg.addColorStop(.6,'#101b2b');bg.addColorStop(1,'#101c28')","bg.addColorStop(0,'#071326');bg.addColorStop(.6,'#0B1934');bg.addColorStop(1,'#101F3D')"),
    ("number(day.toLocaleUpperCase('uk-UA'),410,283,60,'center',710)","number(day.toLocaleUpperCase('uk-UA'),410,283,60,'center',710,'#E7D3A2')"),
    ("1190,283,60,'center',710)","1190,283,60,'center',710,'#E7D3A2')"),
    ("'#c7ab8070'","'#203659'"),
    ("c.fillStyle='#223345'","c.fillStyle='#162B49'"),
    ("c.fillStyle='#FFB347';let w=c.measureText(v).width","c.fillStyle='#FFD078';let w=c.measureText(v).width"),
    ("powerMetrics.queue,'#6FE3EE'","powerMetrics.queue,'#E7D3A2'"),
    ("powerMetrics.total,'#FFFFFF'","powerMetrics.total,'#F4F1FF'"),
    ("c.globalAlpha=.035;c.drawImage(seal","c.globalAlpha=.05;c.drawImage(seal"),
    ("36.25,'#E187FF','center'","36.25,'#E3B5FF','center'"),
    ("txt('Купівля',337,883,26,'#6FE3EE'","txt('Купівля',337,883,26,'#9CE6C2'"),
    ("txt('Продаж',609,883,26,'#FFB347'","txt('Продаж',609,883,26,'#F4F1FF'"),
    ("number(out(key+'1'),300,y,43,'center',9999,'#6FE3EE');number(out(key+'2'),570,y,43,'center',9999,'#FFB347')","number(out(key+'1'),300,y,43,'center',9999,'#9CE6C2');number(out(key+'2'),570,y,43,'center',9999,'#F4F1FF')"),
    ("'#FF8585':d.startsWith('=')?'#AAB8CC':'#72E5AE'):'#AAB8CC'","'#FF6475':d.startsWith('=')?'#AAB9D0':'#65E5A3'):'#A0AFC5'"),
    ("return Number(v)>0?'#F6D58A':Number(v)<0?'#6FE3EE':'#C8D5E2'","return Number(v)>0?'#E7D3A2':Number(v)<0?'#8AD8FF':'#AAB9D0'"),
    ("return '#C8D5E2';","return '#A0AFC5';"),
    ("color:'#C8D5E2',label:'Немає даних'","color:'#A0AFC5',label:'Немає даних'"),
    ("['#32DD91','#F6C84B','#FFB347','#FF8A42','#FF655E','#E74646','#C644A2']","['#65E5A3','#FFE17A','#FFAA60','#FF965A','#FF6475','#F05A71','#D87AC8']"),
    ("c.fillStyle='#C8D5E2';c.fillText('Kp'","c.fillStyle='#AAB9D0';c.fillText('Kp'"),
    ("a:'#33415f'","a:'#203659'"),
    ("txt(s+'\\uFE0E',x,horY+86,31,white","txt(s+'\\uFE0E',x,horY+86,31,palette86.horoscope"),
    ("c.fillStyle='#162637'","c.fillStyle='#203659'"),
    ("horY+185,17,gold","horY+185,17,palette86.horoscope")
]:
    s=replace(s,old,new)
# Secondary text and warnings across the actual draw function (not data parsing).
start=s.index('function draw(showWatermark=true){')
end=s.index('const weatherIds=',start)
draw_code=s[start:end]
for old,new in {
    '#C8D5E2':'#AAB9D0','#bbc5d1':'#AAB9D0','#c5cdd6':'#AAB9D0','#bcc8df':'#AAB9D0','#c4d7ec':'#AAB9D0',
    '#e1ca89':'#FFE17A','#ffe68a':'#FFE17A','#F6D58A':'#E7D3A2',
}.items():
    draw_code=draw_code.replace(old,new)
s=s[:start]+draw_code+s[end:]
# Use the same sapphire family in the editor, without altering sizing or controls.
style_start=s.index('<style>');style_end=s.index('</style>',style_start)
css=s[style_start:style_end]
for old,new in {'#0b1128':'#071326','#f7f8ff':'#F4F1FF','#c6d1e8':'#AAB9D0','#445577':'#203659','#121c36':'#101F3D','#0a1329':'#101F3D','#46577d':'#203659','#80dfff':'#8AD8FF','#ffdf82':'#FFE17A'}.items():
    css=css.replace(old,new)
s=s[:style_start]+css+s[style_end:]
p.write_text(s,encoding='utf-8')

# The viewer is generated from this source, not edited after publication.
p=base/'site'/'review.html'
s=p.read_text(encoding='utf-8')
head_end=s.index('</style>')
head=s[:head_end]
for old,new in {'#0b1530':'#071326','#f0f4ff':'#F4F1FF','#ffe096':'#FFE17A','#19233e':'#101F3D','#ffdc83':'#FFE17A','#c8a34e':'#FFD078','#193759':'#203659','#69c7df':'#8AD8FF','#bac8df':'#AAB9D0'}.items():
    head=head.replace(old,new)
p.write_text(head+s[head_end:],encoding='utf-8')

# Update palette-specific expectations only. All source, geometry, date and safety tests remain.
p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
test_colors={
 'approved weather visuals':{'#F6D58A':'#E7D3A2','#6FE3EE':'#8AD8FF',"temperatureColor85('0')==='#C8D5E2'":"temperatureColor85('0')==='#AAB9D0'","temperatureColor85('')==='#C8D5E2'":"temperatureColor85('')==='#A0AFC5'"},
 'approved sunrise sunset colors':{'#F6D58A':'#E7D3A2','#C8D5E2':'#AAB9D0'},
 'approved magnetic storm colors':{'#32DD91':'#65E5A3','#F6C84B':'#FFE17A','#FFB347':'#FFAA60','#FF8A42':'#FF965A','#FF655E':'#FF6475','#E74646':'#F05A71','#C644A2':'#D87AC8','#C8D5E2':'#AAB9D0'},
 'approved currency colors':{'#6FE3EE':'#9CE6C2','#FFB347':'#F4F1FF','#FF8585':'#FF6475','#72E5AE':'#65E5A3','#AAB8CC':'#AAB9D0'},
 'adaptive orange outage times':{'#FFB347':'#FFD078'},
 'approved electricity palette':{'#6FE3EE':'#E7D3A2','#FFFFFF':'#F4F1FF','#223345':'#162B49','#C8D5E2':'#AAB9D0',"panel.toString().includes('#FFD27A')":"sectionAccent86('Відключення світла')==='#FFD078'","panel.toString().includes('#6C86A3')":"panel.toString().includes('sectionAccent86')","box.toString().includes('#6C86A3')":"box.toString().includes('palette86.border')"},
 'approved italic wish text':{'#E187FF':'#E3B5FF'}
}
lines=s.splitlines(keepends=True)
for name,mapping in test_colors.items():
    found=[i for i,line in enumerate(lines) if "'"+name+"':" in line]
    assert len(found)==1, 'Missing palette test '+name
    i=found[0]
    for old,new in mapping.items():
        assert old in lines[i], (name,old)
        lines[i]=lines[i].replace(old,new)
s=''.join(lines)
s=replace(s,"    for name,expr in tests.items():",r"""    tests.update({
      'Sapphire Pearl section accents': "['Відключення світла','Прогноз погоди в Охтирці','Курс валют','Магнітні бурі','Сонце і Місяць','Церковний календар','Свята та пам’ятні дати','Іменини','Побажання дня','Гороскоп на сьогодні · розважальна рубрика'].map(sectionAccent86).join() === ['#FFD078','#8AD8FF','#9CE6C2','#FFAB80','#E7D3A2','#DDD0B4','#F5B1CB','#9DE4DC','#E3B5FF','#B8A4FF'].join()",
      'Sapphire Pearl background and readable text': "palette86.background==='#071326' && palette86.panel==='#101F3D' && white==='#F4F1FF' && draw.toString().includes('#071326') && box.toString().includes('#101F3D')",
      'Sapphire Pearl missing and alert states': "kpStyle85('').color==='#A0AFC5' && kpStyle85(3).color==='#65E5A3' && kpStyle85(4).color==='#FFE17A' && kpStyle85(5).color==='#FFAA60' && kpStyle85(7).color==='#FF6475'"
    })
    for name,expr in tests.items():""")
p.write_text(s,encoding='utf-8')
print('Sapphire & Pearl palette applied; source verification and publication gates unchanged.')



# Zodiac figure artwork from the latest saved 12-sign design (21 Dec).
# The advice remains dynamic; only the fixed sign images are cropped from the reference.
p=base/'index.html'
s=p.read_text(encoding='utf-8')
zodiac_encoded='UklGRjARAABXRUJQVlA4ICQRAACwXACdASocAj0AP3mcvV21qqYku/mPCrAvCWwAwUy6ypLzG+S/8fw183Yj8v7iBmHAvOWX9WM3fDr7nRRz0ia1kZM88ZaDlyTb9NWODPi6LCdsO6M0UxNO2ZI3mcPgZSLEy2nUUchxhdFxkOjQy99OK8BJfGec59WLWGIhchWJtWCAmPyP/Ay4rCijsoedd+w41jK2ysJIvrcRnqAq5Huok2TxMHi9UttPMqns5V1cY6HudcDXe6IZqS0lW8iMa8V33EyZsGP61bmvxMPicww0vOpBox07WXFRUYrHeNda+DTaXy6Gsrvs+uTHwiINmx41oT7QmPC6k1A3D59cCoPqqelKgPibSmNjJWcESxqKdQMKRA9RINEb1SYn+jsX1Aj24dBCQferjeoHbJECOWPsRpXf1W2nQZVHTbQP41mglbB+Vm6t1IVlQoilBihsnY7FlaUY63W6CCj7t23JTmQ09U77jC0lKXhcoULotP6IHFdbWNk7VeXBCvlDIw7ZGiYBIFezvd2/mRZdEXkMFei5po7UHjCWew0wTU5T7K9kHBwLCBlzed64NUEjNjKN2PjZJuLL59NAaOPhSQJ+FWya47ByFOa6oxFyLQbkyVtd/GJfQb4mBK4aIH45qHpOtdPA5QW1Oi9fY0v21AlXZJdIizpI9QyZZH6oQwIG/psbYKRhNbthcDKQ6Ff5EZSatr9ww3b1MMI0dJfdN3xZ3OBUK2jgaEAPSP8O1RYz4F7gZC5Hu5yXf8fnjVVvLeFoxXzQyyKz9xZ9zcWGNiMtNrREDp1oI5i+8AW+raw++m+kJzXyDik6g05TVtsa9gTCDyCAVU+03O4rP1dDuPfkFykTUoriOIYnK2Ie9dQD4KCXyRrRIbVlabZchZN/awUtfXVKqU/o/FXLT0HUDp98JAR/fbBnhqaQM8Xit2N34JtL5wPpmSyLiimL480crZBQH0YcBbUdXIP+2EAkxz/ROxuxO8EOwPH08fiTFDdUUAAA/sSIVWrLoTopnHdjzckbOyyT8pA/ke5WEpTH7T/YZz/pc43J3EZgiBuHf73OpBJx+bk/MBO/i6/kndYA7l7iQk+MNPyuK4CQFRWRtoMGLziiI/haK8I2HrLNOpbXGQPYHFbJndUQtU/s0jVN/077brA8dR5B6e+HJeZ7gN/jHCzgoatTQvgJDdg15w9c6Ip3ycwU/thqXLPhiafcOmxkpG5gkTvGnlm7QcUMQEJ7PaJi8RptF71nYlGen5I4aIkwtbPjvb14+EtwWTWFqnSD879onlle525USHFfPKObD4s0No1ELLX6xmBpBMH/ntOJ3gZKlHiIrzrX0atOOAYmdE6OBRK0/1jQvl6ojnVWhC35EaDNYNus0mA/NcC06u93lLibH0YtQhgP0TB1voS/b3DhmGzlzuno34OhtZhxVRBBGmHbNr0TmVMFC9jQYKGxyHSo/B3OBlD441dUZ3Kj5LjB/WvJzThpA6ICR29hRH4WrSNQ/wNsWa4WZDHDzWQWSkhEg4yJQB/tqaUE2DdQxGh8gYkB8hTj/LUVpTfs5IEfVukObweCKrX0tZT2FFRlC8hYiWz3uojS7WddzipmW/bxe/OmPomN/hL8j5x9FN/1JB7oJKRBA2clWyAVYwN+hhDLRB6NN2++N48Me9u/6OFgk8xSa+F1zJhQuYdUasiFKP22oniUVnywceyyConNvOmQQfKyktcY4yAVL2fvsb4XzQ9urhITieYL5AK/NyEo0fVCVeLss5sp/MpBTOICdSzgQGwikCAW7JPUgnmcvHNKFbadwZ++VM8CwOqZELKW8UaL5+LGWQfofX0AwZ5J7Y3j1sqhvqUnSXRm27dPyzHVmu/GuIuARapYxcjtiUVqkveH2KcdvNl7CyQnxk70Tj0og18z+N58S3zc3fiTwr40UTmk7An8z12pU4tutXJymDTcIBDrfTEb3RKL+6AMN4NT2zBFITEL7QgmEAxd29TYnntLpVYwp9bDCuqOs5KshvrMTzDiDewYWtdqF5gxPr18/nLPB1s+bzbEhnBrI9nogmGafeVQF/LJ20JHH/Fxq2W7ou4kqBsn2dWj/El7l1xSpNC0BlHfWwuso9+i6lNINXmkCgQy4Qq6Z4nynXCw/1IbNjor8DgAig5F4IceLV7pTXppsYL8cZeNb6rF8NmpPrQUuGRxHUJ6UNbXooye8DDynOtLpYzxDtmX9h+f6eC+jYydCT+cyXgUrfagCUVn3jfEGRS46m/c4nGA6JONTLbDjJ7rWtMVUNxLKLjumZazHfSaf2NfcHDhzBl0r0Y63C6D4LPrVYTf5ZhaV2NdWYngSvIx73KwmvwyI6XF0PfrXHVq63GnS1EapiSAqyYHWQD/9mT/UPgLqbCoBFDXspfK8vRa6J5cj103WOd1va4K3XduYj9B5cPJocrp6szPaGYv/kjObnthIRYXJFzwJeImJGxe8/Pfkkb/1hniQj6WdQVfeNvWEdarqNe34jrNxoJ0n6FAAbF4e1izYlaSfSUIUCHgWQPMPySqKuMcbSJU9xQ1Pyvd5Wia8EvkzZvKJtFXMA209odSPZ76q+iaHOnZKSoL+c1YQETRLw+ojTHHgNcnry3pTLJx45Zus4D9PmD03qLjoYlevhvFv+e4KmuNviaJlYWrjdrAT/Dp141KHeZKkWoL4o1pJNRREHWcJRwXT+4JoS7B7QA3qRQVtIiqoiFf8+uOaz6c3V8pHJ8FEDLl5fAWXoQhi5VohLONn44W/pdbmNgyWBFO9fmh7N/kZzYr0FEQ9jZHFGzOJcOMNzDswC2HH0SCRf52NDF9TWda/guX1htcK66+akEaoZ3k1PCi7SBcZXfgXf9ImWjsGqDLjt2ujyeAEcLHks4dH+m/nWMVYC4VCovgoFMOwQ4EzxkwfWBO6bRc7mCE9PRKGichs+uyYICXoXD+mC2lBL9c42kl3ttLt15t05v2qpb5vnpn700icYufJEcZ25y0G1hBdAMoukS5/HTKrwg6eKq4d5L8pXYxrVeds9a5Np478PB0Qmo+yva5zoy5Ssm6htn5avKS9EfNYetZcv97GxoBlMhmrRzQ4gG2IWgZX+vYQPiIZem4afoxOh/tjHz6JyirZXj6liGSJNU8kHDQblpOjbm32tr3qAUEWiWOMZDyfkeOrFLpjkOOp5wDzKmzDNTcSx4CaLuT7iiEBvDQUsisATRIIlPJxB8O2Kb01NQRl9d5wJhKdAXATBqaguBg33N+t1tAVGXo3Au+Hu3NVsLC3eb5BIgbq0aM0Qu4es3h7IHCyL4hl81VuW+KBb1F8pFIp1R12i8YoWrCl3qqc7dVwasVOjsDInzJC51RLMStQgPT+/2sQHVBK9z7Y5TbwxJHvk1xT7+bqtZJGLWOzxulzSbTiUbEBS0lJ9gQMhPgnrI9QByi3cNm0Hv7vGcfjMxX02kDZp17kLSfOUMs9Q1tiLPD4OvH7MEIBhgOw8pZJVepNqc1BdwEPOj/LQ9SMuQ8ypLXHOXhaugNqwH0iA5aVnNhd/93V6c4SYqeLvrL1vvzp88IqlH4PokvFSyXqAk6cReODlHwsq5nO4GbZstufMi1p4fGSK/kjuPOxPZrHar4Q38zkS7gYZKV4oaR53ZOICtw0ZAmCC7F6KomIkSXkNw3O/niQGpVMuLYDsCpqw7qFgiOyfeNzkI4VjWGdCZW9bA3cC1/Dr1S+Sd2ppXB+j6w178tE/d7bq5uC99RJxye496YLhF5AxI10Bpkx9mhOwJZnaAf1eZFBR+FJ2PiS5KowwFlXf+owDprMAMqKfL8aYrjpBOGQjvg9Gi8mMGLEOeJzKyJqItSBdBBasAjymNO/YssXyfOdg7I1nK2P4tZpFa/Pg3G4DzQbVWRltJhddcSqkNVXtfuFkOD9CjyE7iFs8acsZVs/gxdeHJUwAmrhdVsfSfhZNCrUjCutYrGhwffj1eWZwEwkVbgCJs4ValBMDlQHuyDuK9JjPVe+U4DD5WXhfjJSMMos1nzRpUj6PMiCyk3TYeZodkJ14e/kugYnIGZ8M8Ult8s8Ax6WvGgR4x9CGMJhWR0n4KnRX//FoNe/eLnshu9TZXDWnXV9YwtP2wfpCbvOXOgdnmcP/pjok+wnQofOWj6TemU8cfMqWA5bI/QexOM2kB8ST1TA4G6QBajXBH1xjf7okJiFFyo8WVYUvF2ZG3fwgBjrmjBN4CNvX3KRtZ1I75w3MQ8eiKQihAWQYx5RN+IhOZQEGJyAgcA6rFMO81n0yDoaY1KFegooTW0kO+pziXxzLkOo+5hY4YAStaZo0ZIsbCMtogaaoVVlmmX3Vt/Eln5H8U+RkyDoj3bxqLyZ+MArJM/dMNxIXnqWKmn1+n425RLJ+kc8u2fPtwf8LVuyV4JQeAwjgJSjM0KtU0LpFf/Af1/BZVP32E547rfNQut28J4PlAtKlsnng1rJq21ntiOkBScWRSYAVWAqm+RP+4CNbt/9Jtz/jyHCYCWVYfojn/PHM5Eo9xcZsOXQxJD8kua5Drtu77rCq2VFMbNVC/Stssp/ieyQh8QtQ3QY6dajQysb8IZ67fwgUlJiF62d7mafiLr0JoK+QjeWP4QUO86HJ3xG81FEmXFPPTcAQ40gErqgsHYTtyxQ15S7Zk4Y6gerTrumu23Molo5ziR8fGx0wXZuflp2WVcOuim3hK+F7mC3MpdiNR54+eYFvlWKk7j1fNaCHErIhGiM8hg5B4R9SlmtMG26sDkk4kAabbYDFZrmxYhkkFIZXp+5PyMHoxwR/e8obi+rwTxvTXmeQTLIUxuq11Utt1QG8iB1AoAVtqjJtUks9UqDlQVsU4mhp+mu+C53toW32m/Aa+hr4bXvfFps8xWO/FXt3YwH1+uwrC5EXGCXepQSvsZzdnUpNI6MwIFkMghE5iQJqQk+lxcGtjp7RHKVQ3imfDSLQ9msDaKuC1ntFjzEPrV0Z2HUyJD319XFMsT9YDnYIpGSs0ZJLvcZOm1ohd7sshgSNuKGGC7vNuDDoAgPzP3PCHCjNV+S2Iouh28WsAU9EfFBkujOuHG8FirYTtApmazfdoMyPsnUdW3rMxOX8Q41oimT8XxaYqwvbjMx3kb9z/K0UwLBI/iBQvVvgPnD7z24FrsioAI8WucHPywhxsR147CkHcsuk+Pl5gSNjPkeSH6X12k+Yc1JT0cI9noTzZBtaV0v7QgnXcjKYP1YTvF4WR5hsPNSxoH52+ytlXxsD4VVR9RvdjgABZkPlKjyPcsxHBwkMolesXcLdxphEHsC8ElLW6n0G0HPphYtLGwhIpgz/gKtbOigei5/x0rQX/0umsqvV7RdIpElwDNBjzwOBrlOuuh/yH/Yw5NI0kRwfZQVJKqO0U6GuYyPwhMmcdXpOtPBUzF86mHEJ8o7DumDl7JDlkiqpXg4LQMMtXq69RhdRTwu+/tcZ5lu0J4fKW635d7VfY2HxJ6xFVwj5lVVeiQK40gZ8Ria2Rc+0bU4pr84Zzl3zLeABfkKSDd4R66NmWRFtCsfbqWpeQdzTinQc+bbfmKXGL9p9seMTuBdqhDJe7vFaglotc2/Nfc1oGOx8y7JK8c2WZi+OCngnytkp534bWERgwTot3p2Wtcd4bbnrfYEZ/OcKme+BBaQgrxH3+Rqk/1KialfmL4z64hbWw7W+gGcp+HwkVoqb/qX7GTZiR+Xs6jBIsXpfwanks3cmfn3i5aqLgiEkfTQRT4witllCg/QUA2siAVNhmGpf+WA4AscCbAGGx589ocbwl8avLVty9zxMercDYVZMT8hLn+RIBNcclUTPNPlBizqgnVDO2NAEYCVt/MngD30yC3XgHmHGAAAA=='
zodiac_raw=base64.b64decode(zodiac_encoded,validate=True)
assert hashlib.sha256(zodiac_raw).hexdigest()=='dc4f56b904ccbb5651ba9b25c67f9125244258740ed19e36f384c9843190d0c1', 'Zodiac artwork integrity failed'
zodiac_js="const zodiacArt86=new Image();zodiacArt86.src='data:image/webp;base64,"+zodiac_encoded+"';"
s=replace(s,art_anchor,art_anchor+zodiac_js)
zodiac_draw=r"""
function zodiacFigure86(i,x,y){
    c.save();
    rect(x-41,y,82,111,7);c.clip();
    if(zodiacArt86.complete&&zodiacArt86.naturalWidth===540&&zodiacArt86.naturalHeight===61){
        c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
        c.drawImage(zodiacArt86,i*45,0,45,61,x-41,y,82,111);
    }else{
        txt(signs[i]+'\uFE0E',x,y+55,48,palette86.horoscope,'center',400);
    }
    c.restore();
}
"""
s=replace(s,'function horoscopeIcon(raw,x,y){',zodiac_draw+'function horoscopeIcon(raw,x,y){')
assert s.count('weatherSprite85.decode()')==2
s=s.replace('weatherSprite85.decode()','weatherSprite85.decode(),zodiacArt86.decode()')
for old,new in [
    ('C.height=horY+269','C.height=horY+373'),
    ('panel(22,horY,1556,201,cyan','panel(22,horY,1556,305,cyan'),
    ("if(i)line(x-64,horY+69,x-64,horY+186);txt(s+'\\uFE0E',x,horY+86,31,palette86.horoscope,'center',400);txt(names[i],x,horY+117,20,white,'center',700,122);horoscopeIcon((h[i]||'').trim(),x,horY+153);c.fillStyle='#203659';c.fillRect(x-60,horY+176,120,19);txt(actions[(h[i]||'').trim()]||'—',x,horY+185,17,palette86.horoscope,'center',700,121)",
     "c.save();rect(x-60,horY+62,120,237,10);c.fillStyle='#0B1934';c.fill();c.strokeStyle='#203659';c.lineWidth=1.5;c.stroke();c.restore();txt(s+'\\uFE0E',x,horY+79,29,palette86.horoscope,'center',400);zodiacFigure86(i,x,horY+97);txt(names[i],x,horY+224,20,white,'center',700,116);horoscopeIcon((h[i]||'').trim(),x,horY+259);txt(actions[(h[i]||'').trim()]||'—',x,horY+288,17,palette86.horoscope,'center',700,116)"),
    ('horY+223,21','horY+327,21'),
    ('horY+252,19','horY+356,19')
]:
    s=replace(s,old,new)
p.write_text(s,encoding='utf-8')
p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"    for name,expr in tests.items():",r"""    tests.update({
      '12 zodiac figure tiles decoded': "zodiacArt86.complete && zodiacArt86.naturalWidth===540 && zodiacArt86.naturalHeight===61 && signs.length===12 && draw.toString().includes('zodiacFigure86(i,x,horY+97)')",
      'dynamic horoscope and safe layout retained': "draw.toString().includes('horoscopeIcon((h[i]') && draw.toString().includes('horY+373') && draw.toString().includes('1556,305,cyan')"
    })
    for name,expr in tests.items():""")
p.write_text(s,encoding='utf-8')
print('Added twelve zodiac artwork tiles; daily advice remains dynamic.')


# Calendar row: 15% smaller base height, independent font fitting for each panel.
# Preserve equal-height cards, all text, and every source-verification condition.
p=base/'index.html'
s=p.read_text(encoding='utf-8')
calendar_fit86=r"""
function calendarFit86(primary,secondary,isChurch){
    const base=140,top=isChurch?88:70,bottom=8;
    let result;
    for(let size=32;size>=20;size--){
        const secondarySize=Math.max(18,Math.round(size*26/32));
        const lines=fullLines(primary,720,size);
        const subLines=secondary?fullLines(secondary,720,secondarySize):[];
        const step=Math.ceil(size*1.16),subStep=Math.ceil(secondarySize*1.16);
        const gap=subLines.length?2:0;
        const needed=top+lines.length*step+gap+subLines.length*subStep+bottom;
        result={size,secondarySize,lines,subLines,step,subStep,top,gap,needed,height:Math.max(base,needed)};
        if(needed<=base)break;
    }
    return result;
}
"""
s=replace(s,'function draw(showWatermark=true){',calendar_fit86+'function draw(showWatermark=true){')
s=replace(s,'let calH=Math.max(165,120+church.length*37+fast.length*31,104+holiday.length*37)',"let churchFit=calendarFit86(church.join(' '),fast.join(' '),true),holidayFit=calendarFit86(holiday.join(' '),'',false),calH=Math.max(churchFit.height,holidayFit.height)")
s=replace(s,"405,calY+82,22,'#FFE17A'","405,calY+75,18,'#FFE17A'")
s=replace(s,"church.forEach((l,i)=>txt(l,405,calY+116+i*37,32,white,'center',700,720))","churchFit.lines.forEach((l,i)=>txt(l,405,calY+churchFit.top+(i+.5)*churchFit.step,churchFit.size,white,'center',700,720))")
s=replace(s,"fast.forEach((l,i)=>txt(l,405,calY+122+church.length*37+i*31,26,white,'center',700,720))","churchFit.subLines.forEach((l,i)=>txt(l,405,calY+churchFit.top+churchFit.lines.length*churchFit.step+churchFit.gap+(i+.5)*churchFit.subStep,churchFit.secondarySize,white,'center',700,720))")
s=replace(s,"holiday.forEach((l,i)=>txt(l,1190,calY+110+i*37,32,white,'center',700,720))","holidayFit.lines.forEach((l,i)=>txt(l,1190,calY+holidayFit.top+(i+.5)*holidayFit.step,holidayFit.size,white,'center',700,720))")
p.write_text(s,encoding='utf-8')

p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"    for name,expr in tests.items():",r"""    tests.update({
      'calendar independent adaptive typography and 15 percent base reduction': "(()=>{let a=calendarFit86('Різдво Христове','',false),b=calendarFit86('Святителя Петра','Різдвяний піст',true),long='Пам’ять святителя та преподобного '.repeat(40).trim(),d=calendarFit86(long,'Різдвяний піст',true),e=calendarFit86(long,'',false);return a.height===140&&a.size===32&&b.height>=140&&d.height>140&&d.size===20&&e.height>140&&e.size===20&&[a,b,d,e].every(m=>m.needed<=m.height&&m.size>=20&&m.secondarySize>=18)&&d.lines.join(' ')===long&&e.lines.join(' ')===long&&calendarFit86('Різдво Христове','',false).size===a.size})()",
      'calendar panels share height but not text sizing': "draw.toString().includes('Math.max(churchFit.height,holidayFit.height)')&&draw.toString().includes('churchFit.size,white')&&draw.toString().includes('holidayFit.size,white')"
    })
    for name,expr in tests.items():""")
p.write_text(s,encoding='utf-8')
print('Calendar minimum 140px; independent body font fitting and safe overflow expansion.')


# Approved sculptural zodiac style 6 + inspiration library style 5.
# All 36 messages are paired with cropped original art; 12 signs in one row.
# Preserve the existing 305px height, 1556px width and all other panels.
p=base/'index.html'
s=p.read_text(encoding='utf-8')
inspiration_assets87=json.loads((ROOT/'v84'/'inspiration_assets.json').read_text(encoding='utf-8'))
for key,digest in {
    'scenes':'93dc10c2f45687a728cbb4269d436af00967182a4a164107cc3f969a1d6b2a1b',
    'signs':'311ef05d0d593de0d61ea141ac1dd82fba7b086ee1927ea718a0322c6c61dae6'
}.items():
    raw=base64.b64decode(inspiration_assets87[key],validate=True)
    assert hashlib.sha256(raw).hexdigest()==digest, 'Approved horoscope artwork integrity failed: '+key
    assert raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'
inspiration_messages87=[
    'Відкрийте серце для тепла.','Почуття потребують уваги.','Дім і рідні — ваша сила.','Зробіть крок назустріч.','Щирість зближує серця.','Подаруйте близьким тепло.',
    'Перед вами нові можливості.','Помічайте маленькі дива.','Попереду світла смуга.','Рішення ближче, ніж здається.','Дозвольте собі мріяти.','Сьогодні — новий початок.',
    'Цінуйте плоди своєї праці.','Не пропустіть можливість.','Терпіння приносить плоди.','Зміцнюйте те, що маєте.','Зважуйте свої витрати.','Бережіть набуте.',
    'Крок за кроком до мети.','Сміливо рухайтеся вперед.','Не втрачайте напрямку.','Підніміться над сумнівами.','Вірте у власні сили.','Нова ідея може надихнути.',
    'Знайдіть спокій у собі.','Відпустіть зайві турботи.','Насолодіться миттю спокою.','Прислухайтеся до себе.','Зберігайте рівновагу.','Дбайте про свої сили.',
    'Світло починається з надії.','Цінуйте затишок дому.','Відкривайте нові знання.','Розширюйте свої обрії.','Не бійтеся мріяти сміливо.','Зміни починаються з кроку.'
]
assert len(inspiration_messages87)==36 and len(set(inspiration_messages87))==36
inspiration_js87="const inspirationScenes87=new Image(),inspirationSigns87=new Image();inspirationScenes87.src='data:image/webp;base64,"+inspiration_assets87['scenes']+"';inspirationSigns87.src='data:image/webp;base64,"+inspiration_assets87['signs']+"';\nconst inspiration87=Object.freeze("+json.dumps(inspiration_messages87,ensure_ascii=False)+");\n"
s=replace(s,art_anchor,art_anchor+inspiration_js87)
inspiration_draw87=r"""
function inspirationForDate87(date){
    const t=Date.parse(date+'T00:00:00Z');
    const day=Number.isFinite(t)?Math.floor(t/86400000):0;
    const k=((day%36)+36)%36;
    // Across three days use all 36 images; each sign gets every message over 36 days.
    // Coprime permutation mixes themes without repeating within the same edition.
    return Array.from({length:12},(_,i)=>(((k%3)*12+(i+Math.floor(k/3))%12)*13+7)%36);
}
function inspirationFont87(size){return 'italic 700 '+size+'px "Playfair Display", Georgia, serif'}
function inspirationFit87(v,width=110,height=58,max=20,min=14){
    c.save();let result;
    for(let size=max;size>=min;size--){
        const font=inspirationFont87(size);
        c.font=font;
        const lines=fullLines(v,width,size,font),step=Math.ceil(size*1.12);
        const wide=Math.max(0,...lines.map(l=>c.measureText(l).width));
        result={font,size,lines,step,height:lines.length*step,wide};
        if(result.height<=height&&wide<=width)break;
    }
    c.restore();return result;
}
function inspirationText87(v,x,y,w,h,max,min){
    const m=inspirationFit87(v,w,h,max,min);
    c.save();c.font=m.font;c.textAlign='center';c.textBaseline='middle';c.fillStyle=white;
    const scale=Math.min(1,h/Math.max(1,m.height),w/Math.max(1,m.wide));
    c.translate(x,y+h/2);c.scale(scale,scale);
    m.lines.forEach((l,i)=>c.fillText(l,0,(i+.5)*m.step-m.height/2));
    c.restore();
}
function inspirationTile87(img,idx,sw,sh,x,y,w,h){
    if(!img.complete||!img.naturalWidth)return false;
    c.save();rect(x,y,w,h,6);c.clip();c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
    c.drawImage(img,(idx%6)*sw,Math.floor(idx/6)*sh,sw,sh,x,y,w,h);c.restore();return true;
}
function inspirationCard87(i,x,y,id){
    c.save();rect(x-60,y+62,120,237,10);c.fillStyle='#0B1934';c.fill();c.strokeStyle='#203659';c.lineWidth=1.5;c.stroke();c.restore();
    txt(signs[i]+'\uFE0E',x,y+76,25,['#FFD078','#9CE6C2','#8AD8FF','#8AD8FF','#FFD078','#9CE6C2','#B8A4FF','#E3B5FF','#FFD078','#9CE6C2','#8AD8FF','#B8A4FF'][i],'center',400);
    if(!inspirationTile87(inspirationSigns87,i,36,36,x-36,y+88,72,72))zodiacFigure86(i,x,y+89);
    inspirationText87(names[i],x,y+160,112,20,21,13);
    inspirationTile87(inspirationScenes87,id,36,25,x-52,y+183,104,58);
    inspirationText87(inspiration87[id],x,y+242,110,53,20,14);
}
"""
s=replace(s,'function horoscopeIcon(raw,x,y){',inspiration_draw87+'function horoscopeIcon(raw,x,y){')
assert s.count('zodiacArt86.decode()')==2
s=s.replace('zodiacArt86.decode()','zodiacArt86.decode(),inspirationScenes87.decode(),inspirationSigns87.decode()')
s=replace(s,"$('horoscope').value=horoscopeThemes(seed).join(', ')","$('horoscope').value=inspirationForDate87(val('date')).map(i=>inspiration87[i]).join(' | ')")
s=replace(s,'12 тем через кому<input id="horoscope">','12 послань дня (автоматично)<input id="horoscope" readonly>')
s=replace(s,"panel(22,horY,1556,305,cyan,'Гороскоп на сьогодні · розважальна рубрика',7);let h=val('horoscope').split(',');","panel(22,horY,1556,305,cyan,'Гороскоп • Натхнення дня · розважальна рубрика',7);let h=inspirationForDate87(val('date'));")
s=replace(s,"c.save();rect(x-60,horY+62,120,237,10);c.fillStyle='#0B1934';c.fill();c.strokeStyle='#203659';c.lineWidth=1.5;c.stroke();c.restore();txt(s+'\\uFE0E',x,horY+79,29,palette86.horoscope,'center',400);zodiacFigure86(i,x,horY+97);txt(names[i],x,horY+224,20,white,'center',700,116);horoscopeIcon((h[i]||'').trim(),x,horY+259);txt(actions[(h[i]||'').trim()]||'—',x,horY+288,17,palette86.horoscope,'center',700,116)","inspirationCard87(i,x,horY,h[i])")
p.write_text(s,encoding='utf-8')

p=base/'test_preview.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"zodiacArt86.complete && zodiacArt86.naturalWidth===540 && zodiacArt86.naturalHeight===61 && signs.length===12 && draw.toString().includes('zodiacFigure86(i,x,horY+97)')","inspirationSigns87.complete && inspirationSigns87.naturalWidth===216 && inspirationSigns87.naturalHeight===72 && signs.length===12 && draw.toString().includes('inspirationCard87(i,x,horY,h[i])')")
s=replace(s,"draw.toString().includes('horoscopeIcon((h[i]') && draw.toString().includes('horY+373') && draw.toString().includes('1556,305,cyan')","draw.toString().includes('inspirationForDate87') && draw.toString().includes('horY+373') && draw.toString().includes('1556,305,cyan')")
s=replace(s,"    for name,expr in tests.items():",r"""    tests.update({
      '36 inspiration artworks decoded': "inspirationScenes87.complete && inspirationScenes87.naturalWidth===216 && inspirationScenes87.naturalHeight===150 && inspiration87.length===36 && new Set(inspiration87).size===36",
      'inspiration same day stable, all signs distinct, 36 day rotation': "(()=>{let d=i=>new Date(Date.UTC(2026,11,23+i)).toISOString().slice(0,10),a=Array.from({length:36},(_,i)=>inspirationForDate87(d(i)));return a.every(v=>v.length===12&&new Set(v).size===12&&v.every(x=>Number.isInteger(x)&&x>=0&&x<36))&&new Set(a.slice(0,3).flat()).size===36&&Array.from({length:12},(_,i)=>new Set(a.map(v=>v[i])).size===36).every(Boolean)&&JSON.stringify(a[0])===JSON.stringify(inspirationForDate87(d(0)))})()",
      'inspiration text font and independent fit': "inspirationFont87(18).includes('italic 700 18px')&&inspirationFont87(18).includes('Playfair Display')&&inspiration87.every(v=>{let m=inspirationFit87(v,110,53,20,14);return m.lines.join(' ')===v&&m.size>=14&&m.height<=53&&m.wide<=110})",
      'inspiration card coordinates within fixed height': "inspirationCard87.toString().includes('y+242,110,53')&&inspirationCard87.toString().includes('y+183,104,58')&&draw.toString().includes('1556,305,cyan')"
    })
    for name,expr in tests.items():""")
p.write_text(s,encoding='utf-8')
print('Approved horoscope: sculptural signs, 36 original paired miniatures, Playfair Display Bold Italic, fixed 305px.')


# Distinguish build health from confirmed outage data. Keep verification gates unchanged.
p=base/'lapka.py'
s=p.read_text(encoding='utf-8')
s+='''
SAFE_FAILURES=frozenset(('emergency or unknown mode','incomplete or duplicate queues','interval duration mismatch','intervals do not match hourly slots','invalid or overlapping intervals','invalid slots','invalid time','missing GitHub secret','mode conflict','operator not confirmed','queue duration mismatch','schedule date mismatch','source update time not confirmed','unexpected operator'))
def safe_failure(e):
    return str(e) if type(e) is ValueError and str(e) in SAFE_FAILURES else type(e).__name__
'''
p.write_text(s,encoding='utf-8')
for filename,old,new in [
    ('check_update.py',"print('POWER CHECK UNAVAILABLE:',type(e).__name__)","print('POWER CHECK UNAVAILABLE:',safe_failure(e))"),
    ('render.py',"print('Lapka unavailable or rejected:',type(e).__name__)","print('Lapka unavailable or rejected:',safe_failure(e))")
]:
    p=base/filename
    s=p.read_text(encoding='utf-8')
    s=replace(s,'from lapka import fetch','from lapka import fetch,safe_failure')
    s=replace(s,old,new)
    if filename=='render.py':
        s=replace(s,"str(e) if isinstance(e,ValueError) and type(e) is ValueError else type(e).__name__","safe_failure(e)")
    p.write_text(s,encoding='utf-8')
p=base/'health.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"'checkedAt':now.isoformat()","'powerVerified':sys.argv[1]=='true' and meta.get('date')==now.date().isoformat() and meta.get('powerVerified') is True and meta.get('reviewOnly') is False,'checkedAt':now.isoformat()")
p.write_text(s,encoding='utf-8')
p=base/'test_lapka.py'
s=p.read_text(encoding='utf-8')
s+='''
from lapka import safe_failure,SAFE_FAILURES
assert all(safe_failure(ValueError(x))==x for x in SAFE_FAILURES)
assert safe_failure(ValueError('secret unexpected'))=='ValueError'
assert safe_failure(KeyError('secret unexpected'))=='KeyError'
print('PASS safe outage diagnostic')
'''
p.write_text(s,encoding='utf-8')
print('Power diagnostics added; source validation and viewer gates unchanged.')

# Approved 24 December 2026 editorial design + official NOAA 3-day text fallback; no weakened gates.
from editorial88.prepare import apply_editorial88
apply_editorial88(base)

# Verified official operator news + Lapka + operator Telegram; no protected API.
import shutil
shutil.copytree(ROOT/'v84'/'power_sources',base/'power_sources',dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__'))
for filename in ('check_update.py','render.py'):
    p=base/filename
    s=p.read_text(encoding='utf-8')
    s=replace(s,'from lapka import fetch,safe_failure',
        'from lapka import fetch as lapka_fetch,safe_failure\nfrom power_sources.live import fetch_multi\ndef fetch(): return fetch_multi(lapka_fetch)')
    if filename=='render.py':
        s=replace(s,"print('Lapka validated: 12/12')","print('Validated outage schedule: 12/12')")
        s=replace(s,"print('Lapka unavailable or rejected:',safe_failure(e))","print('Power unavailable or rejected:',safe_failure(e))")
        s=replace(s,"'retrievedAt':power['retrievedAt']","'retrievedAt':power['retrievedAt'],'channels':power.get('channels',[]),'sourceUrl':power.get('sourceUrl'),'postedAt':power.get('postedAt')")
    else:
        s=replace(s,"{k:data[k] for k in ('date','mode','rows','totalMinutes')}","{**{k:data[k] for k in ('date','mode','rows','totalMinutes')},'source':data.get('source')}")
    p.write_text(s,encoding='utf-8')
p=base/'index.html'
s=p.read_text(encoding='utf-8')
s=replace(s,'Лапка Світла / Сумиобленерго • ', 'Сумиобленерго • перевірка ')
p.write_text(s,encoding='utf-8')
p=base/'viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"'powerCheckedAt':diagnostics.get('power',{}).get('retrievedAt',dt.isoformat())",
    "'powerCheckedAt':diagnostics.get('power',{}).get('retrievedAt',dt.isoformat()),'powerSource':diagnostics.get('power',{}).get('source') if full else None,'powerChannels':diagnostics.get('power',{}).get('channels',[]) if full else [],'powerSourceUrl':diagnostics.get('power',{}).get('sourceUrl') if full else None,'powerPublishedAt':diagnostics.get('power',{}).get('postedAt') if full else None")
p.write_text(s,encoding='utf-8')
print('Power sources: official dated news, Lapka reserve, Telegram revision and emergency guard.')

# Keep viewer metadata, health and PNG on the same published Pages snapshot.
# Raw GitHub has an independent CDN cache and can lag behind the deployed site.
p=base/'site'/'review.html'
s=p.read_text(encoding='utf-8')
s=replace(s,"const base='https://raw.githubusercontent.com/nafana001-png/okhtyrka/main/review/';","const base=new URL('review/',location.href).href;")
p.write_text(s,encoding='utf-8')
p=base/'test_viewer.py'
s=p.read_text(encoding='utf-8')
s=replace(s,"if __name__=='__main__': unittest.main()",'''    def test_same_origin_snapshot(self):
        from urllib.parse import urljoin
        template=(Path(__file__).parent/'site'/'review.html').read_text(encoding='utf-8')
        self.assertIn("const base=new URL('review/',location.href).href;",template)
        self.assertNotIn("const base='https://raw.githubusercontent.com",template)
        self.assertEqual(urljoin('https://example.test/okhtyrka/review.html','review/'),'https://example.test/okhtyrka/review/')
if __name__=='__main__': unittest.main()''')
p.write_text(s,encoding='utf-8')
print('Viewer fetches published Pages snapshot from same origin.')

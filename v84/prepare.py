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
calendar_icons={4:"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 128 128\"><defs><linearGradient id=\"bg\" x2=\".8\" y2=\"1\"><stop stop-color=\"#4267b1\"/><stop offset=\".55\" stop-color=\"#25285c\"/><stop offset=\"1\" stop-color=\"#111a36\"/></linearGradient><linearGradient id=\"p\" x2=\".3\" y2=\"1\"><stop stop-color=\"#fff\"/><stop offset=\".4\" stop-color=\"#deebff\"/><stop offset=\".72\" stop-color=\"#96a5df\"/><stop offset=\"1\" stop-color=\"#5b609c\"/></linearGradient><linearGradient id=\"d\" x2=\"1\" y2=\"1\"><stop stop-color=\"#f8f5ff\"/><stop offset=\".36\" stop-color=\"#8ed1ff\"/><stop offset=\".72\" stop-color=\"#9384da\"/><stop offset=\"1\" stop-color=\"#48386d\"/></linearGradient><radialGradient id=\"gl\"><stop stop-color=\"#9ebeff\" stop-opacity=\".65\"/><stop offset=\"1\" stop-color=\"#9ebeff\" stop-opacity=\"0\"/></radialGradient></defs><rect x=\"4\" y=\"4\" width=\"120\" height=\"120\" rx=\"24\" fill=\"url(#bg)\" stroke=\"#b3c2ef\" stroke-width=\"3\"/><circle cx=\"64\" cy=\"55\" r=\"55\" fill=\"url(#gl)\"/><path d=\"M20 106V68h24V55h40v13h24v38Z\" fill=\"#474d80\" transform=\"translate(0 5)\"/><path d=\"M18 105V67h26V52h40v15h26v38Z\" fill=\"url(#p)\" stroke=\"#eff4ff\" stroke-width=\"2\"/><path d=\"M15 68 31 48 47 68M81 68 97 48 113 68\" fill=\"url(#d)\" stroke=\"#d5ddff\" stroke-width=\"2\"/><path d=\"M42 52C37 37 53 33 64 19c11 14 27 18 22 33Z\" fill=\"url(#d)\" stroke=\"#e6e9ff\" stroke-width=\"2\"/><path d=\"M64 6v17M56 13h16\" stroke=\"#ffe9b0\" stroke-width=\"4\" stroke-linecap=\"round\"/><path d=\"M54 105V84a10 10 0 0 1 20 0v21M25 89V78a5 5 0 0 1 10 0v11M93 89V78a5 5 0 0 1 10 0v11\" fill=\"#242d55\"/><path d=\"M17 107h94\" stroke=\"#f4e1b5\" stroke-width=\"4\" stroke-linecap=\"round\"/></svg>",9:"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 128 128\"><defs><linearGradient id=\"bg\" x2=\".8\" y2=\"1\"><stop stop-color=\"#4267b1\"/><stop offset=\".55\" stop-color=\"#30285f\"/><stop offset=\"1\" stop-color=\"#151933\"/></linearGradient><linearGradient id=\"p\" x2=\".3\" y2=\"1\"><stop stop-color=\"#fff\"/><stop offset=\".5\" stop-color=\"#d8eaff\"/><stop offset=\"1\" stop-color=\"#8993c5\"/></linearGradient><linearGradient id=\"b\" x2=\"1\" y2=\"1\"><stop stop-color=\"#b1e6ff\"/><stop offset=\".5\" stop-color=\"#718ccc\"/><stop offset=\"1\" stop-color=\"#6d53ae\"/></linearGradient><linearGradient id=\"g\" x2=\".3\" y2=\"1\"><stop stop-color=\"#fff7dc\"/><stop offset=\".5\" stop-color=\"#ffdc89\"/><stop offset=\"1\" stop-color=\"#bd8842\"/></linearGradient></defs><rect x=\"4\" y=\"4\" width=\"120\" height=\"120\" rx=\"24\" fill=\"url(#bg)\" stroke=\"#b3c2ef\" stroke-width=\"3\"/><rect x=\"22\" y=\"27\" width=\"88\" height=\"84\" rx=\"12\" fill=\"#101932\" opacity=\".8\"/><rect x=\"17\" y=\"21\" width=\"90\" height=\"84\" rx=\"12\" fill=\"url(#p)\" stroke=\"#f0f4ff\" stroke-width=\"2\"/><path d=\"M17 33a12 12 0 0 1 12-12h66a12 12 0 0 1 12 12v15H17Z\" fill=\"url(#b)\"/><path d=\"M40 15v20M84 15v20\" stroke=\"#e8f5ff\" stroke-width=\"9\" stroke-linecap=\"round\"/><path d=\"M62 54l7 15 17 2-12 12 3 17-15-8-15 8 3-17-12-12 17-2Z\" fill=\"#6e6088\" transform=\"translate(1 3)\"/><path d=\"M62 52l7 15 17 2-12 12 3 17-15-8-15 8 3-17-12-12 17-2Z\" fill=\"url(#g)\" stroke=\"#fff2cf\" stroke-width=\"1.6\"/><path d=\"M89 59l5-5M91 78h8M31 59l-5-5\" stroke=\"#8194ca\" stroke-width=\"2.5\" stroke-linecap=\"round\"/></svg>"}
icons_js=''.join('art['+str(i)+'].src="data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()+'";' for i,svg in calendar_icons.items())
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
# Keep 758px normally; exceptionally dense schedules expand rather than lose data.
power_layout="function powerLayout85(rows){const min=26,max=50,fixedRow=152;const sizes=f=>({font:f,step:Math.ceil(f*1.07),total:Math.max(18,Math.floor(f*.68)),queue:Math.round(f*.86)});const need=(r,m)=>21+Math.max(1,r.lines.length)*m.step+(r.total?m.total:0);let m=sizes(max);while(m.font>min&&rows.some(r=>need(r,m)>fixedRow))m=sizes(m.font-1);const rowHeight=Math.max(fixedRow,...rows.map(r=>need(r,m)));return {...m,rowHeight,blockHeight:150+4*rowHeight}}"
s=replace(s,'function draw(showWatermark=true){',power_layout+'\n'+'function draw(showWatermark=true){')
s=replace(s,"heights=Array.from({length:4},(_,i)=>Math.max(112,...[rows[i],rows[i+4],rows[i+8]].map(r=>r.lines.length*48+(r.total?36:0)+24)))","powerMetrics=powerLayout85(rows),heights=Array(4).fill(powerMetrics.rowHeight)")
s=replace(s,"let mainH=150+heights.reduce((a,b)=>a+b,0),infoY=343+mainH+8","let mainH=powerMetrics.blockHeight,infoY=343+mainH+8")
s=replace(s,"function outage84(v,x,y){c.save();c.font='800 44px JetBrainsMono, monospace'","function outage84(v,x,y,size){c.save();c.font='800 '+size+'px JetBrainsMono, monospace'")
s=replace(s,"txt(q,x+42,y+28,38,'#6FE3EE','center')","txt(q,x+42,y+8+powerMetrics.font/2,powerMetrics.queue,'#6FE3EE','center')")
s=replace(s,"outage84(v,x+85,y+28+j*48)","outage84(v,x+85,y+8+powerMetrics.font/2+j*powerMetrics.step,powerMetrics.font)")
s=replace(s,"txt(v,x+85,y+28+j*48,34,white,'left',800,395)","txt(v,x+85,y+8+powerMetrics.font/2+j*powerMetrics.step,Math.round(powerMetrics.font*.77),white,'left',800,395)")
s=replace(s,"txt('Разом: '+r.total,x+85,y+28+r.lines.length*48,30,'#FFFFFF'","txt('Разом: '+r.total,x+85,y+8+Math.max(1,r.lines.length)*powerMetrics.step+powerMetrics.total/2,powerMetrics.total,'#FFFFFF'")

p.write_text(s,encoding='utf-8')

# Keep all existing source validation; version the candidate only.
for filename in ('viewer.py','check_update.py','test_viewer.py','test_update.py'):
    p=base/filename
    s=p.read_text(encoding='utf-8').replace("'8.3'","'8.5'").replace('"8.3"','"8.5"')
    p.write_text(s,encoding='utf-8')

# Provide a share action without sending anything to groups automatically.
p=base/'site'/'review.html'
s=p.read_text(encoding='utf-8')
s=replace(s,'<button id="save" hidden>Зберегти PNG</button>','<button id="save" hidden>Зберегти PNG</button><button id="share" hidden>Поділитися PNG</button>')
s=replace(s,'let health=null;','let health=null,shareFile=null,shareGeneration=null;')
s=replace(s,"$('save').hidden=bad;","$('save').hidden=bad;$('share').hidden=bad||!shareFile||shareGeneration!==current.generatedAt;")
s=replace(s,"current=d;}const hr=","current=d;shareFile=null;shareGeneration=null;try{const b=await fetch(u,{cache:'no-store',signal:AbortSignal.timeout(15000)}).then(r=>{if(!r.ok)throw Error('PNG');return r.blob()});if(b.type==='image/png'){shareFile=new File([b],'Okhtyrka-'+d.date+'.png',{type:'image/png'});shareGeneration=d.generatedAt}}catch{} }const hr=")
s=replace(s,"$('refresh').onclick=refresh;","""$('share').onclick=async()=>{display();if($('share').hidden||!shareFile)return;try{if(navigator.share&&navigator.canShare?.({files:[shareFile]}))await navigator.share({files:[shareFile],title:'Охтирка • Інформація дня'});else $('save').click()}catch(e){if(e.name!=='AbortError')$('notice').textContent='Не вдалося поділитися. Збережіть PNG.'}};$('refresh').onclick=refresh;""")
for old,new in [["<button id=\"refresh\">↻ Оновити</button>","<button id=\"refresh\">↻ Оновити</button><button id=\"zoom\" aria-pressed=\"false\">🔍 Збільшити</button>"],["#banner{width:100%;height:auto;display:block;border-radius:7px}","#banner{width:100%;height:auto;display:block;border-radius:7px}#full.zoomed{overflow:auto;max-height:80vh;text-align:left;touch-action:pan-x pan-y}#full.zoomed #banner{width:180%;max-width:none}"],["$('refresh').onclick=refresh;","$('zoom').onclick=()=>{let z=$('full').classList.toggle('zoomed');$('zoom').textContent=z?'Зменшити':'🔍 Збільшити';$('zoom').setAttribute('aria-pressed',String(z))};$('full').addEventListener('click',e=>{if($('full').classList.contains('zoomed'))e.preventDefault()});$('refresh').onclick=refresh;"]]:
    s=replace(s,old,new)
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
      'adaptive orange outage times': "outage84.toString().includes('#FFB347')&&draw.toString().includes('powerMetrics.font')&&draw.toString().includes('powerMetrics.step')",
      'approved electricity palette': "draw.toString().includes('#6FE3EE')&&draw.toString().includes('#FFFFFF')&&draw.toString().includes('#223345')&&draw.toString().includes('#C8D5E2')&&panel.toString().includes('#FFD27A')&&panel.toString().includes('#6C86A3')&&box.toString().includes('#6C86A3')",
      'fixed height and adaptive font': "(()=>{let make=n=>Array.from({length:12},()=>({lines:Array(n).fill('08:00–09:00'),total:'01 год'}));let a=powerLayout85(make(1)),b=powerLayout85(make(2)),c=powerLayout85(make(4)),d=powerLayout85(make(8));return a.blockHeight===758&&b.blockHeight===758&&c.blockHeight===758&&a.font>b.font&&b.font>c.font&&c.font>=26&&d.blockHeight>758&&d.font===26&&[a,b,c,d].every((m,i)=>21+[1,2,4,8][i]*m.step+m.total<=m.rowHeight)})()",
      'full width power without name-day panel': "draw.toString().includes('panel(22,343,1556,mainH')&&!draw.toString().includes('Іменини (добірка)')&&draw.toString().includes('Math.floor(i/4)')",
      'wish font +25 percent': "draw.toString().includes('36.25,white')",
      'compact aligned information row': "draw.toString().includes('infoH=420')&&draw.toString().includes('infoY+213,342,207')&&draw.toString().includes('wishH=112+40*(wishLines.length-1)')"
    })
"""+anchor)
p.write_text(s,encoding='utf-8')
print('Prepared v8.4 candidate; live files unchanged; approved header included:',header.exists())

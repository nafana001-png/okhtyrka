"""Apply approved editorial layout only after the pinned v8.4/8.5 preparation.
Data ingestion, validation, source flags, publish eligibility and viewer remain untouched.
"""
import base64,json,re
from pathlib import Path
def apply_editorial88(base):
    assets=Path(__file__).resolve().parent
    p=base/'index.html'
    s=p.read_text(encoding='utf-8')
    def data(name,mime):
        return f'data:{mime};base64,'+base64.b64encode((assets/name).read_bytes()).decode()
    fonts=[('Lobster','400','normal','Lobster-Regular.ttf'),('Montserrat','400','normal','Montserrat_400Regular.ttf'),('Montserrat','700','normal','Montserrat_700Bold.ttf'),('Playfair Display','700','italic','PlayfairDisplay_700Bold_Italic.ttf')]
    css='<style>'+''.join("@font-face{font-family:'"+family+"';font-style:"+style+";font-weight:"+weight+";font-display:swap;src:url("+data(name,'font/ttf')+") format('truetype')}" for family,weight,style,name in fonts)+'</style>'
    assert s.count('</head>')==1
    s=s.replace('</head>',css+'</head>',1)
    copy=json.loads((assets/'copy.json').read_text())
    topic=[0,1,2,3,4,5,6,7,8,9,10,11,13,14,4,14,15,1,4,9,9,6,5,4,5,10,13,5,15,7,8,10,14,0,11,15]
    assert len(copy)==len(set(copy))==len(topic)==36 and all(0<=i<16 for i in topic)
    js='const copy88='+json.dumps(copy,ensure_ascii=False)+';\nconst topicMap88='+json.dumps(topic)+';\n'
    for ident,name in [('panorama88','panorama.webp'),('zodiac88','zodiac.webp'),('advice88','advice.webp')]:
        js+='const '+ident+'=new Image();'+ident+'.src='+json.dumps(data(name,'image/webp'))+';\n'
    js+='const editorialReady88=Promise.all([panorama88.decode(),zodiac88.decode(),advice88.decode(),document.fonts.load(\'400 42px Lobster\',\'Охтирка\'),document.fonts.load(\'700 40px Montserrat\',\'Охтирка\'),document.fonts.load(\'400 18px Montserrat\',\'Охтирка\'),document.fonts.load(\'italic 700 45px "Playfair Display"\',\'Охтирка\')]);\n'
    js+=(assets/'noaa.js').read_text()+'\n'+(assets/'header.js').read_text()+'\n'+(assets/'draw.js').read_text()+'\n'
    start=s.index('function draw(showWatermark=true)')
    end=s.index('const weatherIds=',start)
    s=s[:start]+js+s[end:]
    # Keep date-specific wishes. Christmas Eve wish is the approved exception.
    old="$('prediction').value=wish84(val('date'));$('horoscope').value=inspirationForDate87(val('date')).map(i=>inspiration87[i]).join(' | ')"
    new="$('prediction').value=val('date')==='2026-12-24'?'Нехай у ваших домівках буде тепло, а найдорожчі люди завжди знаходять дорогу додому.':wish84(val('date'));$('horoscope').value=editorialDate88(val('date')).map(i=>copy88[i]).join(' | ')"
    assert s.count(old)==1;s=s.replace(old,new)
    assert s.count('window.generateDailyBanner=async(review=null)=>{')==1
    s=s.replace('window.generateDailyBanner=async(review=null)=>{','window.generateDailyBanner=async(review=null)=>{await editorialReady88;')
    # Native redraw when fonts and new assets are ready; original decoder remains.
    marker='now();loadCalendarAstro();draw();Promise.allSettled'
    assert s.count(marker)==1;s=s.replace(marker,'now();loadCalendarAstro();draw();editorialReady88.then(()=>draw()).catch(()=>{});Promise.allSettled')
    old_kp="['kp','NOAA',async()=>({values:parseKp(await getJSON(endpoints.kp),date)})]"
    assert s.count(old_kp)==1;s=s.replace(old_kp,"['kp','NOAA',async()=>loadKp88(date)]",1)
    p.write_text(s,encoding='utf-8')
    update_tests(base)
    for name in ('viewer.py','check_update.py','test_viewer.py','test_update.py'):
        q=base/name
        x=q.read_text(encoding='utf-8').replace("'8.5'","'8.8'").replace('"8.5"','"8.8"').replace('OkhtyrkaDaily/8.5','OkhtyrkaDaily/8.8')
        q.write_text(x,encoding='utf-8')
    print('Editorial 8.8 layout and official NOAA fallback prepared. Source verification and publication gates unchanged.')

def update_tests(base):
    p=base/'test_preview.py';s=p.read_text(encoding='utf-8')
    changes={
      'explicit calendar label': "draw.toString().includes('ПЦУ · неповна добірка')",
      'heading font priority': "drawHeader88.toString().includes('Playfair Display')&&drawHeader88.toString().includes('Lobster')",
      'readable section headings': "draw.toString().includes('42,label=s')&&draw.toString().includes('px Lobster')",
      'matching power icon': "art.length===10&&art[8].naturalWidth>0&&draw.toString().includes('gold,8)')",
      'holiday icon': "art[9].naturalWidth>0&&draw.toString().includes('pink,9)')",
      'date layout': "drawHeader88.toString().includes('910,40')&&drawHeader88.toString().includes('908,94')&&drawHeader88.toString().includes('#9DDCFA')&&drawHeader88.toString().includes('#F5E6CD')",
      'approved Georgia numeric fonts': "txt.toString().includes('Montserrat')&&draw.toString().includes('font(s,x,y,n,co,align,700,max)')",
      'approved project heading font': "draw.toString().includes('px Lobster')&&draw.toString().includes('42,label=s')&&txt.toString().includes('Montserrat')",
      'approved sunrise sunset colors': "draw.toString().includes('sunMark85')&&draw.toString().includes('sunrise')&&draw.toString().includes('sunset')",
      'approved magnetic storm colors': "[0,3,4,5,6,7,8,9].map(k=>kpStyle85(k).color).join() === ['#65E5A3','#65E5A3','#FFE17A','#FFAA60','#FF965A','#FF6475','#F05A71','#D87AC8'].join() && !kpStyle85('').valid && !kpStyle85(10).valid && kpStyle85(0).valid && kpStyle85(4.9).color==='#FFE17A'&&draw.toString().includes('kpStyle85')&&draw.toString().includes('kpMeter')",
      'approved currency colors': "draw.toString().includes('#B1EBDC')&&draw.toString().includes('#F7848A')&&draw.toString().includes('#65E5A3')&&draw.toString().includes('flag(')",
      'adaptive orange outage times': "draw.toString().includes('#F5DBA7')&&draw.toString().includes('editorialRows88')&&draw.toString().includes('Math.ceil(r.lines.length/2)')",
      'approved electricity palette': "draw.toString().includes('#9DDCFA')&&draw.toString().includes('#F5DBA7')&&draw.toString().includes('#F5D18C')&&draw.toString().includes('#192A41')",
      'fixed height and adaptive font': "(()=>{let make=n=>Array.from({length:12},()=>({lines:Array(n).fill('08:00–09:00'),total:'1 год'}));return [1,2,4,8,12,24].every(n=>editorialRows88(make(n)).every(h=>h>=Math.ceil(n/2)*42+15))&&editorialRows88(make(1))[0]===62&&editorialRows88(make(4))[0]===99})()",
      'full width power without name-day panel': "draw.toString().includes('[0,1].forEach')&&draw.toString().includes('2*k+j')&&!draw.toString().includes('Іменини (добірка)')",
      'approved italic wish text': "draw.toString().includes('italic 700 38px')&&draw.toString().includes('#F5E6CD')&&draw.toString().includes('artTile(advice88,4,4,4')",
      'wish font +25 percent': "draw.toString().includes('wishH=Math.max(135,75+wishLines.length*43)')",
      'compact aligned information row': "draw.toString().includes('weatherH=266')&&draw.toString().includes('statsH=250')&&draw.toString().includes('fx=X+18,fw=620,mx=X+645')",
      'Sapphire Pearl background and readable text': "draw.toString().includes('#08172E')&&draw.toString().includes('#142A4C')&&draw.toString().includes('#F5F7FF')",
      '12 zodiac figure tiles decoded': "zodiac88.complete&&zodiac88.naturalWidth===1448&&zodiac88.naturalHeight===1086&&signs.length===12&&draw.toString().includes('artTile(zodiac88,i,4,3')",
      'dynamic horoscope and safe layout retained': "draw.toString().includes('editorialDate88')&&draw.toString().includes('zodiacH=490')&&draw.toString().includes('globalCompositeOperation')&&draw.toString().includes('lighten')",
      'calendar panels share height but not text sizing': "draw.toString().includes('churchH=108+churchLines.length*37+42')&&draw.toString().includes('holyLines.length*38')&&draw.toString().includes('church85Date')&&draw.toString().includes('state85Date')",
      '36 inspiration artworks decoded': "advice88.complete&&advice88.naturalWidth===1254&&advice88.naturalHeight===1254&&copy88.length===36&&new Set(copy88).size===36&&topicMap88.every(i=>i>=0&&i<16)",
      'inspiration same day stable, all signs distinct, 36 day rotation': "(()=>{let d=i=>new Date(Date.UTC(2026,11,24+i)).toISOString().slice(0,10),a=Array.from({length:36},(_,i)=>editorialDate88(d(i)));return a.every(v=>v.length===12&&new Set(v).size===12&&v.every(x=>Number.isInteger(x)&&x>=0&&x<36))&&new Set(a.slice(0,3).flat()).size===36&&Array.from({length:12},(_,i)=>new Set(a.map(v=>v[i])).size===36).every(Boolean)&&JSON.stringify(a[0])===JSON.stringify(editorialDate88(d(0)))})()",
      'inspiration text font and independent fit': "draw.toString().includes('700 '+size+'px Montserrat')", # replaced below with literal inspection
      'inspiration card coordinates within fixed height': "draw.toString().includes('zodiacH=490')&&draw.toString().includes('y+253,w-12,116')&&draw.toString().includes('artTile(advice88')"
    }
    changes['inspiration text font and independent fit']="draw.toString().includes('uniformText')&&draw.toString().includes('px Montserrat, Arial')&&draw.toString().includes('factor=Math.min(1,w/')"
    changes['approved natural lunar phases']="['Молодик','Зростаючий серп','Перша чверть','Зростаючий Місяць','Повня','Спадний Місяць','Остання чверть','Спадний серп'].every((p,i)=>moonIndex85(p)===i)&&moonIndex85('')===-1&&draw.toString().includes('moonDisc85')&&draw.toString().includes('duration()')"
    for name,expr in changes.items():
        pattern=r"^([ \t]*)'"+re.escape(name)+r"':[^\n]*,?\s*$"
        s,n=re.subn(pattern,lambda m:m.group(1)+repr(name)+': '+repr(expr)+',',s,flags=re.M)
        assert n==1,(name,n)
    # Header moved to y=0–180; watermark may change only the power panel.
    s=s.replace('C.width*343','C.width*180')
    s=s.replace('page.wait_for_timeout(350)','page.evaluate("editorialReady88");page.wait_for_timeout(350)')
    s=s.replace('    for name,expr in tests.items():','''    tests.update({
      'embedded editorial fonts loaded': "document.fonts.check('400 42px Lobster','Охтирка')&&document.fonts.check('700 40px Montserrat','Охтирка')&&document.fonts.check('italic 700 45px Playfair Display','Охтирка')",
      'panorama decoded': "panorama88.complete&&panorama88.naturalWidth>=1500&&panorama88.naturalHeight>400",
      'show no unverified outage table': "draw.toString().includes('showPower=demo||verified')&&draw.toString().includes('ГРАФІК НЕ ПІДТВЕРДЖЕНО')",
    })
    for name,expr in tests.items():''')
    # Browser integration and negative tests for the official text fallback.
    checks=(assets_for_tests:=Path(__file__).resolve().parent/'test_noaa_inject.py').read_text(encoding='utf-8')
    needle="    assert not errors,errors;print('PASS no browser errors');b.close()"
    assert s.count(needle)==1
    s=s.replace(needle,checks+'\n'+needle)
    p.write_text(s,encoding='utf-8')

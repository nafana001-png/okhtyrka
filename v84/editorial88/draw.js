function draw(showWatermark=true){
 const X=36,W=1528,bg='#08162C',panelBG='#142A4C',ink='#F5F7FF',soft='#C1CFE3',gold='#F5D18C',blue='#A8E2FF',mint='#B1EBDC',violet='#D7C2FF',pink='#F0C4D9';
 const font=(s,x,y,n,co=ink,al='left',weight=700,max=9999)=>txt(s,x,y,n,co,al,weight,max);
 const serif=(s,x,y,n,co=gold,align='left',max=9999)=>font(s,x,y,n,co,align,700,max);
 const rule=(y,x=X,w=W,col='#2F425A')=>line(x,y,x+w,y,col);
 const rounded=(x,y,w,h,r,col)=>{
 c.save();rect(x,y,w,h,r);
 if(col===panelBG){let g=c.createLinearGradient(x,y,x+w*.25,y+h);g.addColorStop(0,'#203F64');g.addColorStop(.42,'#122946');g.addColorStop(1,'#102139');c.fillStyle=g;c.shadowColor='#020713A0';c.shadowBlur=10;c.shadowOffsetY=4;c.fill();c.shadowBlur=0;c.shadowOffsetY=0;c.strokeStyle='#8EB3E125';c.lineWidth=1.4;c.stroke();}
 else if(col==='#192A41'){let g=c.createLinearGradient(x,y,x,y+h);g.addColorStop(0,'#294666');g.addColorStop(1,'#1B344F');c.fillStyle=g;c.fill();c.strokeStyle='#B5D0F017';c.lineWidth=1;c.stroke();}
 else if(col==='#332C26'){let g=c.createLinearGradient(x,y,x+w,y+h);g.addColorStop(0,'#553C28');g.addColorStop(1,'#251F28');c.fillStyle=g;c.fill();c.strokeStyle='#EBC38255';c.lineWidth=1.5;c.stroke();}
 else{c.fillStyle=col;c.fill()}c.restore();
 };
 function metalText(label,x,y,size,width,kind='gold',italic=true){
 c.save();c.font=(italic?'italic ':'')+'700 '+size+'px "Playfair Display", Georgia, serif';c.textAlign='left';c.textBaseline='middle';
 const g=c.createLinearGradient(0,y-size*.55,0,y+size*.5);
 const stops=kind==='silver'?[[0,'#FDFEFF'],[.45,'#F2F4FA'],[.58,'#C1CAD8'],[1,'#E7EEF9']]:[[0,'#FFF0C6'],[.34,'#F9DF9E'],[.58,'#D6AD68'],[.85,'#F2D496'],[1,'#CA9E58']];
 stops.forEach(([p,k])=>g.addColorStop(p,k));c.fillStyle='#102031';c.shadowColor='#040A15CC';c.shadowBlur=6;c.shadowOffsetY=3;c.fillText(label,x,y+1,width);c.shadowBlur=0;c.shadowOffsetY=0;c.fillStyle=g;c.fillText(label,x,y,width);c.restore();
 }
 const bar=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h)};
 const title=(s,x,y,w,col,icon)=>{
 c.save();let g=c.createLinearGradient(0,y-20,0,y+20);g.addColorStop(0,col);g.addColorStop(1,col+'55');c.fillStyle=g;rect(x,y-20,5,40,2);c.fill();
 if(art[icon]?.naturalWidth){c.shadowColor='#020815';c.shadowBlur=6;c.shadowOffsetY=3;c.drawImage(art[icon],x+15,y-21,43,43);c.shadowBlur=0;c.shadowOffsetY=0;}
 let size=42,label=s;
 c.font='400 '+size+'px Lobster, Georgia, serif';while(size>26&&c.measureText(label).width>w-75){size--;c.font='400 '+size+'px Lobster, Georgia, serif'}
 let fade=c.createLinearGradient(0,y-size/2,0,y+size/2);fade.addColorStop(0,'#F9FAFF');fade.addColorStop(.45,col);fade.addColorStop(1,col);c.fillStyle=fade;c.textAlign='left';c.textBaseline='middle';c.fillText(label,x+67,y,w-74);c.restore();
 };
 
 const verified=powerValid(),showPower=demo||verified,rows=powerPresentation(),first=180;
 const calOK=demo||calValid(),parishOK=!demo&&calendarAutoDate===val('date')&&!!dailyCalendarSource;
 const churchText=(calOK||parishOK||church85Date===val('date'))&&val('church')?out('church'):'Дані календаря не підтверджено';
 const holidayText=(calOK||state85Date===val('date'))&&val('holidays')?out('holidays'):'Дані про дати не підтверджено';
 const fastText=(calOK||fast85Date===val('date'))?out('fast'):'не підтверджено';
 // Height calculation. A full schedule expands only its own line heights.
 const rowHeights=showPower?editorialRows88(rows):[];
 const powerH=showPower?130+rowHeights.reduce((a,b)=>a+b,0):172;
 const weatherY=first+powerH+16,weatherH=266,statsY=weatherY+weatherH+18,statsH=250;
 const churchLines=fullLines(churchText,W-54,30),holyLines=fullLines(holidayText,W-54,30);
 const calendarY=statsY+statsH+16,churchH=108+churchLines.length*37+42,holyY=calendarY+churchH,holyH=64+holyLines.length*38+14;
 const wishY=holyY+holyH+14,wishLines=balancedWishLines(val('prediction')),wishH=Math.max(135,75+wishLines.length*43),zodiacY=wishY+wishH+12,zodiacH=490;
 C.height=zodiacY+zodiacH+101;let baseG=c.createLinearGradient(0,0,1600,C.height);baseG.addColorStop(0,'#16385E');baseG.addColorStop(.3,'#08172E');baseG.addColorStop(.7,'#111F39');baseG.addColorStop(1,'#102342');c.fillStyle=baseG;c.fillRect(0,0,1600,C.height);
 // Actual approved panorama and native typography from dated header preview.
 drawHeader88();
 // Electricity: row grouping 1.x, 2.x ... all paired, old archive only in mock.
 rounded(X,first,W,powerH,14,panelBG);
 if(showPower&&showWatermark!==false&&seal.naturalWidth){c.save();rect(X,first,W,powerH,14);c.clip();const d=Math.min(powerH*1.35,W*.43);c.globalAlpha=.025;c.drawImage(seal,800-d/2,first+(powerH-d)/2,d,d);c.restore()}
 title('Відключення світла',X+17,first+31,W-34,gold,8);
 if(showPower){
  font('ПЛАНОВІ ГОДИНИ БЕЗ СВІТЛА',X+40,first+66,21,soft);
  font('РАЗОМ',X+667,first+66,19,soft,'center');font('РАЗОМ',X+1429,first+66,19,soft,'center');
  let yy=first+82;
  rowHeights.forEach((rh,k)=>{
   if(k%2===0)rounded(X+13,yy,W-26,rh-2,8,'#192A41');
   [0,1].forEach(j=>{
    let i=2*k+j,r=rows[i],x=X+22+j*760,cy=yy+rh/2;
    serif(qs[i],x+12,cy,39,'#9DDCFA','left',82);
    r.lines.forEach((v,n)=>{
     let numeric=/^\d\d:\d\d–\d\d:\d\d$/.test(v);
     let lx=x+105+(n%2)*252,ly=cy+((Math.floor(n/2)-(Math.ceil(r.lines.length/2)-1)/2)*42);
     if(numeric)serif(v,lx,ly,35,'#F5DBA7','left',240);else font(v,lx,ly,25,ink,'left',700,500);
    });
    if(r.total){let m=r.total.match(/^(\d+) год(?: (\d+) хв)?$/);if(m){font(m[1]+' год',x+656,cy-12,25,gold,'center',700,118);font((m[2]||'00')+' хв',x+656,cy+14,18,soft,'center',700,118)}}
   });
   rule(yy+rh-1,X+26,W-52,'#293C54');yy+=rh;
  });
  line(X+W/2,first+82,X+W/2,yy-3,'#40516A');font(demo?'ДЕМОНСТРАЦІЙНІ ДАНІ • НЕ ПУБЛІКУВАТИ':'Лапка Світла / Сумиобленерго • '+val('powerTime')+' • графік може змінюватися',800,first+powerH-22,22,soft,'center',700,W-30)
 }else{
  rounded(X+17,first+62,W-34,96,10,'#332C26');
  bar(X+17,first+62,7,96,'#F1B96C');
  font('ГРАФІК НЕ ПІДТВЕРДЖЕНО',X+45,first+89,36,'#FFCA86');
  font('Не використовуйте для планування відключень.',X+45,first+130,29,ink);
  font('soe.com.ua',X+W-37,first+91,31,gold,'right',700,340);font('Відключення → за адресою',X+W-37,first+130,21,soft,'right',700,360);
 }
 // Full width weather strip: each period is a column and retains every value.
 rounded(X,weatherY,W,weatherH,14,panelBG);title('Погода в Охтирці',X+17,weatherY+24,W-34,blue,1);
 rule(weatherY+51,X+18,W-36,'#83BBDF66');
 const wx=W/4;
 slots.forEach((slot,i)=>{const x=X+i*wx,cx=x+wx/2;
   if(i)line(x,weatherY+58,x,weatherY+weatherH-50,'#2F425A');
   font(slot.toUpperCase(),x+16,weatherY+79,26,soft);font(['08:00','14:00','20:00','23:00'][i],x+wx-16,weatherY+79,25,soft,'right');
   c.save();c.translate(x+73,weatherY+137);c.scale(1.23,1.23);if(val('t'+i)!=='')weather85(val('w'+i),0,0,i);c.restore();
   serif(signed(val('t'+i)),x+wx-22,weatherY+135,70,temperatureColor85(val('t'+i)),'right',wx-115);
   font('Відч. '+signed(val('feel'+i)),x+18,weatherY+193,30,blue);font('Опади '+(val('rain'+i)?val('rain'+i)+'%':'—'),x+wx-18,weatherY+193,28,blue,'right');
 });
 rounded(X+7,weatherY+216,W-14,43,9,'#192A41');
 font('Мін. '+signed(val('tmin'))+'  ·  Макс. '+signed(val('tmax')),X+18,weatherY+241,24,ink,'left',700,360);
 font('Вітер '+out('wind')+' м/с '+out('direction')+' · пориви '+out('gust')+' м/с',X+405,weatherY+241,24,ink,'left',700,580);
 font('Вологість '+out('humidity')+'% · Тиск '+out('pressure')+' мм рт. ст.',X+W-18,weatherY+241,23,soft,'right',700,500);
 // Finance, magnetic conditions, and daylight on the same continuous strip.
 rounded(X,statsY,W,statsH,14,panelBG);
 const fx=X+18,fw=620,mx=X+645,mw=384,sx=X+1046,sw=465;
 title('Курс валют',fx,statsY+33,fw,mint,0);title('Магнітні бурі',mx+8,statsY+33,mw-16,'#FFB67F',3);title('Сонце і Місяць',sx+5,statsY+33,sw-16,gold,6);
 rule(statsY+62,X+18,W-36);
 line(mx,statsY+14,mx,statsY+statsH-15,'#2F425A');line(sx,statsY+14,sx,statsY+statsH-15,'#2F425A');
 const bank=val('currencyType')==='mono'?'monobank':val('currencyType')==='cash'?'ПриватБанк · готівка':'Ручне введення';font(bank+' · зміни до вчора',fx+12,statsY+82,21,soft,'left',700,fw-20);
 font('Купівля',fx+235,statsY+110,24,mint,'center');font('Продаж',fx+468,statsY+110,24,ink,'center');
 ['USD','EUR'].forEach((z,i)=>{let yy=statsY+153+i*55,key=z.toLowerCase();flag(fx+32,yy,z);font(z,fx+66,yy,29,ink);
  serif(out(key+'1'),fx+235,yy,42,mint,'center',126);serif(out(key+'2'),fx+468,yy,42,ink,'center',126);
  [[i?'de1':'du1',fx+343],[i?'de2':'du2',fx+575]].forEach(([k,x])=>font(out(k),x,yy,18,/^[-−↓]/.test(val(k))?'#F7848A':/^↑|^\+/.test(val(k))?'#65E5A3':soft,'center',700,84));
 });
 let kst=kpStyle85(val('kp')),kv=kst.valid?val('kp'):'—';c.save();c.font='700 56px Montserrat, Arial';let kw=c.measureText('Kp ').width,vw=c.measureText(kv).width,total=kw+vw,kx=mx+mw/2-total/2;c.restore();font('Kp',kx,statsY+108,56,soft,'left',700);font(kv,kx+kw,statsY+108,56,kst.color,'left',700,mw-kw-20);
 font(kst.label,mx+mw/2,statsY+159,30,kst.color,'center',700,mw-25);kpMeter(kst.valid?kv:'',mx+43,statsY+185,mw-86);
 font(sourceDiagnostics.kp?.provider?.includes('UTC')?'Прогноз NOAA · UTC':'Макс. Kp за даними NOAA',mx+mw/2,statsY+220,19,soft,'center',400,mw-18);
 sunMark85(sx+27,statsY+95,gold,true);font('Схід',sx+47,statsY+95,23,soft);serif(out('sunrise'),sx+220,statsY+95,38,gold,'right',136);
 sunMark85(sx+27,statsY+144,soft,false);font('Захід',sx+47,statsY+144,23,soft);serif(out('sunset'),sx+220,statsY+144,38,ink,'right',136);
 font('Тривалість дня',sx+18,statsY+182,21,soft);font(duration(),sx+18,statsY+219,29,ink);
 if(/Повня/.test(val('moon'))){const cx=sx+345,cy=statsY+115,r=54;c.save();c.beginPath();c.arc(cx,cy,r,0,Math.PI*2);c.clip();let moonG=c.createRadialGradient(cx-17,cy-18,2,cx,cy,r);moonG.addColorStop(0,'#F8F8F1');moonG.addColorStop(.8,'#E2E4E5');moonG.addColorStop(1,'#C6CFD9');c.fillStyle=moonG;c.fillRect(cx-r,cy-r,r*2,r*2);if(moonArt85.naturalWidth){c.globalCompositeOperation='multiply';c.globalAlpha=.19;c.drawImage(moonArt85,cx-r,cy-r,2*r,2*r)}c.restore();}else moonDisc85(val('moon'),sx+345,statsY+115,54);fullLines(val('moon'),200,20).forEach((v,i)=>font(v,sx+345,statsY+191+i*23,20,ink,'center',700,200));
 // Calendar as editorial text, no truncation to a decorative box.
 rounded(X,calendarY,W,churchH+holyH,14,panelBG);
 title('Церковний календар',X+18,calendarY+31,W-36,gold,4);
 font(demo?'ПЦУ · демонстрація':churchText.endsWith('...')?'ПЦУ · добірка, скорочена джерелом':calValid()?'ПЦУ · новий стиль':dailyCalendarSource?'ПЦУ · парафіяльна добірка':'ПЦУ · неповна добірка',X+28,calendarY+64,21,soft);
 churchLines.forEach((v,i)=>font(v,X+28,calendarY+96+i*37,30,ink,'left',700,W-54));
 font('Піст: '+fastText,X+28,calendarY+100+churchLines.length*37,26,gold);
 rule(holyY,X+18,W-36);title('Свята та пам’ятні дати',X+18,holyY+29,W-36,pink,9);
 holyLines.forEach((v,i)=>font(v,X+28,holyY+66+i*38,30,ink,'left',700,W-54));
 // A quiet separate line for the greeting and the approved sculptural horoscope.
 rounded(X,wishY,W,wishH,14,panelBG);rule(wishY+1,X+15,W-30,'#C8A4E744'); title('Побажання дня',X+17,wishY+28,W-34,violet,2);
 c.save();c.font='italic 700 38px "Playfair Display", Georgia, serif';const ww=Math.max(...wishLines.map(l=>c.measureText(l).width)),wishX=800-(ww+102)/2;const iy=wishY+59+(wishLines.length*43-76)/2;
 artTile(advice88,4,4,4,wishX,iy,76,76);c.fillStyle='#F5E6CD';c.textAlign='left';c.textBaseline='middle';wishLines.forEach((l,i)=>c.fillText(l,wishX+102,wishY+70+(i+.5)*43,1370));c.restore();
rounded(X,zodiacY,W,zodiacH,14,panelBG);rule(zodiacY+1,X+15,W-30,'#C4ACF955');
 title('Гороскоп · Натхнення дня',X+17,zodiacY+29,1010,violet,7);font('РОЗВАЖАЛЬНА РУБРИКА',X+W-17,zodiacY+29,22,soft,'right',700,430);
 rule(zodiacY+58,X+15,W-30,'#BDA7E84D');
 const edition=editorialDate88(val('date'));
 function balancedWishLines(raw){let lines=fullLines(raw,1340,38,'italic 700 38px "Playfair Display", Georgia');if(lines.length!==2)return lines;const comma=raw.indexOf(',');if(comma>0){let pair=[raw.slice(0,comma+1),raw.slice(comma+1).trim()];c.save();c.font='italic 700 38px "Playfair Display", Georgia';let fit=pair.every(x=>c.measureText(x).width<=1340);c.restore();if(fit)return pair;}return lines;}
 function uniformText(content,x,y,w,h,max,min){
 c.save();let lines,step,size;for(size=max;size>=min;size--){c.font='700 '+size+'px Montserrat, Arial';lines=fullLines(content,w,size,c.font);step=Math.ceil(size*1.16);if(lines.length*step<=h&&Math.max(...lines.map(l=>c.measureText(l).width))<=w)break;}
 c.font='700 '+Math.max(min,size)+'px Montserrat, Arial';c.fillStyle='#F5F7FF';c.textAlign='center';c.textBaseline='middle';const factor=Math.min(1,w/Math.max(...lines.map(l=>c.measureText(l).width)),h/(lines.length*step));c.translate(x,y+h/2);c.scale(factor,factor);lines.forEach((l,i)=>c.fillText(l,0,(i+.5)*step-lines.length*step/2));c.restore();
 }
 function artTile(img,index,cols,rows,x,y,w,h){if(!img.complete||!img.naturalWidth)return;let cw=img.naturalWidth/cols,ch=img.naturalHeight/rows;c.save();c.globalCompositeOperation='lighten';rect(x,y,w,h,8);c.clip();c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';c.drawImage(img,(index%cols)*cw,Math.floor(index/cols)*ch,cw,ch,x,y,w,h);c.restore();}
 signs.forEach((sg,i)=>{
   const x=39+i*127,y=zodiacY+71,w=122,cx=x+w/2,h=399;const idx=edition[i];
   rounded(x,y,w,h,10,'#192A41');
   c.save();c.font='400 27px DejaVu Sans';c.fillStyle=['#FFD078','#9CE6C2','#8AD8FF','#8AD8FF','#FFD078','#9CE6C2','#B8A4FF','#E3B5FF','#FFD078','#9CE6C2','#8AD8FF','#B8A4FF'][i];c.textAlign='center';c.textBaseline='middle';c.fillText(sg,cx,y+19);c.restore();
   artTile(zodiac88,i,4,3,x+10,y+32,102,102);uniformText(names[i],cx,y+138,w-5,35,25,15);
   artTile(advice88,topicMap88[idx],4,4,cx-37,y+174,74,74);uniformText(copy88[idx],cx,y+253,w-12,116,25,16);
 });
 const foot=zodiacY+zodiacH;rule(foot,X,W,'#31435A');
 font(demo?'ДЕМОНСТРАЦІЙНІ ДАНІ • НЕ ПУБЛІКУВАТИ':coreReady()?(complete()?'Графік світла може змінюватися':'Графік світла може змінюватися · Календар: непідтверджені відомості не наведено'):(otherSourcesReady85()&&!verified?'ГРАФІК СВІТЛА НЕ ПІДТВЕРДЖЕНО • НЕ ВИКОРИСТОВУВАТИ ДЛЯ ПЛАНУВАННЯ':'ОСНОВНІ ДАНІ НЕ ПІДТВЕРДЖЕНО • НЕ ПУБЛІКУВАТИ'),800,foot+24,22,gold,'center',700,W);
 font('Джерела: '+(val('sources')||'не отримано')+' · '+val('date')+' '+val('time')+' · © Охтирський портал оголошень',800,foot+52,18,soft,'center',400,W);
 font('Собор: художня інтерпретація фото Dmytro Petishkin (2009), CC BY 4.0 · Wikimedia Commons',800,foot+78,15,soft,'center',400,W);
}
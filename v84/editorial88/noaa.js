// The official 3-day text bulletin is a separate format of the same NOAA SWPC
// forecast. It is used only if the structured feed cannot verify the day.
const kpTextURL88='https://services.swpc.noaa.gov/text/3-day-forecast.txt';
function parseNoaaText88(raw,date,now=Date.now()){
 const months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
 if(typeof raw!=='string'||raw.length>100000||!/^:Product:\s*3-Day Forecast\s*$/m.test(raw)||!/^# Prepared by .*NOAA, Space Weather Prediction Center\s*$/m.test(raw))throw Error('NOAA: неофіційний формат бюлетеня');
 const dates=/^:Issued:\s*(\d{4}) ([A-Za-z]{3}) (\d{1,2}) (\d{2})(\d{2}) UTC\s*$/m.exec(raw);
 if(!dates)throw Error('NOAA: відсутній час випуску');
 const year=Number(dates[1]),month=months.indexOf(dates[2]),day=Number(dates[3]),hour=Number(dates[4]),minute=Number(dates[5]);
 if(month<0||hour>23||minute>59)throw Error('NOAA: некоректний час випуску');
 const issued=Date.UTC(year,month,day,hour,minute),d=new Date(issued);
 if(d.getUTCMonth()!==month||d.getUTCDate()!==day||issued>now+300000||now-issued>86400000)throw Error('NOAA: застарілий або майбутній бюлетень');
 const days=Array.from({length:3},(_,i)=>new Date(Date.UTC(year,month,day+i)));
 const col=days.findIndex(x=>x.toISOString().slice(0,10)===date);
 if(col<0)throw Error('NOAA: немає прогнозу на дату');
 const lines=raw.split(/\r?\n/),start=lines.findIndex(l=>/^NOAA Kp index breakdown\b/.test(l));
 if(start<0||start+9>=lines.length)throw Error('NOAA: відсутня таблиця Kp');
 let header=start+1;while(header<start+4&&lines[header].trim()==='')header++;
 if(header+8>=lines.length)throw Error('NOAA: неповна таблиця Kp');
 const columns=[...lines[header].trim().matchAll(/([A-Za-z]{3})\s+(\d{1,2})/g)];
 if(columns.length!==3||!columns.every((v,i)=>v[1]===months[days[i].getUTCMonth()]&&Number(v[2])===days[i].getUTCDate()))throw Error('NOAA: дати таблиці не відповідають випуску');
 const values=[];
 for(let i=0;i<8;i++){
   const label=String(i*3).padStart(2,'0')+'-'+String(((i+1)*3)%24).padStart(2,'0')+'UT';
   const line=lines[header+1+i].trim();
   if(!line.startsWith(label+' '))throw Error('NOAA: неповні 3-годинні інтервали');
   const fields=line.slice(label.length).trim().split(/\s+/).filter(v=>!/^\(G[1-5]\)$/.test(v));
   if(fields.length!==3||!fields.every(v=>/^\d(?:\.\d{1,2})?$/.test(v)&&Number(v)<=9))throw Error('NOAA: некоректні значення Kp');
   values.push(Number(fields[col]));
 }
 return {kp:String(Math.max(...values))};
}
async function loadKp88(date){
 try{return {values:parseKp(await getJSON(endpoints.kp),date),label:'NOAA'}}
 catch(primary){
  const a=new AbortController(),timeout=setTimeout(()=>a.abort(),12000);
  try{
   const r=await fetch(kpTextURL88,{signal:a.signal,cache:'no-store',credentials:'omit'});
   if(!r.ok)throw Error('NOAA HTTP '+r.status);
   return {values:parseNoaaText88(await r.text(),date),label:'NOAA · прогноз 3 дні (UTC)'};
  }finally{clearTimeout(timeout)}
 }
}

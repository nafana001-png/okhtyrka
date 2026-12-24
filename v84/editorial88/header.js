function drawHeader88(){
  const W=1600,H=180,img=panorama88;
  c.save();rect(0,0,W,H,12);c.clip();c.fillStyle='#103252';c.fillRect(0,0,W,H);
  if(img.complete&&img.naturalWidth){
    const sw=img.naturalWidth,sh=img.naturalHeight,dl=Math.round(.30*sw*H/sh),dr=Math.round(.34*sw*H/sh);
    c.drawImage(img,0,0,sw*.30,sh,0,0,dl,H);
    c.drawImage(img,sw*.30,0,sw*.36,sh,dl,0,W-dl-dr,H);
    c.drawImage(img,sw*.66,0,sw*.34,sh,W-dr,0,dr,H);
    function edge(left,sx,sy,iw,ih){
      const dw=Math.round(iw*H/ih),layer=document.createElement('canvas');layer.width=dw;layer.height=H;
      const lc=layer.getContext('2d');lc.drawImage(img,sx,sy,iw,ih,0,0,dw,H);
      const m=lc.createLinearGradient(0,0,dw,0);if(left){m.addColorStop(0,'#000');m.addColorStop(.77,'#000');m.addColorStop(1,'#0000')}else{m.addColorStop(0,'#0000');m.addColorStop(.21,'#000');m.addColorStop(1,'#000')}
      lc.globalCompositeOperation='destination-in';lc.fillStyle=m;lc.fillRect(0,0,dw,H);c.drawImage(layer,left?0:W-dw,0)
    }
    edge(true,0,.018*sh,.36*sw,.82*sh);edge(false,.63*sw,.32*sh,.37*sw,.65*sh);
  }
  let grad=c.createLinearGradient(0,0,W,0);[[0,'#08172D00'],[.15,'#08172D00'],[.25,'#08172D4D'],[.75,'#08172D55'],[.85,'#08172D00'],[1,'#08172D00']].forEach(([p,v])=>grad.addColorStop(p,v));c.fillStyle=grad;c.fillRect(0,0,W,H);
  function write(t,x,y,f,col,max){c.save();c.font=f;c.fillStyle=col;c.textAlign='left';c.textBaseline='middle';c.shadowColor='#040A17';c.shadowBlur=5;c.shadowOffsetY=2;c.fillText(t,x,y,max);c.restore()}
  let gold=c.createLinearGradient(0,19,0,105);[[0,'#FFF8DE'],[.25,'#F4D99E'],[.55,'#C48D39'],[.61,'#FBE4A6'],[1,'#D4A14F']].forEach(([p,v])=>gold.addColorStop(p,v));
  const silver=c.createLinearGradient(0,96,0,144);[[0,'#FFFFFF'],[.45,'#C3CDDD'],[.65,'#F4F1EB'],[1,'#D5D3D2']].forEach(([p,v])=>silver.addColorStop(p,v));
  write('Охтирка',330,66,'italic 700 88px "Playfair Display", Georgia','#5F401D',535);write('Охтирка',330,62,'italic 700 88px "Playfair Display", Georgia',gold,535);
  write('Інформація дня',340,124,'italic 700 45px "Playfair Display", Georgia',silver,535);
  line(878,25,878,153,'#A38C63');
  let day=val('date')?new Date(val('date')+'T12:00:00Z').toLocaleDateString('uk-UA',{weekday:'long'}):'—';
  day=day.charAt(0).toLocaleUpperCase('uk-UA')+day.slice(1);
  write(day,910,40,'400 42px Lobster, Georgia','#9DDCFA',300);
  write(val('date')?val('date').split('-').reverse().join('.'):'—',908,94,'700 54px Montserrat, Arial','#F5E6CD',460);
  const status=demo?'МАКЕТ • НЕ ПУБЛІКУВАТИ':!otherSourcesReady85()?'ДАНІ НЕ ПІДТВЕРДЖЕНО':!powerValid()?'ГРАФІК НЕ ПІДТВЕРДЖЕНО':'';
  if(status)write(status,910,142,'700 18px Montserrat, Arial','#FFD78D',440);
  c.restore();line(0,178,1600,178,'#A78952');
}
function editorialDate88(date){
  const t=Date.parse(date+'T00:00:00Z'),start=Date.parse('2026-12-24T00:00:00Z');const k=Number.isFinite(t)?((Math.floor((t-start)/86400000)%36)+36)%36:0;
  return Array.from({length:12},(_,i)=>(k%3)*12+(i+Math.floor(k/3))%12)
}
function editorialRows88(rows){
  return Array.from({length:6},(_,i)=>{
    const lines=Math.ceil(Math.max(rows[2*i].lines.length,rows[2*i+1].lines.length)/2);
    return lines<=1?62:Math.max(99,lines*42+15);
  })
}

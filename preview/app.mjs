import {selectCard,displayTime,blindPeriod} from './core.mjs';
const {design,glyphs} = await fetch('assets.json').then(r=>r.json());
const path='../watchface/src/main/res/drawable-nodpi/';
const assetVersion='compact-implemented-1';
const cache=new Map();
function asset(name){
  if(!cache.has(name)){const im=new Image();im.src=path+name+'.png?v='+assetVersion;cache.set(name,im);}
  const im=cache.get(name);return im.complete&&im.naturalWidth?im:null;
}
const $=id=>document.getElementById(id);
$('compact').checked=new URLSearchParams(location.search).get('complications')!=='circles';
const canvas=$('face'), ctx=canvas.getContext('2d');
ctx.scale(2,2);ctx.imageSmoothingEnabled=false;
let baseDate=new Date();let clockStart=performance.now();let lastHand='';
function chosenDate(now){return $('mode').value==='live'?new Date():new Date(baseDate.getTime()+now-clockStart);}
function setDemo(date){$('mode').value='demo';baseDate=date;clockStart=performance.now();syncInput(date);}
function syncInput(date){$('time').value=`${String(date.getHours()).padStart(2,'0')}:${String(date.getMinutes()).padStart(2,'0')}:${String(date.getSeconds()).padStart(2,'0')}`;}
function setTime(){const [h,m,s=0]=$('time').value.split(':').map(Number);const date=new Date();date.setHours(h,m,s,0);setDemo(date);}
$('time').addEventListener('change',setTime);
$('mode').addEventListener('change',()=>{if($('mode').value==='demo')setTime();});
for(const [id,amount] of [['minute',60000],['hour',3600000]])$(id).addEventListener('click',()=>setDemo(new Date(chosenDate(performance.now()).getTime()+amount)));
$('zeros').addEventListener('click',()=>{const d=chosenDate(performance.now());d.setMinutes(0,0,0);setDemo(d);});
$('chance').addEventListener('input',()=>{$('chance-label').textContent=$('chance').value+'%';});
$('ambient').addEventListener('change',()=>{document.body.dataset.ambient=$('ambient').checked;});
for(const treatment of design.treatments){const o=document.createElement('option');o.value=treatment;o.textContent=treatment.replaceAll('_',' ');$('finish').append(o);}
for(const item of design.zeroPool){const o=document.createElement('option');o.value=item;o.textContent=item.replaceAll('_',' ');$('zero').append(o);}
const frequencies={};
for(const kind of design.treatments.slice(1)) {
  const field=document.createElement('div');field.className='field';
  const label=document.createElement('label'),select=document.createElement('select');
  select.id='frequency_'+kind;label.htmlFor=select.id;label.textContent=kind.replaceAll('_',' ');
  for(const value of ['off','rare','normal','frequent','maximum']) {
    const option=document.createElement('option');option.value=value;option.textContent=value;option.selected=value==='normal';select.append(option);
  }
  select.addEventListener('change',()=>{frequencies[kind]=select.value;});
  field.append(label,select);$('frequencies').append(field);
}
function figure(container,name,label){const f=document.createElement('figure'),im=document.createElement('img'),cap=document.createElement('figcaption');im.src=path+name+'.png?v='+assetVersion;im.alt=label;im.loading='lazy';im.width=71;im.height=95;cap.textContent=label;f.append(im,cap);$(container).append(f);}
for(let rank=1;rank<=12;rank++)figure('ranks',`card_spades_${rank}_standard`,['','Ace',2,3,4,5,6,7,8,9,10,'Jack','Queen'][rank]);
for(const name of design.zeroPool)figure('jokers','zero_'+name,name.replaceAll('_',' '));
const zeroCaption=$('jokers').previousElementSibling.querySelector('span');
if(zeroCaption)zeroCaption.textContent=`1 BACK + ${design.zeroPool.length-1} ZERO IMAGES`;
for(const treatment of design.treatments)figure('treatments',`card_spades_1_${treatment}`,treatment.replaceAll('_',' '));

function draw(name,x,y,w,h,angle=0,alpha=1){const im=asset(name);if(!im)return;ctx.save();ctx.globalAlpha=alpha;ctx.translate(x+w/2,y+h/2);ctx.rotate(angle*Math.PI/180);ctx.drawImage(im,-w/2,-h/2,w,h);ctx.restore();}
function pixels(text,cx,y,scale,color='#f9f4e2'){
  const widths=[...text].map(c=>(glyphs[c]?.[0].length||3)*scale);
  let x=cx-(widths.reduce((a,b)=>a+b,0)+(text.length-1)*scale)/2;
  ctx.fillStyle=color;
  [...text].forEach((ch,i)=>{(glyphs[ch]||[]).forEach((row,ry)=>[...row].forEach((on,rx)=>{if(on==='1')ctx.fillRect(Math.round(x+rx*scale),Math.round(y+ry*scale),scale,scale);}));x+=widths[i]+scale;});
}
function score(key,text){const box=design.scoreDisplay[key];const {x,y,width:w,height:h,pixelScale:scale}=box;draw('score_'+key,x,y,w,h);const cx=x+(w-4)/2,ty=y+(h-4-scale*5)/2;pixels(text,cx+3,ty+3,scale,key==='blue'?'#304c88':'#783e29');pixels(text,cx,ty,scale);}
function icon(type,x,y){ctx.save();ctx.translate(x,y);ctx.fillStyle='#ede5ca';if(type==='battery'){ctx.strokeStyle='#eee5cc';ctx.lineWidth=2;ctx.strokeRect(-13,-7,25,14);ctx.fillRect(13,-3,3,6);ctx.fillStyle='#97d572';ctx.fillRect(-10,-4,17,8);}else if(type==='steps'){ctx.save();ctx.rotate(-.35);ctx.beginPath();ctx.ellipse(-5,-2,4,8,0,0,7);ctx.ellipse(6,2,4,8,0,0,7);ctx.fill();ctx.restore();}else{ctx.fillStyle='#ef4935';ctx.beginPath();ctx.moveTo(0,10);ctx.bezierCurveTo(-25,-6,-8,-16,0,-7);ctx.bezierCurveTo(8,-16,25,-6,0,10);ctx.fill();}ctx.restore();}
function compactComplications(){
  const row=design.complicationRow;draw('complication_backing',row.x,row.y,row.width,row.height);
  [['battery','82%',127],['steps','6240',225],['heart','72',323]].forEach(([type,value,cx])=>{
    const textWidth=[...value].reduce((sum,ch)=>sum+glyphs[ch][0].length*3,0)+(value.length-1)*3;
    const start=cx-(18+7+textWidth)/2;
    ctx.save();ctx.translate(start+9,382);ctx.scale(.6,.6);icon(type,0,0);ctx.restore();
    pixels(value,start+25+textWidth/2,374,3);
  });
}
function render(now){
  const date=chosenDate(now);ctx.clearRect(0,0,450,450);ctx.fillStyle='#000';ctx.fillRect(0,0,450,450);
  const selected=design.slots.map((slot,index)=>{
    const card=selectCard(date,index,design,Number($('chance').value),frequencies);
    if(card.value===0&&$('zero').value!=='random'){card.resource='zero_'+$('zero').value;card.name=$('zero').value.replaceAll('_',' ');}
    if(card.value!==0&&$('finish').value!=='random'){card.treatment=$('finish').value;card.name=card.treatment.replaceAll('_',' ');card.resource=`card_${slot.suit}_${card.value}_${card.treatment}`;}
    return card;
  });
  if($('ambient').checked){pixels(displayTime(date),225,192,10,'#c4c5bc');}
  else{
    draw('felt_crt',0,0,450,450);
    design.slots.forEach((slot,i)=>draw(selected[i].resource,slot.x,slot.y,slot.width,slot.height,slot.angle));
    score('blue',displayTime(date));score('red',String(date.getSeconds()).padStart(2,'0'));
    for(const [key,name] of [['times','score_times'],['blind','blind_'+blindPeriod(date)]]){const box=design.scoreDisplay[key];draw(name,box.x,box.y,box.width,box.height);}
    const frame=Math.floor(date.getMilliseconds()/1000*15);if(frame<10){const box=design.scoreDisplay.tick;draw(`tick_${frame}`,box.x,box.y,box.width,box.height);}
    if($('compact').checked)compactComplications();
    else [{x:100,y:323,size:72},{x:189,y:343,size:72},{x:278,y:323,size:72}].forEach((c,i)=>{draw('complication_ring',c.x,c.y,c.size,c.size);icon(['battery','steps','heart'][i],c.x+36,c.y+21);pixels(['82%','6240','72'][i],c.x+36,c.y+42,3);});
  }
  const hand=selected.map((c,i)=>`${['Hour','Minute tens','Minute ones'][i]} · ${c.name}`).join('|');
  if(hand!==lastHand){$('hand').replaceChildren(...hand.split('|').map(t=>{const s=document.createElement('span');s.textContent=t;return s;}));lastHand=hand;}
  canvas.setAttribute('aria-label',`${displayTime(date)}:${String(date.getSeconds()).padStart(2,'0')} ${blindPeriod(date).toUpperCase()}. ${hand}.`);
  $('time-label').textContent=displayTime(date)+':'+String(date.getSeconds()).padStart(2,'0');
  $('mode-label').textContent=$('ambient').checked?'ALWAYS-ON':$('mode').value==='live'?'LIVE PREVIEW':'DEMO TIME';
  window.previewState={time:date.toISOString(),cards:selected,period:blindPeriod(date),ambient:$('ambient').checked,complicationStyle:$('compact').checked?'compact':'circles'};
  requestAnimationFrame(render);
}
syncInput(new Date());requestAnimationFrame(render);

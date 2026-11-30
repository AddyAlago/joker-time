import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {selectCard, displayTime, blindPeriod} from '../preview/core.mjs';
const design=JSON.parse(fs.readFileSync(new URL('../assets/design.json',import.meta.url)));

test('12-hour clock, minute digits, and both zeros at rollover',()=>{
  for(let hour=0;hour<24;hour++)for(let minute=0;minute<60;minute++){
    const date=new Date(2026,10,30,hour,minute,0);
    assert.deepEqual([0,1,2].map(i=>selectCard(date,i,design).value),[hour%12||12,Math.floor(minute/10),minute%10]);
  }
  assert.equal(displayTime(new Date(2026,10,30,0,5)),'12:05');
});

test('repainting and seconds do not reroll unchanged cards',()=>{
  for(let minute=0;minute<60;minute++){
    const start=new Date(2026,10,30,10,minute,0);
    const end=new Date(2026,10,30,10,minute,59,999);
    for(let index=0;index<3;index++)assert.deepEqual(selectCard(start,index,design),selectCard(end,index,design));
    assert.deepEqual(selectCard(start,0,design),selectCard(new Date(2026,10,30,10,0),0,design));
  }
});

test('multiple positions may receive modifiers independently',()=>{
  let found=false;
  for(let minute=0;minute<1440;minute++){
    const date=new Date(2026,10,30,0,minute);
    if([0,1,2].filter(i=>selectCard(date,i,design).treatment!=='standard').length>=2)found=true;
  }
  assert.ok(found);
});

test('configured zero artwork pool has unique valid slots and a back',()=>{
  assert.ok(design.zeroPool.length>0);
  assert.equal(new Set(design.zeroPool).size,design.zeroPool.length);
  assert.ok(design.zeroPool.includes('back'));
  for(const name of design.zeroPool)assert.match(name,/^[a-z][a-z0-9_]*$/);
});


test('Small Blind is AM and Big Blind is PM at period boundaries',()=>{
  for(const [hour,minute,expected] of [[0,0,'am'],[11,59,'am'],[12,0,'pm'],[23,59,'pm']]){
    assert.equal(blindPeriod(new Date(2026,10,30,hour,minute)),expected);
  }
});

test('expanded custom zero pool can select every configured image',()=>{
  const expanded={...design,zeroPool:['back',...Array.from({length:25},(_,i)=>`joker_${String(i+1).padStart(2,'0')}`)]};
  const seen=new Set();
  for(let minute=0;minute<1440*3;minute+=10)seen.add(selectCard(new Date(2026,10,1,0,minute),2,expanded).resource);
  assert.deepEqual(seen,new Set(expanded.zeroPool.map(name=>'zero_'+name)));
});

test('individual frequency settings preserve defaults, isolate types, and leave zeros alone',()=>{
  const off=Object.fromEntries(design.treatments.slice(1).map(kind=>[kind,'off']));
  const maximum=Object.fromEntries(design.treatments.slice(1).map(kind=>[kind,'maximum']));
  const normal=Object.fromEntries(design.treatments.slice(1).map(kind=>[kind,'normal']));
  for(let minute=0;minute<1440;minute++) {
    const date=new Date(2026,10,30,0,minute);
    for(let i=0;i<3;i++) {
      const original=selectCard(date,i,design);
      assert.deepEqual(selectCard(date,i,design,35,normal),original);
      const disabled=selectCard(date,i,design,35,off);
      const enabled=selectCard(date,i,design,35,maximum);
      if(original.value===0) { assert.deepEqual(disabled,original);assert.deepEqual(enabled,original); }
      else { assert.equal(disabled.treatment,'standard');assert.notEqual(enabled.treatment,'standard'); }
      const withoutGold=selectCard(date,i,design,35,{gold:'off'});
      if(original.treatment!=='gold') assert.deepEqual(withoutGold,original);
      else assert.equal(withoutGold.treatment,'standard');
    }
  }
});

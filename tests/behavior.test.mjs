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

test('zero artwork pool is the back and nine user-supplied zero-card slots',()=>{
  assert.equal(design.zeroPool.length,10);
  assert.equal(new Set(design.zeroPool).size,10);
  assert.ok(design.zeroPool.includes('joker_01'));
  assert.ok(design.zeroPool.includes('joker_09'));
});


test('Small Blind is AM and Big Blind is PM at period boundaries',()=>{
  for(const [hour,minute,expected] of [[0,0,'am'],[11,59,'am'],[12,0,'pm'],[23,59,'pm']]){
    assert.equal(blindPeriod(new Date(2026,10,30,hour,minute)),expected);
  }
});

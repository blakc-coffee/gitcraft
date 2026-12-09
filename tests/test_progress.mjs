import test from 'node:test';
import assert from 'node:assert/strict';
import {clearProgress,exportProgress,importProgress,loadProgress,recordDelivery} from '../gitcraft/web/js/progress.mjs';

function memoryStorage(initial={}){const data={...initial};return{getItem:key=>data[key]??null,setItem:(key,value)=>{data[key]=String(value);},removeItem:key=>{delete data[key];},data};}
const job=(id,hints)=>({id,hints:Array(hints).fill('hint')});
const day=new Date('2026-12-07T10:00:00Z');

test('a delivered job is saved with its hint count and date',()=>{
 const storage=memoryStorage();
 assert.equal(recordDelivery(job('push-rejected',2),storage,day),true);
 assert.deepEqual(loadProgress(storage).jobs,{'push-rejected':{hints:2,at:'2026-12-07'}});
});
test('only a delivery with fewer hints replaces the saved one',()=>{
 const storage=memoryStorage();
 recordDelivery(job('push-rejected',2),storage,day);
 assert.equal(recordDelivery(job('push-rejected',3),storage,day),false);
 assert.equal(recordDelivery(job('push-rejected',2),storage,day),false);
 assert.equal(recordDelivery(job('push-rejected',0),storage,day),true);
 assert.equal(loadProgress(storage).jobs['push-rejected'].hints,0);
});
test('damaged or foreign entries are ignored instead of trusted',()=>{
 const storage=memoryStorage({'gitcraft-progress':JSON.stringify({jobs:{'push-rejected':{hints:1,at:'2026-12-07'},'<img>':{hints:0,at:'x'},'brand-colour':{hints:-1,at:'x'},'reset-hard':{hints:'2',at:'x'}}})});
 assert.deepEqual(Object.keys(loadProgress(storage).jobs),['push-rejected']);
 assert.deepEqual(loadProgress(memoryStorage({'gitcraft-progress':'not json'})).jobs,{});
});
test('blocked storage never breaks the page',()=>{
 const blocked={getItem(){throw new Error('denied');},setItem(){throw new Error('denied');},removeItem(){throw new Error('denied');}};
 assert.deepEqual(loadProgress(blocked).jobs,{});
 assert.equal(recordDelivery(job('push-rejected',0),blocked,day),false);
 assert.equal(clearProgress(blocked),false);
});
test('clearing removes every saved job',()=>{
 const storage=memoryStorage();
 recordDelivery(job('push-rejected',1),storage,day);
 assert.equal(clearProgress(storage),true);
 assert.deepEqual(loadProgress(storage).jobs,{});
});

test('a progress code moves progress and keeps the better delivery',()=>{
 const from=memoryStorage(),to=memoryStorage();
 recordDelivery(job('push-rejected',0),from,day);
 recordDelivery(job('release-tag',2),from,day);
 recordDelivery(job('release-tag',1),to,day);
 const code=exportProgress(from);
 assert.match(code,/^GC1\.[A-Za-z0-9_-]+$/);
 assert.equal(importProgress(code,to),1);
 assert.deepEqual(loadProgress(to).jobs,{'release-tag':{hints:1,at:'2026-12-07'},'push-rejected':{hints:0,at:'2026-12-07'}});
 assert.equal(importProgress(code,to),0);
});
test('a bad or hostile progress code changes nothing',()=>{
 const storage=memoryStorage();
 recordDelivery(job('push-rejected',1),storage,day);
 const hostile='GC1.'+btoa(JSON.stringify({jobs:{'<img>':{hints:0,at:'x'},'push-rejected':{hints:'0',at:'x'}}}));
 for(const code of ['','hello','GC1.%%%','GC1.'+'A'.repeat(30000),hostile])assert.ok(importProgress(code,storage)<=0,code.slice(0,12));
 assert.deepEqual(loadProgress(storage).jobs,{'push-rejected':{hints:1,at:'2026-12-07'}});
});

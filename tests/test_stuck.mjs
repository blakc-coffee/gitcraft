import test from 'node:test';
import assert from 'node:assert/strict';
import {fullAnswer,reportProblemUrl,undoneChecks} from '../gitcraft/web/playground.mjs';

const job={number:16,title:'Release v1.0 & tag it',path:[{title:'Fetch',command:'git fetch origin',done:true},{title:'Read the ticket',detail:'',done:false},{title:'Tag',command:'git tag v1.0',done:false}]};

test('the full answer is the job path, in order, with its commands',()=>{
 assert.deepEqual(fullAnswer(job),[{title:'Fetch',command:'git fetch origin'},{title:'Read the ticket',command:''},{title:'Tag',command:'git tag v1.0'}]);
 assert.deepEqual(fullAnswer({}),[]);
});
test('the problem report link prefills only the job number and title',()=>{
 const url=new URL(reportProblemUrl(job));
 assert.equal(url.origin+url.pathname,'https://github.com/blakc-coffee/gitcraft/issues/new');
 assert.deepEqual([...url.searchParams.keys()],['title']);
 assert.equal(url.searchParams.get('title'),'LL-16 Release v1.0 & tag it: problem report');
});
test('off-track: only checks that went from passing to failing are reported',()=>{
 const before=[{label:'Shared has your fix',ok:true},{label:'Page check passes',ok:false},{label:'Crew commits survive',ok:null}];
 assert.deepEqual(undoneChecks(before,[{label:'Shared has your fix',ok:false},{label:'Page check passes',ok:false},{label:'Crew commits survive',ok:false}]),['Shared has your fix']);
 assert.deepEqual(undoneChecks(before,before),[]);
 assert.deepEqual(undoneChecks(null,before),[]);
});

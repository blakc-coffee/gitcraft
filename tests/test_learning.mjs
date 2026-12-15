import test from 'node:test';
import assert from 'node:assert/strict';
import {guideSupport,jobFromLink,nextStep,parSummary} from '../gitcraft/web/playground.mjs';

test('the step guide fades with the job level; free practice always shows commands',()=>{
 assert.equal(guideSupport({incident:null}),'show');
 assert.equal(guideSupport({incident:{level:1}}),'show');
 assert.equal(guideSupport({incident:{level:2}}),'reveal');
 assert.equal(guideSupport({incident:{level:3}}),'goal');
 assert.equal(guideSupport({incident:{}}),'show');
});

test('conflict steps are marked as rescue steps, so their command is never hidden',()=>{
 const marked={'README.md':{working:'<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> z\n',staged:null,committed:'A'}};
 const state={incident:{level:3,resolved:false,path:[{title:'Pull',detail:'',command:'git pull',done:true},{title:'Push',detail:'',command:'git push',done:false}]},
  views:{you:{bare:false,head:'c1',branch:'main',tracking:'c1',files:marked,graph:{commits:[]},operation:{kind:'merge'}},origin:{bare:true,head:'c1'}}};
 const step=nextStep(state);
 assert.equal(step.title,'Fix the conflict');
 assert.equal(step.rescue,true);
 const planned=nextStep({...state,views:{...state.views,you:{...state.views.you,files:{},operation:null}}});
 assert.equal(planned.rescue,undefined);
 assert.equal(planned.command,'git push');
});

test('command count compares the learner with the model solution',()=>{
 const job={path:[{command:'git fetch origin'},{command:null},{command:'git merge origin/main'},{command:'git push'}],
  timeline:[{actor:'you',kind:'command'},{actor:'sam',kind:'command'},{actor:'you',kind:'edit'},{actor:'you',kind:'command'}]};
 assert.deepEqual(parSummary(job),{used:2,par:3,model:['git fetch origin','git merge origin/main','git push']});
 assert.deepEqual(parSummary(null),{used:0,par:0,model:[]});
});

test('job links accept the job code or id, and ignore unknown jobs',()=>{
 const jobs=[{id:'push-rejected',number:1},{id:'release-tag',number:17}];
 assert.equal(jobFromLink('?job=LL-17',jobs),'release-tag');
 assert.equal(jobFromLink('?job=ll-01',jobs),'push-rejected');
 assert.equal(jobFromLink('?job=push-rejected',jobs),'push-rejected');
 assert.equal(jobFromLink('?job=LL-99',jobs),null);
 assert.equal(jobFromLink('?utm_source=x',jobs),null);
});

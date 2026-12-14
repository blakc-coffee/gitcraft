import test from 'node:test';
import assert from 'node:assert/strict';
import {GUIDE_STEPS,guideSteps,nextStep,operationStatus} from '../gitcraft/web/playground.mjs';

const commits=[{id:'c2',parents:['c1']},{id:'c1',parents:[]}];
function lab({files={'README.md':{working:'A',staged:'A',committed:'A'}},head='c1',tracking='c1',shared='c1',graph=commits,incident=null}={}){
 return {incident,views:{you:{bare:false,head,branch:'main',tracking,trackingName:'origin/main',files,graph:{commits:graph}},origin:{bare:true,head:shared}}};
}
const file=(working,staged='A',committed='A')=>({'README.md':{working,staged,committed}});

test('the guide has the five steps of the Git loop',()=>{assert.equal(GUIDE_STEPS.length,5);});
test('a clean workspace starts at step 1, with job wording inside a job',()=>{
 assert.equal(nextStep(lab()).step,1);
 assert.match(nextStep(lab({incident:{resolved:false}})).detail,/ticket/);
});
test('an unsaved edit asks for Save before anything else',()=>{
 const step=nextStep(lab(),'README.md');
 assert.equal(step.step,2);assert.match(step.detail,/README\.md/);
});
test('saved, staged and committed work move through stage, commit and push',()=>{
 assert.deepEqual([nextStep(lab({files:file('B')})).step,nextStep(lab({files:file('B')})).command],[3,'git add README.md']);
 assert.equal(nextStep(lab({files:file('B','B')})).command,'git commit -m "Describe your change"');
 assert.equal(nextStep(lab({head:'c2'})).command,'git push');
});
test('fetched commits the branch lacks lead to a merge',()=>{
 const step=nextStep(lab({head:'c1',tracking:'c2',shared:'c2'}));
 assert.equal(step.command,'git merge origin/main');assert.match(step.detail,/1 commit /);
});
test('a moved Shared with nothing local suggests fetch',()=>{
 assert.equal(nextStep(lab({shared:'c9'})).command,'git fetch origin');
});
test('conflicts: remove the markers first, then stage the fixed file',()=>{
 const marked={'README.md':{working:'<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> origin/main\n',staged:null,committed:'A'}};
 const fixed={'README.md':{working:'x\ny\n',staged:null,committed:'A'}};
 assert.equal(nextStep(lab({files:marked})).title,'Fix the conflict');
 assert.equal(nextStep(lab({files:fixed})).command,'git add README.md');
});
test('a delivered job is shown as done past the last step',()=>{
 assert.equal(nextStep(lab({incident:{resolved:true}})).step,GUIDE_STEPS.length+1);
});
test('a successful push in the playground is celebrated, then the loop starts again',()=>{
 const pushed={...lab(),events:[{actor:'you',command:'git push',code:0}]};
 assert.equal(nextStep(pushed).title,'Shared');
 assert.equal(nextStep({...lab(),events:[{actor:'you',command:'git push',code:1}]}).step,1);
});

test('a job follows its own path and lists its own steps',()=>{
 const path=[{title:'Add the hours',detail:'Edit README.md',done:true},{title:'Stage it',detail:'Stage',command:'git add README.md',done:false},{title:'Push to Shared',detail:'Push',command:'git push',done:false}];
 const state=lab({incident:{resolved:false,path}});
 assert.deepEqual(guideSteps(state),['Add the hours','Stage it','Push to Shared']);
 assert.deepEqual(nextStep(state),{step:2,title:'Stage it',detail:'Stage',command:'git add README.md'});
 const finished=lab({incident:{resolved:false,path:path.map(step=>({...step,done:true}))}});
 assert.equal(nextStep(finished).title,'Check the job list');
 assert.equal(nextStep(lab({incident:{resolved:true,path}})).step,4);
});
test('a paused operation names itself, with continue and abort commands',()=>{
 assert.equal(operationStatus(null),null);
 const rebase=operationStatus({kind:'rebase',step:1,total:2});
 assert.equal(rebase.label,'Rebase in progress, step 1 of 2');assert.equal(rebase.continue,'git rebase --continue');assert.equal(rebase.abort,'git rebase --abort');
 assert.equal(operationStatus({kind:'cherry-pick',step:null,total:null}).label,'Cherry-pick in progress');
});
test('inside a job, conflicts and paused operations beat the planned path',()=>{
 const incident={resolved:false,path:[{title:'Fetch',detail:'',command:'git fetch origin',done:true},{title:'Rebase',detail:'',command:'git rebase origin/main',done:false},{title:'Push',detail:'',command:'git push',done:false}]};
 const marked={'README.md':{working:'<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> z\n',staged:null,committed:'A'}};
 const state=files=>{const value=lab({files,incident});value.views.you.operation={kind:'rebase',step:1,total:2};return value;};
 const fix=nextStep(state(marked));assert.equal(fix.title,'Fix the conflict');assert.equal(fix.step,2);assert.match(fix.detail,/git rebase --abort/);
 const stage=nextStep(state({'README.md':{working:'x\n',staged:null,committed:'A'}}));assert.equal(stage.command,'git add README.md');assert.match(stage.detail,/git rebase --continue/);
 const finish=nextStep(state(file('A')));assert.equal(finish.title,'Finish the rebase');assert.equal(finish.command,'git rebase --continue');
 const plain=lab({incident});assert.equal(nextStep(plain).command,'git rebase origin/main');
});
test('in free play a staged merge resolution points to merge --continue',()=>{
 const value=lab({files:file('B','B')});value.views.you.operation={kind:'merge',step:null,total:null};
 assert.equal(nextStep(value).command,'git merge --continue');
});

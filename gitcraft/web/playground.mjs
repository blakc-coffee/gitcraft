// Compare observed native refs; different commit IDs never imply ancestry.
export function compareWorkspaces(views, branch='main') {
 const branches=[...new Set(Object.values(views).flatMap(view=>view.graph.refs.filter(ref=>ref.name.startsWith('refs/heads/')).map(ref=>ref.name.slice(11))))].sort((a,b)=>a==='main'?-1:b==='main'?1:a.localeCompare(b));
 if(!branches.includes(branch))branch=branches[0]||'main';
 const tip=(view,name)=>view?.graph.refs.find(ref=>ref.name===name)?.target||null;
 const shared=tip(views.origin,'refs/heads/'+branch);
 const commit=(view,id)=>({id,message:id?(view?.graph.commits.find(node=>node.id===id)?.message||'Details outside the visible history'):'No branch here'});
 const copies=['you','sam','origin'].filter(actor=>views[actor]).map(actor=>{
  const view=views[actor],id=tip(view,'refs/heads/'+branch),remembered=actor==='origin'?null:tip(view,'refs/remotes/origin/'+branch);
  const relation=!id?'missing':!shared?'unpublished':id===shared?'same':'different';
  const memory=!remembered?'unknown':!shared?'removed':remembered===shared?'same':'different';
  const files=view.bare?[]:Object.entries(view.files).filter(([,file])=>file.working!==file.staged||file.staged!==file.committed).map(([name,file])=>({name,conflict:file.staged===null,working:file.working!==file.staged,staged:file.staged!==null&&file.staged!==file.committed}));
  return {actor,branch:view.branch,commit:commit(view,id),relation,remembered:commit(view,remembered),memory,files};
 });
 const you=copies.find(copy=>copy.actor==='you'),sam=copies.find(copy=>copy.actor==='sam');
 let summary;
 if(!shared)summary=`${branch} is not published to Shared. A push shares committed work, not working-file edits.`;
 else if(you?.relation==='same'&&sam?.relation==='same')summary=`All three ${branch} branches point to the same commit. Uncommitted work can still differ.`;
 else if(you?.relation==='same'&&sam?.relation==='different')summary=`Your ${branch} matches Shared. Dohn Joe’s ${branch} points to a different commit. Pushing does not update Dohn Joe’s files.`;
 else if(sam?.relation==='same'&&you?.relation==='different')summary=`Dohn Joe’s ${branch} matches Shared. Your ${branch} points to a different commit. Fetching and merging are separate steps.`;
 else summary=`These ${branch} branch positions differ. Different commits do not tell you which is ahead; inspect History before combining work.`;
 return {branch,branches,copies,summary};
}
export function fileState(file) {
  if (file.staged === null) return {conflict:true,working:true,prepared:false,label:'Needs a merge'};
  const working=file.working!==file.staged, prepared=file.staged!==file.committed;
  return {working,prepared,conflict:false,label:working&&prepared?'Changed again':working?'Changed':prepared?'Prepared':'Unchanged'};
}
export function counts(view) {
  if(view.bare)return {working:0,prepared:0,conflicts:0};
  return Object.values(view.files).reduce((all,file)=>{const value=fileState(file);all.working+=Number(value.working);all.prepared+=Number(value.prepared);all.conflicts+=Number(value.conflict);return all;},{working:0,prepared:0,conflicts:0});
}
export function shortRef(name){return name.replace(/^refs\/heads\//,'').replace(/^refs\/remotes\//,'');}
export function graphLayout(commits) {
  const pending=new Map(),positions=new Map();let highest=0;
  function free(){let lane=0;while([...pending.values()].includes(lane))lane++;return lane;}
  commits.forEach((commit,index)=>{
    const lane=pending.has(commit.id)?pending.get(commit.id):free();
    pending.delete(commit.id);highest=Math.max(highest,lane);
    positions.set(commit.id,{x:80+lane*280,y:80+index*112});
    commit.parents.forEach((parent,number)=>{
      if(!pending.has(parent)){const next=number===0&&![...pending.values()].includes(lane)?lane:free();pending.set(parent,next);highest=Math.max(highest,next);}
    });
  });
  const edges=[];
  commits.forEach(commit=>commit.parents.forEach(parent=>{if(positions.has(parent))edges.push({from:commit.id,to:parent,start:positions.get(commit.id),end:positions.get(parent)});}));
  return {positions,edges,width:Math.max(380,highest*280+350),height:Math.max(300,commits.length*112+80)};
}
const signature=view=>JSON.stringify(view.graph.refs.map(ref=>[ref.name,ref.target]).sort((a,b)=>a[0].localeCompare(b[0])));
export function effects(before,after,actor) {
  const a=before.views[actor],b=after.views[actor];
  const files=Object.keys(a.files||{});
  return {working:!b.bare&&files.some(name=>a.files[name].working!==b.files[name].working),prepared:!b.bare&&files.some(name=>a.files[name].staged!==b.files[name].staged),history:signature(a)!==signature(b)||a.head!==b.head,shared:!!after.views.origin&&signature(before.views.origin)!==signature(after.views.origin)};
}
export function explain(before,after,actor,kind,code=0) {
  const changed=effects(before,after,actor),current=after.views[actor],total=counts(current);
  if(code!==0)return total.conflicts?'Both lines of work are still here. Git needs you to edit the highlighted file, prepare the result, then save a snapshot. Undo is available.':'Git could not complete that action. Your playground is still available. Open the response for details, or undo the last action.';
  if(kind==='edit')return changed.working?'Your working file changed. The prepared version and saved snapshots stayed the same.':'The file was saved. Its content was already the same.';
  if(kind==='stage')return changed.prepared?'This file’s current content is prepared for a snapshot. Editing it again will not change that prepared copy.':'The prepared content already matches this file.';
  if(kind==='unstage')return 'The file is no longer prepared. Your working edits are kept.';
  if(kind==='commit')return changed.history?'A new snapshot was saved and your current branch moved to it. Other workspaces did not update.':'No new snapshot was needed.';
  if(kind==='fetch')return changed.history?'New shared history is now known in this workspace. Fetch did not change your working files.':'Your remembered shared history is already up to date. Working files stayed the same.';
  if(kind==='push')return changed.shared?'Your saved work reached Shared. The other person’s working files did not change automatically.':'Shared already has the commits you sent.';
  if(kind==='branch')return 'You are now on another branch: a name pointing to a saved snapshot. This is still the same workspace.';
  if(kind==='switch')return 'Your active branch changed. Git kept or updated files according to the actual repository state.';
  if(kind==='merge')return changed.history?'The selected line of work was combined into your current branch. Inspect the graph and files to see the result.':'That work is already included in your current branch.';
  if(kind==='teammate')return 'Dohn Joe shared an entrance update. Your own files and remembered shared history have not refreshed automatically.';
  return 'Git completed the action. Select a snapshot or inspect the files to explore the result.';
}
export function commandFeedback(before,after,actor,command,result) {
 const current=after.views[actor],previous=before.views[actor],total=counts(current);
 // checkout is the older spelling of switch: explain both the same way.
 const words=command.trim().split(/\s+/),verb=words[1]==='checkout'?'switch':words[1],output=String(result.output||'');
 const message=(summary,hint='',tone='info',next='')=>({summary,hint,tone,...(next?{command:next}:{})});
 const changed=version=>Object.keys(current.files||{}).filter(name=>previous.files[name]?.[version]!==current.files[name][version]);
 const names=files=>files.join(', ');
 const conflicts=Object.keys(current.files||{}).filter(name=>current.files[name].staged===null);
 if(result.requestStatus!==undefined){
  if(result.requestStatus===0||result.requestStatus>=500)return message('The command’s outcome could not be confirmed.','It may have run. Reconnect and inspect with git status before retrying.','error');
  if(result.requestStatus===401)return message('Your practice session ended.','It was idle, or the server restarted. Your saved progress is still in this browser. Select Reconnect to start a fresh session.','error');
  if(result.requestStatus===403)return message('This page needs to reconnect.','Open GitCraft through its usual address, then refresh.','error');
  const rejectedBeforeGit=/No command ran|Enter a Git command under|Use a single-line|Close the quoted command|This is a Git console|supports up to 12 branches|Choose an editable collaborator|Expected a small JSON request/i.test(output);
  return message(result.requestStatus===400&&rejectedBeforeGit?'GitCraft did not run this command.':'The request could not be completed.',rejectedBeforeGit?output:output+' Inspect with git status before retrying.',rejectedBeforeGit?'info':'error',rejectedBeforeGit?result.suggestion:'');
 }
 if(result.code!==0){
  const paused={rebase:'rebase','cherry-pick':'cherry-pick',revert:'revert'}[verb];
  if(conflicts.length&&paused)return message(`The ${paused} stopped at a conflict in ${names(conflicts)}.`,`Fix the file and save it, run git add ${conflicts.join(' ')}, then git ${paused} --continue. To go back to how things were before, run git ${paused} --abort.`);
  if(conflicts.length&&verb==='stash')return message(`Your stashed edits conflict with ${names(conflicts)}.`,`Fix the file and save it, then run git add ${conflicts.join(' ')}. Git kept the stash, so after that run git stash drop. Undo puts everything back as it was.`,'info',`git add ${conflicts.join(' ')}`);
  if(conflicts.length&&(verb==='merge'||verb==='pull'))return message(`Resolve the merge in ${names(conflicts)} before continuing.`,`Nothing was resolved for you. Fix the file and save it, run git add ${conflicts.join(' ')}, then git merge --continue. To call the merge off, run git merge --abort.`);
  if(conflicts.length)return message(`Resolve the merge in ${names(conflicts)} before continuing.`,`Edit the file, stage the resolved content, then inspect with git status. Nothing was resolved for you.`);
  if(verb==='commit'&&!total.prepared&&previous.head===current.head&&/nothing to commit|no changes added to commit|nothing added to commit/i.test(output)){
   return total.working?message('No commit was created. Your saved edits are not staged.','Review them with git diff, then use git add on the files you want to commit.'):message('No commit was created because there is no staged change.','Use git status to inspect this workspace. You can edit a file when you have a change to make.');
  }
  if(verb==='push'&&/non-fast-forward|fetch first/i.test(output))return message('Shared rejected this push because the histories need to be reconciled.','Run git fetch origin, then inspect git log --oneline --graph --all before choosing how to combine the work.');
  if(verb==='push'&&/no upstream branch/i.test(output))return message('This branch has no default destination for git push.',`To publish this branch to Shared, use git push -u origin ${current.branch}.`);
  if((verb==='switch'||verb==='branch')&&/already exists/i.test(output))return message('That branch name already exists in this workspace.','Use git branch to inspect the names before choosing one.');
  if(verb==='switch'&&/would be overwritten/i.test(output))return message('Git blocked the switch to protect local edits.','Review git diff and git diff --staged before deciding what to keep.');
  if(verb==='switch'&&/invalid reference|not a valid reference|did not match any/i.test(output))return message('Git could not find that branch in this workspace.','Use git branch to see the local branch names.');
  if(/would be overwritten|unstaged changes|uncommitted changes|local changes/i.test(output)&&['pull','merge','rebase','cherry-pick','revert'].includes(verb))return message(`Git stopped the ${verb} so it would not overwrite your uncommitted edits.`,`Put them aside with git stash, run the ${verb} again, then bring them back with git stash pop. Or commit them first.`,'info','git stash');
  if(verb==='stash'&&/would be overwritten|local changes/i.test(output))return message('Git did not bring the stash back, because it would overwrite your current edits.','Commit your current edits first, for example with git commit -am "Save my edits", then run git stash pop again.','info','git commit -am "Save my edits"');
  if(verb==='tag'&&/already exists/i.test(output)){
   const name=words.find(word=>/^v\d/.test(word))||'v1.0',parts=name.slice(1).split('.').map(Number);while(parts.length<3)parts.push(0);parts[2]+=1;
   const next='v'+parts.join('.');
   return message(`The tag ${name} already exists.`,`A tag is a fixed name others may already use, so never move it. Make a new version such as ${next} instead.`,'info',command.trim().replace(name,next));
  }
  if(verb==='merge'&&/not something we can merge/i.test(output)){
   const remote=/^origin\//.test(words[2]||'');
   return message(`Git does not know ${words[2]||'that name'} in this workspace.`,remote?'Remote branches appear after git fetch origin. Fetch, then merge again.':'Check the spelling against the list from git branch.','info',remote?'git fetch origin':'git branch');
  }
  if(verb==='merge'&&words[2]==='--continue'&&/no merge in progress|There is no merge/i.test(output))return message('There is no merge to continue.','Use git status to inspect the current state.','info','git status');
  if(verb==='merge'&&words[2]==='--abort'&&/no merge to abort|MERGE_HEAD missing/i.test(output))return message('There is no in-progress merge to abort.','Use git status to inspect the current state.');
  return message('Git reported an error. Read its response above before choosing the next step.','Use git status to inspect the actual workspace. No retry runs automatically.','error');
 }
 if(verb==='status'){
  const summary=`${total.working} file(s) with unstaged edits; ${total.prepared} with staged changes.`;
  return message(summary,conflicts.length?`${names(conflicts)} needs a merge resolution.`:result.hasDraft?'Your browser draft is not saved yet. Git can only inspect saved files.':total.working?'Use git diff to review the unstaged lines.':total.prepared?'Use git diff --staged to review what a commit would contain.':'Working files and staging match the current commit. This does not check Shared for new work.');
 }
 if(verb==='diff'){
  const staged=words.includes('--staged')||words.includes('--cached');
  if(result.hasDraft)return message('Git compared saved file content. Your unsaved browser draft is excluded.','Save file when you want Git to inspect that draft.');
  if(!output.trim())return message(staged?'Staging matches the current commit.':'Saved working files match staging.',!staged&&total.prepared?'There are still staged changes. Inspect them with git diff --staged.':'No differences were reported for this comparison.');
  return message(staged?'Compared staging with the current commit.':'Compared saved working files with staging.','+ marks added lines; - marks removed lines. This command did not edit files.');
 }
 if(verb==='add'){
  const files=changed('staged');
  return message(files.length?`Staged ${names(files)}.`:'The staging content was already the same.','No commit was created. Use git diff --staged to review what is prepared.');
 }
 if(verb==='restore'){
  const staged=words[2]==='--staged',files=changed(staged?'staged':'working');
  if(staged)return message(files.length?`Unstaged ${names(files)}.`:'The selected staging content already matched the commit.',changed('working').length?'Inspect the working files with git diff.':'Working-file edits were kept. Use git diff to review them.');
  return message(files.length?`Replaced the saved working content of ${names(files)} with its staged version.`:'The selected working content already matched staging.',total.prepared?'Staged changes still remain. Inspect git diff --staged.':'No commit was created or published.');
 }
 if(verb==='commit')return message(previous.head!==current.head?`Created local commit ${current.head.slice(0,7)} on ${current.branch||'detached HEAD'}.`:'HEAD did not move. Inspect git log --oneline.',`${total.working?`${total.working} file(s) still have unstaged edits outside this commit. `:''}Committing does not publish to Shared or update the other workspace.`);
 if(verb==='fetch'){
  const refs=view=>JSON.stringify(view.graph.refs.filter(ref=>ref.name.startsWith('refs/remotes/')).map(ref=>[ref.name,ref.target]).sort());
  return message(refs(previous)!==refs(current)?'Updated this workspace’s remembered Shared refs.':'No remembered Shared ref moved.',previous.head===current.head&&!changed('working').length?'Your current branch and working files were not merged. Open Compare or History to inspect the received work.':'Inspect the branch and files before continuing.');
 }
 if(verb==='push'&&!effects(before,after,actor).shared&&/Everything up-to-date/i.test(output))return message('Nothing to push: Shared already has every commit on this branch.',total.prepared||total.working?'Your edits are not committed yet. Stage and commit them, then push.':'Make a change and commit it first, then push.','info',total.prepared?'git commit -m "Describe your change"':total.working?'git status':'');
 if(verb==='push')return message(effects(before,after,actor).shared?'Published committed work to Shared.':'Shared’s observed branch positions did not change.','The other workspace’s files do not update automatically. Open Compare to see the separate copies.');
 if(verb==='switch')return message(previous.branch!==current.branch?`Now working on ${current.branch||'detached HEAD'}.`:`Already on ${current.branch}.`,words[2]==='-c'||words[2]==='-b'?'Created a local branch. Nothing was published to Shared.':'Use git status to inspect the branch and files before editing.');
 if(verb==='branch')return message(effects(before,after,actor).history?`Created a local branch; stayed on ${current.branch}.`:`Listed local branches. You are on ${current.branch}.`,'A branch name is local until you publish it.');
 if(verb==='merge'&&words[2]==='--abort')return message('Stopped the in-progress merge.','Inspect git status before continuing. Nothing was published to Shared.');
 if(verb==='merge')return message(previous.head!==current.head?'Your branch now includes the selected line of work.':'No merge was needed; your branch already contains that work.','Nothing was pushed. Inspect git log --oneline --graph --all to check the result.');
 if(verb==='log'||verb==='show'||verb==='remote')return message(verb==='log'?'Displayed commits known in this workspace.':verb==='show'?'Displayed the requested saved content.':'Displayed configured remote locations.','This only inspected the repository. No files changed or remote work was fetched.');
 return message('Git completed the command.','Read its response above and inspect the result before continuing.');
}
export const helpTopics={
  files:{title:'Working files',text:'These are the files in this person’s own copy of the project. Edit them freely. Saving a file does not create a Git snapshot.',command:'git diff'},
  stage:{title:'Prepare a change',text:'Preparing, or staging, chooses the current contents for the next snapshot. Later edits stay separate until you prepare again.',command:'git add index.html'},
  commit:{title:'Save a snapshot',text:'A commit records the prepared content and a message. The circles in the graph are actual commits. A commit stays local until shared.',command:'git commit -m "Update book list"'},
  branch:{title:'Try a different line of work',text:'A branch is a name pointing to a commit. Create one, make a change and save a snapshot. Switch back to see the original line of work.',command:'git switch -c idea'},
  shared:{title:'Exchange changes',text:'Fetch receives shared commits. Merge combines a selected line into your current branch. Push sends saved commits. Neither person’s files update by magic.',command:'git fetch origin'},
  undo:{title:'A safe place to experiment',text:'Undo restores this whole playground to before the last saved action, including Dohn Joe and Shared. It is a playground feature, not a Git command. Unsaved editor drafts are kept.',command:''}
};

export const commandCatalog=[
 {id:'status',group:'Inspect',summary:'See what changed in this workspace.',when:'Start here when you want to know your branch, unstaged edits and staged changes.',changes:'Nothing. This only reads the current repository.',stays:'Files, staging, commits and Shared stay as they are.',note:'Ahead/behind information uses your last fetched remote-tracking branch; it does not contact Shared.',examples:[['git status','Read the state of your working files and staging area.'],['git status -s','The short form: one line per changed file.']]},
 {id:'diff',group:'Inspect',summary:'Read the actual lines that changed.',when:'Before staging or committing, check exactly what you are about to keep.',changes:'Nothing. A diff is a comparison, not an edit.',stays:'Your file content, staging and saved commits stay unchanged.',note:'An empty git diff can mean your changes are already staged. Check git diff --staged too.',examples:[['git diff','Compare working files with staging. + means an added line; - means a removed line.'],['git diff --staged','Compare staged content with the last commit.']]},
 {id:'log',group:'Inspect',summary:'Look through saved commits.',when:'Find out what has already been committed in this workspace.',changes:'Nothing. Reading history does not fetch new work.',stays:'Working files and branch positions stay unchanged.',note:'Other people’s newer commits appear only after your workspace receives them.',examples:[['git log --oneline','Show one compact line per commit.'],['git log --oneline --graph --all','Show known branches and how their commits connect.'],['git log --graph','Draw the current branch’s history as a graph.']]},
 {id:'show',group:'Inspect',summary:'Inspect a saved commit or a file inside it.',when:'You want to read an earlier saved version without switching branches.',changes:'Nothing. This displays content rather than replacing your working file.',stays:'Your current edits, staging and branch are kept.',examples:[['git show HEAD','Inspect the latest commit and its patch.'],['git show HEAD:README.md','Read README.md as saved in the current commit.']]},
 {id:'add',group:'Save work',summary:'Choose saved file content for the next commit.',when:'You reviewed an edit and want to include its current content in a commit.',changes:'The staging area receives the selected file content.',stays:'Your working file stays editable. No commit is created or pushed.',note:'If you edit the file again, those later edits are not staged until you add it again.',examples:[['git add README.md','Stage the current saved content of README.md.'],['git add .','Stage every changed file at once. git add -A and git add --all do the same here. Check git status first so nothing slips in.']]},
 {id:'commit',group:'Save work',summary:'Save staged content as a local snapshot.',when:'The staging area contains a change you want to keep with a useful message.',changes:'A new commit is created and your current branch moves to it.',stays:'Unstaged edits stay outside this commit. Shared and Dohn Joe’s workspace do not update.',note:'Saving a file is not committing it. A commit records the staging area, not every working-file edit.',examples:[['git commit -m "Update reading club"','Replace the message with a short description of your own change.'],['git commit -am "Fix the typo"','Stage every changed tracked file and commit it in one step. git commit -a -m works too.'],['git commit --amend -m "Fix the typo"','Replace your last commit with the staged content and a new message. Only do this before you push.']]},
 {id:'restore',group:'Save work',summary:'Unstage a file, or replace its working edits.',when:'You staged something too soon, or deliberately want to discard working-file changes.',changes:'With --staged, the index is reset to the last commit for this file. Without it, the working file is restored from staging.',stays:'Unstaging keeps your working edits. Neither form creates a commit.',note:'git restore README.md overwrites that file’s working edits. Read the diff first; this is different from simply unstaging.',examples:[['git restore --staged README.md','Unstage README.md while keeping its working edits.'],['git restore README.md','Discard working edits by replacing them with the staged file content.']]},
 {id:'branch',group:'Branch',summary:'List branches or create a name for a line of work.',when:'You want to inspect branch names or mark a separate idea.',changes:'Listing changes nothing. Creating a branch adds a name at your current commit.',stays:'Creating with git branch does not switch your current branch or make a separate folder.',examples:[['git branch','List local branches; * marks the current one.'],['git branch book-list','Create book-list at your current commit without switching to it.'],['git branch -m events-page','Rename the branch you are on.']]},
 {id:'switch',group:'Branch',summary:'Choose the branch you are working on.',when:'You want to work on another idea or return to main.',changes:'The active branch changes. Git updates working files as needed and protects incompatible local edits.',stays:'Other workspaces and Shared stay unchanged.',note:'A branch is a name pointing to a commit, not another person’s workspace.',examples:[['git switch -c book-list','Create book-list at the current commit and switch to it.'],['git switch main','Return to your existing main branch.']]},
 {id:'checkout',group:'Branch',summary:'The older command for switching branches.',when:'You follow a guide or a teammate that still uses checkout.',changes:'Like git switch: the active branch changes, and -b creates the branch first.',stays:'Other workspaces and Shared stay unchanged.',note:'checkout also restores files and visits old commits, which is easy to mix up. GitCraft accepts it for branches only; use git restore for files and git show for old commits.',examples:[['git checkout main','Switch to your existing main branch.'],['git checkout -b book-list','Create book-list at the current commit and switch to it.']]},
 {id:'rebase',group:'Branch',summary:'Replay your commits on top of another branch.',when:'Your team wants a straight history, or your branch is behind and you want your work to sit on top of the latest commits.',changes:'Git creates new copies of your commits on top of the target and moves your branch to them. It may stop at a conflict for you to resolve.',stays:'The original commits stay reachable through git reflog until Git cleans them up. Shared is not changed until you push.',note:'Rebasing rewrites your commits. Only rebase work you have not shared yet, or agree it with your team first.',examples:[['git rebase origin/main','Replay your local commits after the latest Shared main.'],['git rebase --continue','After resolving and staging a conflict, carry on.'],['git rebase --abort','Stop and put everything back as it was before the rebase.']]},
 {id:'cherry-pick',group:'Branch',summary:'Copy one commit onto your current branch.',when:'You need a single fix from another branch without merging everything else.',changes:'A new commit with the same change is created on your current branch.',stays:'The original commit and its branch stay where they are.',note:'The copy gets a new commit id. Merging both branches later can show the same change twice in history.',examples:[['git cherry-pick a1b2c3d','Copy the commit a1b2c3d onto your branch. Use a real id from git log --oneline.'],['git cherry-pick --abort','Give up a cherry-pick that stopped at a conflict.']]},
 {id:'remote',group:'Collaborate',summary:'See where this repository sends and receives work.',when:'You want to understand what origin refers to.',changes:'The example only lists configured remote names and locations.',stays:'It does not connect, fetch, push or change files.',note:'origin is a conventional name for a remote, not a special global Git server. In this playground it points to Shared.',examples:[['git remote -v','List the configured fetch and push locations.']]},
 {id:'fetch',group:'Collaborate',summary:'Receive shared history without changing your files.',when:'You want your workspace to learn about commits published to Shared.',changes:'Git receives remote objects and updates remote-tracking names such as origin/main.',stays:'Your active local branch and working files are not merged or switched.',note:'Fetch is not merge. Seeing origin/main move does not mean its changes are in your own main yet.',examples:[['git fetch origin','Refresh what this workspace knows about Shared.']]},
 {id:'merge',group:'Collaborate',summary:'Bring another line of work into your current branch.',when:'You are ready to combine known commits with the branch you are on.',changes:'Git may fast-forward your branch, make a merge commit, or pause for you to resolve conflicts.',stays:'Nothing is pushed automatically. Merging does not fetch newer remote work.',note:'If Git reports a conflict, edit the conflicted file yourself, stage the result and commit. Do not blindly remove someone’s changes.',examples:[['git merge origin/main','Combine the last fetched shared main into your current branch.'],['git merge book-list','Combine your existing local book-list branch into the branch you are on.'],['git merge --continue','Finish a merge after you fixed and staged every conflicted file.'],['git merge --abort','Try to stop an in-progress merge and return to its pre-merge state.']]},
 {id:'push',group:'Collaborate',summary:'Publish local commits to Shared.',when:'You have committed work and want another workspace to receive it.',changes:'Git sends commits and updates the destination branch if the push is accepted.',stays:'Dohn Joe’s working files do not update automatically. Uncommitted edits are not sent.',note:'A rejected push can mean Shared has commits you do not have yet. Inspect, fetch and combine the work instead of overwriting it.',examples:[['git push','Push the current branch to its configured upstream.'],['git push -u origin book-list','Publish the local book-list branch and configure its upstream.'],['git push --force-with-lease','Overwrite Shared only if it still matches what you last fetched. Plain --force overwrites whatever is there, including a teammate’s work.']]},
 {id:'reflog',group:'Undo & recover',summary:'List where your branch and HEAD have been.',when:'Work seems lost after a reset, a rebase or a branch switch, and you need its commit id.',changes:'Nothing. It only reads your local record of recent positions.',stays:'Files, staging, commits and Shared stay unchanged.',note:'The reflog is local to your copy. It cannot show commits that only ever existed in someone else’s copy.',examples:[['git reflog','Show recent positions such as HEAD@{1}, newest first.']]},
 {id:'reset',group:'Undo & recover',summary:'Move your branch to another commit.',when:'You want to undo local commits, or return to a position you found in git reflog.',changes:'--soft moves only the branch, so changes stay staged. --mixed also unstages them. --hard also overwrites your working files.',stays:'Shared is not changed. Commits you move away from stay reachable through git reflog for a while.',note:'--hard throws away uncommitted edits for good. Do not reset commits you already pushed; use git revert for shared history.',examples:[['git reset --soft HEAD~1','Undo your last commit but keep its changes staged.'],['git reset --hard HEAD@{1}','Go back to where HEAD was one step ago, for example after a mistaken reset.']]},
 {id:'revert',group:'Undo & recover',summary:'Add a commit that undoes an earlier one.',when:'A bad commit is already on Shared and other people may have it.',changes:'A new commit is created that reverses the chosen commit’s changes.',stays:'History is not rewritten. The bad commit stays in history, which is safe for teammates.',note:'Revert is the safe undo for shared work. Reset rewrites history and would surprise anyone who already has the commit.',examples:[['git revert --no-edit a1b2c3d','Undo commit a1b2c3d with a new commit. Use a real id from git log --oneline.'],['git revert --abort','Give up a revert that stopped at a conflict.']]},
 {id:'stash',group:'Undo & recover',summary:'Put unfinished edits aside for a moment.',when:'You need a clean working folder to pull, switch or test something, but you are not ready to commit.',changes:'Your uncommitted edits are saved on the stash and your files return to the last commit.',stays:'Commits, branches and Shared are unchanged.',note:'A stash is local and easy to forget. Use git stash list, then git stash pop to bring the edits back.',examples:[['git stash push -m "half-done footer"','Save your uncommitted edits with a note.'],['git stash list','See what you have put aside.'],['git stash pop','Bring back the most recent stash and remove it from the list.']]},
 {id:'tag',group:'Collaborate',summary:'Give one commit a permanent name, such as a release.',when:'You release a version and need to find that exact commit again later.',changes:'A tag is created on your current commit (or the one you name). It stays local until you push it.',stays:'Branches keep moving as people commit; the tag stays on its commit. Files and Shared are unchanged.',note:'git push does not send tags. Push each one by name. Never move a tag that others may have built from; make a new version instead. GitCraft accepts release names like v1.0.',examples:[['git tag v1.0','Tag the commit you are on as v1.0.'],['git tag -a v1.0 -m "Launch"','Create an annotated tag with a message.'],['git push origin v1.0','Publish the tag to Shared.'],['git tag','List your tags.']]},
 {id:'init',group:'Start a project',referenceOnly:true,summary:'Start Git tracking in an existing folder.',when:'You have files locally and want to create a Git repository for them.',changes:'Git creates repository metadata in a .git directory.',stays:'Existing files are not automatically staged, committed or uploaded.',note:'GitCraft has already created its practice repositories. Try this during the real-Git setup task, outside this playground.',examples:[['git init','Initialize a repository in your current folder.']]},
 {id:'clone',group:'Start a project',referenceOnly:true,summary:'Create your own local copy of a repository.',when:'You want to start working on a project that already has a Git repository.',changes:'Git creates a local repository, receives history and normally checks out a working copy.',stays:'Your future file edits and commits remain local until you share them.',note:'Your copy and Dohn Joe’s copy are already cloned in GitCraft. Repository URLs and authentication are covered in real-Git practice.',examples:[['git clone <repository-url>','Replace the placeholder with a repository you are authorized to access.']]},
 {id:'pull',group:'Collaborate',summary:'Fetch and then integrate remote work.',when:'You deliberately want to receive and integrate changes in one operation.',changes:'Git fetches, then integrates according to the chosen options and branch configuration, such as merge or rebase.',stays:'It does not publish your commits or update someone else’s working folder.',note:'pull is fetch plus merge (or rebase) in one step. Running git fetch first lets you inspect what arrived before you combine it.',examples:[['git pull','Fetch Shared and merge its branch into yours.'],['git pull --rebase','Fetch Shared, then replay your local commits on top of it for a straight history.']]}
].map(command=>({...command,name:'git '+command.id,docs:'https://git-scm.com/docs/git-'+command.id}));

// "Still stuck?" after the last hint: the job's own path as the full answer, and a prefilled issue link.
export const jobCode=job=>`LL-${String(job.number).padStart(2,'0')}`;
// Guide support fades with the job's level: commands shown (Starter), behind a button (Core), goal only (Advanced).
// Free practice always shows commands.
export function guideSupport(state){const level=state?.incident?.level||1;return !state?.incident||level<=1?'show':level===2?'reveal':'goal';}
// Command count against the model solution, shown only after delivery: information, not a score.
export function parSummary(job){
 const used=(job?.timeline||[]).filter(entry=>entry.actor==='you'&&entry.kind==='command').length;
 const model=(job?.path||[]).map(step=>step.command).filter(Boolean);
 return {used,par:model.length,model};
}
// Shareable job links: ?job=LL-05 or ?job=<id>. Returns the job id, or null.
export function jobFromLink(search,jobs){
 const wanted=new URLSearchParams(search).get('job');if(!wanted)return null;
 const job=(jobs||[]).find(item=>item.id===wanted||jobCode(item).toLowerCase()===wanted.toLowerCase());
 return job?job.id:null;
}
export function fullAnswer(job){return (job?.path||[]).map(step=>({title:step.title,command:step.command||''}));}
// The issue title names the job only: no session id, workspace content or other personal data.
export function reportProblemUrl(job){return 'https://github.com/blakc-coffee/gitcraft/issues/new?title='+encodeURIComponent(`${jobCode(job)} ${job.title}: problem report`);}
// The board's rule for the recommended next job: the first unfinished one in the server's
// learning-path order (level, then number). A job delivered in an earlier session counts as
// finished until it is taken again (status "new" plus saved progress).
export function recommendedJob(jobs,saved={}){return (jobs||[]).find(job=>!(job.status==='resolved'||(job.status==='new'&&saved[job.id])))||null;}
// Off-track: outcome checks that were passing before the learner's last action and fail after it.
export function undoneChecks(before,after){
 const was=new Map((before||[]).map(check=>[check.label,check.ok]));
 return (after||[]).filter(check=>was.get(check.label)===true&&check.ok===false).map(check=>check.label);
}

// Step guide: the five-step Git loop and which step the learner is on, read from repository state only.
// It never names a job's specific fix (that is what the job's hints are for), only the next Git move.
export const GUIDE_STEPS=['Read the task','Change a file and save it','Stage the change','Commit it','Share it'];
// A job brings its own path (server marks each step done from the learner's events); free play uses the Git loop.
export function guideSteps(state){return state.incident?.path?.length?state.incident.path.map(step=>step.title):GUIDE_STEPS;}
const MARKER=/^(<{7}|={7}|>{7})( |$)/m;
function reachable(commits,from){const parents=new Map(commits.map(c=>[c.id,c.parents])),seen=new Set(),todo=from?[from]:[];while(todo.length){const id=todo.pop();if(seen.has(id)||!parents.has(id))continue;seen.add(id);todo.push(...parents.get(id));}return seen;}
function unique(commits,from,minus){const base=reachable(commits,minus);return [...reachable(commits,from)].filter(id=>!base.has(id)).length;}
// A merge, rebase, cherry-pick or revert that Git paused (view.operation, read from .git by the server).
const OPERATION_NAMES={merge:'Merge',rebase:'Rebase','cherry-pick':'Cherry-pick',revert:'Revert'};
export function operationStatus(operation){
 if(!operation)return null;
 const counted=operation.step&&operation.total?`, step ${operation.step} of ${operation.total}`:'';
 return {label:`${OPERATION_NAMES[operation.kind]||operation.kind} in progress${counted}`,continue:`git ${operation.kind} --continue`,abort:`git ${operation.kind} --abort`};
}
// Conflicts and paused operations come before any planned step: finish or abort them first.
function conflictStep(you,step){
 const operation=you.operation,conflicted=Object.entries(you.files).filter(([,f])=>fileState(f).conflict).map(([n])=>n);
 if(conflicted.length){
  const marked=conflicted.filter(n=>MARKER.test(you.files[n].working));
  if(marked.length)return {rescue:true,step:step(2),title:'Fix the conflict',detail:`Open ${marked[0]}. Keep the lines you want, delete every <<<<<<<, ======= and >>>>>>> marker line, then press Save file.${operation?` To call it off instead, run git ${operation.kind} --abort.`:''}`};
  return {rescue:true,step:step(3),title:'Mark the conflict as fixed',detail:operation?`The markers are gone. Stage the fixed file, then run git ${operation.kind} --continue.`:'The markers are gone. Stage the fixed file, then commit to finish the merge.',command:`git add ${conflicted.join(' ')}`};
 }
 if(operation)return {rescue:true,step:step(4),title:`Finish the ${operation.kind}`,detail:`Every conflict is staged. Continue finishes it${operation.kind==='rebase'?' and moves on to the next commit, if there is one':''}. git ${operation.kind} --abort goes back to how things were before it started.`,command:`git ${operation.kind} --continue`};
 return null;
}
export function nextStep(state,unsavedFile=null){
 const you=state.views.you,job=state.incident,shared=state.views.origin;
 if(job?.resolved)return {step:guideSteps(state).length+1,title:'Job delivered',detail:'Every check on Shared passes. Read the job report, or take another job from the board.'};
 if(job?.path?.length){
  const at=job.path.findIndex(step=>!step.done);
  const stuck=conflictStep(you,()=>at<0?job.path.length:at+1);
  if(stuck)return stuck;
  if(at<0)return {rescue:true,step:job.path.length,title:'Check the job list',detail:'You did every step, but a check on the left is not ticked yet. Read which one, fix it in your workspace, then commit and push again.',command:'git status'};
  const step=job.path[at];
  return {step:at+1,title:step.title,detail:step.detail,...(step.command?{command:step.command}:{})};
 }
 const files=Object.entries(you.files),commits=you.graph.commits;
 const stuck=conflictStep(you,number=>number);
 if(stuck)return stuck;
 if(unsavedFile)return {step:2,title:'Save your edit',detail:`Press Save file (or Ctrl+S). Git only sees what is saved in ${unsavedFile}.`};
 const changed=files.filter(([,f])=>fileState(f).working).map(([n])=>n);
 if(changed.length)return {step:3,title:'Stage the change',detail:'Staging picks what goes into your next commit. Check it first with git diff if you like.',command:`git add ${changed.join(' ')}`};
 if(files.some(([,f])=>fileState(f).prepared))return {step:4,title:'Commit it',detail:'A commit saves the staged change in your history. Replace the message with a short description of what you did.',command:'git commit -m "Describe your change"'};
 const upstream=you.tracking||shared?.head,ahead=unique(commits,you.head,upstream),behind=you.tracking?unique(commits,you.tracking,you.head):0;
 if(ahead&&!you.tracking&&you.branch)return {step:5,title:'Share it',detail:'This branch is not on Shared yet. Push it and set its upstream once.',command:`git push -u origin ${you.branch}`};
 if(ahead&&!behind)return {step:5,title:'Share it',detail:'Send your commits to Shared. If Git says rejected, Shared has commits you do not have: fetch them, merge, then push again.',command:'git push'};
 if(behind)return {step:5,title:'Combine with Shared',detail:`You fetched ${behind} commit${behind===1?'':'s'} from Shared that your branch does not have yet. Merge them in, then push.`,command:`git merge ${you.trackingName||'origin/main'}`};
 if(you.tracking&&shared?.head&&you.tracking!==shared.head)return {step:5,title:'Get the latest from Shared',detail:'Shared has moved since you last looked. Fetch receives the new commits without changing your files.',command:'git fetch origin'};
 const last=(state.events||[]).filter(e=>e.actor==='you').at(-1);
 if(!job&&last?.code===0&&/^git push(\s|$)/.test(last.command||''))return {step:GUIDE_STEPS.length+1,title:'Shared',detail:'Your commit is on Shared: that is the whole loop. Switch to Dohn Joe’s workspace and run git fetch origin to see it arrive, or pick another change.'};
 return job?{step:1,title:'Read the task',detail:'Read the ticket on the left, then open the file it names, edit it and press Save file. Not sure where things stand? Run git status.',command:'git status'}
  :{step:1,title:'Pick a small change',detail:'Open README.md, add a line such as Saturday opening hours, then press Save file. The guide moves on as you go.',command:'git status'};
}

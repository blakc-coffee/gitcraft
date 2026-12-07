import {$} from '/js/dom.mjs';
import {api,showCommandFeedback} from '/js/api.mjs';
import {closeFiles,panel,syncPanels} from '/js/panels.mjs';
import {actor,busy,draftKey,draftStorageAvailable,drafts,file,hasDraft,needsReconnect,previewKey,previewOpen,set,snapshot,state,version,view} from '/js/store.mjs';
import {renderGuide} from '/js/guide.mjs';
import {render,renderFiles} from '/js/workspace.mjs';

export function rememberDrafts(){try{localStorage.setItem('gitcraft-playground-drafts',JSON.stringify(drafts));set.draftStorageAvailable=true;}catch{set.draftStorageAvailable=false;}renderStorageNotice();renderGuide();}
export function renderStorageNotice(){
 $('storage-warning').hidden=draftStorageAvailable;
 $('storage-warning').textContent=draftStorageAvailable?'':'Browser draft recovery is unavailable. Keep this tab open and copy unsaved text before refreshing. Save file writes to the running playground, not a permanent backup.';
}
export async function saveContent(content,name=file){
 const before=state,active=actor,result=await api('/api/edit',{actor,file:name,content});
 if(!result)return false;
 if(name===file){delete drafts[draftKey()];rememberDrafts();}
 render();showCommandFeedback({summary:before.views[active].files[name].working!==state.views[active].files[name].working?`Saved ${name} to working files.`:'The saved file content was already the same.',hint:'Staging and commits did not change. Use git diff to review your edit.'});
 return true;
}
export function applyEditorControls(){
 if(!view().bare&&!view().files[file])return;
 const editing=!snapshot&&version==='working'&&!view().bare;
 $('source').readOnly=!editing;$('save-file').hidden=!editing;
 $('source').disabled=busy;$('save-file').disabled=busy||needsReconnect||!hasDraft();
}
export function renderInspector(){
 const current=view();
 $('file-tabs').hidden=current.bare&&!snapshot;
 $('editor-workarea').hidden=current.bare&&!snapshot;
 $('inspector-title').textContent=snapshot?'Snapshot '+snapshot.commit.slice(0,7):current.bare?'Shared repository':file;
 $('close-inspector').hidden=!snapshot&&version==='working';
 $('snapshot-info').hidden=!snapshot;$('compare-versions').hidden=!!snapshot||current.bare;
 if(snapshot){const node=current.graph.commits.find(commit=>commit.id===snapshot.commit);$('snapshot-info').textContent=(node?.message||'Saved snapshot')+' · '+(node?.author||'');}
 document.querySelectorAll('[data-version]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.version===version)));
 const actual=snapshot?snapshot.files[file]:current.bare?'':current.files[file][version];
 const text=!current.bare&&!snapshot&&version==='working'&&Object.hasOwn(drafts,draftKey())?drafts[draftKey()]:actual;
 $('source').value=text??'No single staged version. Resolve the merge in the working file.';
 $('version-note').textContent=snapshot?'Read-only commit. Choose Working files to return to your own edits.':current.bare?'Shared has no working folder. Open History and select a commit to read its files.':version==='working'?'Save file writes your edit to the working file. git add stages it; git commit records staged content.':version==='staged'?'Content staged for the next commit. Later working-file edits are separate until you stage them.':'Content recorded in the current commit. Saving a file does not change this version.';
 $('draft-note').textContent=snapshot?'Commit '+snapshot.commit.slice(0,7):current.bare?'No working files':version==='staged'?'Staging area (index)':version==='committed'?'Last commit':hasDraft()?'Unsaved browser draft':'Working file on disk';
 renderStorageNotice();
 updateLineNumbers();applyEditorControls();renderPreview();
}
export function updateLineNumbers(){
 $('line-numbers').textContent=Array.from({length:$('source').value.split('\n').length},(_,i)=>i+1).join('\n');
 $('line-numbers').scrollTop=$('source').scrollTop;
}
export function renderPreview(){
 const allowed=previewOpen&&!view().bare&&!snapshot&&version==='working';
 $('preview-pane').hidden=!allowed;
 $('preview-toggle').textContent=allowed?'Close preview':'Preview site';$('preview-toggle').setAttribute('aria-expanded',String(allowed));
 $('editor-workarea').classList.toggle('with-preview',allowed);
 if(!allowed)return;
 const key=JSON.stringify([state.lessonId,actor,view().files['index.html'].working,view().files['styles.css'].working]);
 if(key!==previewKey){set.previewKey=key;$('site-preview').src='/preview/'+actor+'/index.html?v='+Date.now();}
}
export function openFile(name){
 if(view().bare)return;
 set.file=name;set.version='working';set.snapshot=null;$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');$('inspector').hidden=false;
 closeFiles();syncPanels();renderFiles();renderInspector();$('source').focus({preventScroll:true});
}
export function closeInspector(){set.snapshot=null;set.version='working';if(state){$('inspector').hidden=false;renderFiles();renderInspector();}}
export function markDraft(content){drafts[draftKey()]=content;rememberDrafts();$('draft-note').textContent=hasDraft()?'Unsaved browser draft':'Working file on disk';applyEditorControls();}
$('source').addEventListener('input',()=>{markDraft($('source').value);updateLineNumbers();});
$('source').addEventListener('scroll',()=>{$('line-numbers').scrollTop=$('source').scrollTop;});
$('file-tabs').addEventListener('click',event=>{const tab=event.target.closest('[data-tab-file]');if(tab&&!busy&&(!view().bare||snapshot)){set.file=tab.dataset.tabFile;renderFiles();renderInspector();}});
$('preview-toggle').addEventListener('click',()=>{set.previewOpen=!previewOpen;renderPreview();});
$('save-file').addEventListener('click',()=>saveContent($('source').value));
document.querySelectorAll('[data-version]').forEach(button=>button.addEventListener('click',()=>{set.version=button.dataset.version;renderInspector();}));
$('close-inspector').addEventListener('click',()=>{closeInspector();(view().bare?$('history-toggle'):$('source')).focus();});

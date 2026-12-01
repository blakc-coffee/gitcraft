// Shared session state. Other modules read these as live bindings and write through `set`.
export let state,actor='you',file='README.md',version='working',snapshot=null,busy=false,previewOpen=false;
export let drafts={},draftStorageAvailable=true,needsReconnect=false;
export let actionTrigger=null;
export const transcripts={you:'',sam:'',origin:''},commandHistory={you:[],sam:[],origin:[]};
export let historyCursor=0;
// Hint ladder position per job id (0-3). Mutated in place, like transcripts.
export const hintLevels={};
export let commandError=null;
export let compareBranch='main';
export let previewKey='';
export let initializing=null;
export const set={set state(v){state=v;},set actor(v){actor=v;},set file(v){file=v;},set version(v){version=v;},set snapshot(v){snapshot=v;},set busy(v){busy=v;},set previewOpen(v){previewOpen=v;},set drafts(v){drafts=v;},set draftStorageAvailable(v){draftStorageAvailable=v;},set needsReconnect(v){needsReconnect=v;},set actionTrigger(v){actionTrigger=v;},set historyCursor(v){historyCursor=v;},set commandError(v){commandError=v;},set compareBranch(v){compareBranch=v;},set previewKey(v){previewKey=v;},set initializing(v){initializing=v;}};
try{drafts=JSON.parse(localStorage.getItem('gitcraft-playground-drafts')||'{}');if(!drafts||typeof drafts!=='object'||Array.isArray(drafts))drafts={};}catch{drafts={};draftStorageAvailable=false;}
for(const [key,value] of Object.entries(drafts))if(typeof value!=='string'||value.length>8192)delete drafts[key];
export const view=()=>state.views[actor];
export const projectFiles=()=>Object.keys(state.views.you.files);
export const draftKey=()=>[state.lessonId,actor,view().branch,file].join(':');
export function hasDraft(){return !view().bare&&Object.hasOwn(drafts,draftKey())&&drafts[draftKey()]!==view().files[file].working;}

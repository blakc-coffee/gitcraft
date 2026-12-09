// Progress saved in this browser only (localStorage): which jobs were delivered and with how many hints.
// The server forgets every session when it restarts or sleeps; this record survives that. Nothing leaves the device.
const KEY='gitcraft-progress';
const ID=/^[a-z0-9-]{1,64}$/;

// Keeps only well-formed entries, whatever the source (storage or a pasted code).
function clean(data){
 const jobs={};
 for(const [id,entry] of Object.entries(data?.jobs||{}))
  if(ID.test(id)&&Number.isInteger(entry?.hints)&&entry.hints>=0&&typeof entry.at==='string')jobs[id]={hints:entry.hints,at:entry.at.slice(0,10)};
 return jobs;
}

export function loadProgress(storage){
 try{
  storage??=globalThis.localStorage;
  return {jobs:clean(JSON.parse(storage.getItem(KEY)||'{}'))};
 }catch{return {jobs:{}};}
}

// A progress code moves progress to another browser without an account: "GC1." + base64url(JSON).
const PREFIX='GC1.';
export function exportProgress(storage){
 const json=JSON.stringify(loadProgress(storage));
 return PREFIX+btoa(json).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
}

// Merges a code into this browser, keeping the better (fewer-hint) delivery of each job.
// Returns how many jobs were added or improved, or -1 when the code is not a progress code.
export function importProgress(code,storage){
 let incoming;
 try{
  code=String(code).trim();
  if(!code.startsWith(PREFIX)||code.length>20000)return -1;
  incoming=clean(JSON.parse(atob(code.slice(PREFIX.length).replace(/-/g,'+').replace(/_/g,'/'))));
 }catch{return -1;}
 try{
  storage??=globalThis.localStorage;
  const progress=loadProgress(storage);let changed=0;
  for(const [id,entry] of Object.entries(incoming)){
   const before=progress.jobs[id];
   if(!before||entry.hints<before.hints){progress.jobs[id]=entry;changed++;}
  }
  if(changed)storage.setItem(KEY,JSON.stringify(progress));
  return changed;
 }catch{return -1;}
}

// Keeps the best delivery per job: the one that used the fewest hints. Returns true when something was saved.
export function recordDelivery(job,storage,now=new Date()){
 try{
  storage??=globalThis.localStorage;
  if(!ID.test(job.id))return false;
  const progress=loadProgress(storage),before=progress.jobs[job.id],hints=job.hints.length;
  if(before&&before.hints<=hints)return false;
  progress.jobs[job.id]={hints,at:now.toISOString().slice(0,10)};
  storage.setItem(KEY,JSON.stringify(progress));
  return true;
 }catch{return false;}
}

export function clearProgress(storage){
 try{(storage??globalThis.localStorage).removeItem(KEY);return true;}catch{return false;}
}

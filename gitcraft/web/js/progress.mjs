// Progress saved in this browser only (localStorage): which jobs were delivered and with how many hints.
// The server forgets every session when it restarts or sleeps; this record survives that. Nothing leaves the device.
const KEY='gitcraft-progress';
const ID=/^[a-z0-9-]{1,64}$/;

export function loadProgress(storage){
 try{
  storage??=globalThis.localStorage;
  const data=JSON.parse(storage.getItem(KEY)||'{}'),jobs={};
  for(const [id,entry] of Object.entries(data?.jobs||{}))
   if(ID.test(id)&&Number.isInteger(entry?.hints)&&entry.hints>=0&&typeof entry.at==='string')jobs[id]={hints:entry.hints,at:entry.at.slice(0,10)};
  return {jobs};
 }catch{return {jobs:{}};}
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

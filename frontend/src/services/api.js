const KEY='tiffin.session.v2';
export function readStorage(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}}
export function writeStorage(key,value){try{if(value===null)localStorage.removeItem(key);else localStorage.setItem(key,JSON.stringify(value));}catch{/* storage may be disabled */}}
export const getSession=()=>readStorage(KEY,null);
export const setSession=value=>writeStorage(KEY,value);
let refreshing;
async function request(path,method='GET',body,token){
  return fetch('/api/'+path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
}
async function parse(response){const data=response.status===204?null:await response.json();if(!response.ok)throw new Error(data?.detail||data?.error||Object.entries(data||{}).map(([k,v])=>k+': '+JSON.stringify(v)).join('; ')||'Request failed');return data;}
async function renew(){
  const current=getSession();if(!current?.refresh)throw new Error('Please log in again');
  if(!refreshing) refreshing=(async()=>{
    try {const data=await parse(await request('auth/refresh','POST',{refresh:current.refresh}));if(getSession()?.refresh===current.refresh)setSession({...current,...data});return data.access;}
    catch(e){if(getSession()?.refresh===current.refresh){setSession(null);window.dispatchEvent(new Event('tiffin:expired'));}throw e;}
    finally{refreshing=null;}
  })();
  return refreshing;
}
export async function api(path,method='GET',body){
  const unauth=['auth/login','auth/register','auth/logout'].includes(path);
  const s=getSession();let response=await request(path,method,body,unauth?null:s?.access);
  if(response.status===401&&!unauth&&s?.refresh){const access=await renew();response=await request(path,method,body,access);}
  return parse(response);
}
export const run=p=>p.catch(e=>alert(e.message));

export async function download(path,filename){
  let s=getSession(),response=await request(path,'GET',undefined,s?.access);
  if(response.status===401&&s?.refresh)response=await request(path,'GET',undefined,await renew());
  if(!response.ok)throw new Error('Download unavailable.');
  const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}

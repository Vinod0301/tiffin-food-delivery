import {run} from "../services/api";
export const fields=e=>{e.preventDefault();return Object.fromEntries(new FormData(e.target))};
export const CATS=["Starters","Main course","Desserts","Drinks"];
export const Form=({names,label,onSave})=><form onSubmit={e=>{const v=fields(e),f=e.target;if("is_veg" in v)v.is_veg=v.is_veg===""?null:v.is_veg==="true";run(onSave(v).then(()=>f.reset()))}}>
  {names.map(n=>n==="is_veg"?<select key={n} name={n} aria-label="Food type"><option value="">Unverified</option><option value="true">Veg</option><option value="false">Non-veg</option></select>:n==="category"?<select key={n} name={n}>{CATS.map(c=><option key={c}>{c}</option>)}</select>:<input key={n} name={n} placeholder={n} type={n==="password"?"password":n==="price"||n==="delivery_time"?"number":"text"} required={n!=="image"&&n!=="description"}/>)}<button>{label}</button></form>;


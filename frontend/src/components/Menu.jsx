import {useState,useEffect} from "react";
import {api,run} from "../services/api";
import {Photo} from "./Photo";
import {CATS,Form} from "./Form";
import {Diet} from "./Search";
export function Menu({r,manage,add,info}){
  const [list,setList]=useState([]);
  const load=()=>run(api(`restaurants/${r}/dishes`).then(setList));
  useEffect(()=>{load()},[r]);
  const change=(d,method,body)=>run(api("dishes/"+d.id,method,body).then(load));
  const edit=d=>{const price=prompt("New price (₹)",d.price); if(price===null)return;
    const type=prompt("Dietary type: veg, nonveg or unknown",d.is_veg===true?"veg":d.is_veg===false?"nonveg":"unknown");if(type===null)return;if(!["veg","nonveg","unknown"].includes(type))return alert("Enter veg, nonveg or unknown");
    const image=prompt("Photo URL (blank = automatic)",d.image); if(image===null)return; const description=prompt("Description (blank = automatic)",d.description); if(description!==null)change(d,"PATCH",{price:+price,image,description,is_veg:type==="unknown"?null:type==="veg"})};
  return <div>
    {manage&&<Form names={["name","price","category","image","description","is_veg"]} label="Add dish" onSave={v=>api(`restaurants/${r}/dishes`,"POST",v).then(load)}/>}
    {CATS.map(c=><section key={c}><h3>{c} ({list.filter(d=>d.category===c).length})</h3><div className="grid">{list.filter(d=>d.category===c).map(d=><div className="card" key={d.id}><Photo d={d}/><div className="row"><b>{d.name.replace(/ \(.*\)/,"")}</b><span>₹{d.price}</span></div><div className="row"><span>⭐ {d.rating}</span><Diet d={d}/><span>🕒 {info?.delivery_time} min</span></div>
      {manage?<div className="row"><button onClick={()=>edit(d)}>Edit</button>
        <button onClick={()=>change(d,"PATCH",{available:!d.available})}>{d.available?"Mark sold out":"Mark available"}</button>
        <button onClick={()=>confirm("Delete this dish?")&&change(d,"DELETE")}>Delete</button></div>
      :<button disabled={!d.available||info?.accepting_orders===false} onClick={e=>{if(!matchMedia("(prefers-reduced-motion: reduce)").matches)e.currentTarget.animate([{transform:"scale(1)"},{transform:"scale(.85)"},{transform:"scale(1.15)",background:"#7ddc8a"},{transform:"scale(1)"}],{duration:450,easing:"ease-out"});add(d)}}>{!d.available?"Sold out":info?.accepting_orders===false?"Restaurant closed":"Add to cart"}</button>}</div>)}</div></section>)}</div>;
}

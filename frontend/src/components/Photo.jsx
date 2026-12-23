import {useState,useEffect} from "react";
const cache={};
export function Photo({d}){
  const [src,setSrc]=useState(d.image),[about,setAbout]=useState("");
  useEffect(()=>{ setSrc(d.image);
    cache[d.name]=cache[d.name]||fetch("https://en.wikipedia.org/api/rest_v1/page/summary/"+encodeURIComponent(d.name)).then(r=>r.json()).catch(()=>({}));
    cache[d.name].then(j=>{if(!d.image)setSrc(j.thumbnail?.source);setAbout(j.description||"")});
  },[d.name,d.image]);
  return <div>{src?<img src={src} alt={d.name} loading="lazy" onError={()=>setSrc(null)}/>:<div className="ph">🍽️</div>}<small>{d.description||about}</small></div>;
}

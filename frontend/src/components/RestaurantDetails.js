import {api,run} from "../services/api";
export const details=(r,done)=>{const address=prompt("Restaurant address",r.address); if(address===null)return;
  const t=prompt("Delivery time in minutes",r.delivery_time); if(t!==null)run(api("restaurants/"+r.id,"PATCH",{address,delivery_time:+t}).then(done))};

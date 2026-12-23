import {api,run} from '../services/api';
import {Revenue} from './Revenue';
import {fields} from "./Form";
import {details} from './RestaurantDetails';

export function OwnerDashboard({restaurant,rid,go,setRs}){
  if(!restaurant)return <p role="status">Loading restaurant…</p>;
  return <>
    <div className="hero owner-hero"><div><span className="eyebrow">Restaurant dashboard</span><h2>{restaurant.name}</h2><p>{restaurant.cuisine} · {restaurant.address}</p><p className="muted">Delivery time: {restaurant.delivery_time} min</p></div><div className="owner-actions"><span className={'store-status '+(restaurant.is_open?'open':'closed')}>{restaurant.is_open?'● Open':'● Closed'}</span><button className="secondary" onClick={()=>run(api('restaurants/'+rid,'PATCH',{is_open:!restaurant.is_open}).then(setRs))}>{restaurant.is_open?'Close restaurant':'Open restaurant'}</button><button className="secondary" onClick={()=>details(restaurant,setRs)}>Edit details</button></div></div>
    <div className="quick-grid"><button className="card quick-action" onClick={()=>go('My menu')}><strong>Manage menu</strong><span className="muted">Edit dishes, pricing and availability</span></button><button className="card quick-action" onClick={()=>go('Orders')}><strong>Manage orders</strong><span className="muted">Review customer orders and update status</span></button></div>
    <div className="card"><h3>Daily opening hours (IST)</h3><form key={(restaurant.opens_at||"")+(restaurant.closes_at||"")} onSubmit={e=>{const v=fields(e);run(api("restaurants/"+rid,"PATCH",{opens_at:v.opens_at||null,closes_at:v.closes_at||null}).then(setRs))}}><label>Opens at<input type="time" name="opens_at" defaultValue={restaurant.opens_at?.slice(0,5)||""}/></label><label>Closes at<input type="time" name="closes_at" defaultValue={restaurant.closes_at?.slice(0,5)||""}/></label><button>Save hours</button></form><p className="muted">Leave both blank for all-day service. Overnight schedules supported.</p></div><Revenue key={rid} rid={rid}/>
  </>
}

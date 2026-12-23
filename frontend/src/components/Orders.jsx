import {useState,useEffect} from "react";
import {api,run,download} from "../services/api";
import {payOrder} from "../services/payment";
import {fields} from './Form';
export function Orders({staff,onReorder}){
  const [list,setList]=useState([]),[loading,setLoading]=useState(true),[busy,setBusy]=useState(null);
  const load=()=>{setLoading(true);return run(api("orders").then(setList).finally(()=>setLoading(false)))};
  useEffect(()=>{load()},[]);
  const doPay=async id=>{setBusy(id);try{await payOrder(id)}catch(e){alert(e.message)}finally{setBusy(null);load()}};
  return <section><div className="section-heading"><h2>{staff?"Manage orders":"Your orders"}</h2><button className="secondary" onClick={load}>Refresh</button></div>{loading&&<p>Loading…</p>}{!loading&&!list.length&&<p>No orders yet.</p>}
    <div className="order-grid">{list.map(o=><article className="card order-card" key={o.id}><div className="section-heading"><div><small className="muted">Order #{o.id}</small><h3>{o.restaurant}</h3></div><strong>₹{o.total}</strong></div><p>{o.items}</p><p>{o.payment_method} · {o.payment_status}</p><div className="order-address"><strong>Delivery address</strong><p>{o.delivery_address?.recipient_name||o.user}</p><p>{o.address}</p><p>{o.delivery_address?.mobile}</p></div><h4>Order tracking</h4><ol className="timeline">{o.timeline.map((event,i)=><li key={i}><b>{event.status}</b> <small>{new Date(event.created_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})}</small></li>)}</ol>
      <div className="row"><b className="store-status">{o.status}</b>{staff&&o.next_statuses.length>0&&<select aria-label={"Update order "+o.id} value="" onChange={e=>e.target.value&&run(api("orders/"+o.id,"PATCH",{status:e.target.value}).then(load))}><option value="">Update status</option>{o.next_statuses.map(s=><option key={s}>{s}</option>)}</select>}</div>
      {!staff&&<div className="row">{o.status==='Pending payment'&&<button disabled={busy===o.id} onClick={()=>doPay(o.id)}>{busy===o.id?'Processing…':'Pay / retry test payment'}</button>}{o.can_cancel&&<button className="secondary" onClick={()=>confirm('Cancel this order?')&&run(api('orders/'+o.id+'/cancel','POST',{}).then(load))}>Cancel</button>}<button className="secondary" onClick={()=>confirm('Replace cart with this order?')&&run(api('orders/'+o.id+'/reorder','POST',{}).then(onReorder))}>Reorder</button>{!['Pending payment','Cancelled'].includes(o.status)&&<button className="secondary" onClick={()=>run(download('orders/'+o.id+'/invoice','tiffin-order-'+o.id+'.pdf'))}>Invoice PDF</button>}</div>}
      {!staff&&o.status==='Delivered'&&!o.reviewed&&<form onSubmit={e=>run(api('orders/'+o.id+'/review','POST',fields(e)).then(load))}><label>Rating<select name="rating">{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} stars</option>)}</select></label><input name="comment" maxLength={500} placeholder="Write a review"/><button>Submit review</button></form>}</article>)}</div></section>;
}

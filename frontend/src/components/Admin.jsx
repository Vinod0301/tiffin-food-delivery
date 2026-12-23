import {useEffect,useState} from 'react';
import {api,run,download} from '../services/api';
import {fields} from './Form';
export function AdminAnalytics(){
  const [data,setData]=useState(null);
  useEffect(()=>{run(api('admin/analytics').then(setData))},[]);
  return <section><div className="section-heading"><h2>Platform analytics</h2><button onClick={()=>run(download('admin/sales.csv','tiffin-sales.csv'))}>Download sales report</button></div>{data&&<><div className="grid">{[['Customers',data.customers],['Restaurants',data.restaurants],['Active',data.active],['Inactive',data.inactive],['Awaiting approval',data.pending_approval],['Orders',data.orders],['Delivered revenue','₹'+data.revenue]].map(([label,value])=><div className="card revenue-tile" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div><h2>Restaurant-wise sales</h2>{data.restaurant_sales.map(r=><div className="card row" key={r.id}><strong>{r.name}</strong><span>{r.delivered_orders} delivered</span><b>₹{r.revenue||0}</b></div>)}</>}</section>
}
export function Coupons(){
  const [list,setList]=useState([]),[edit,setEdit]=useState(null);
  const load=()=>run(api('coupons').then(setList));
  useEffect(()=>{load()},[]);
  const save=e=>{const values=fields(e);values.expires_at=values.expires_at?new Date(values.expires_at).toISOString():null;run(api('coupons'+(edit?'/'+edit.id:''),edit?'PATCH':'POST',values).then(()=>{setEdit(null);e.target.reset();load()}))};
  return <section><h2>Coupon management</h2><form className="card" key={edit?.id||'new'} onSubmit={save}><label>Code<input name="code" required defaultValue={edit?.code||''}/></label><label>Discount %<input type="number" min="1" max="100" name="percent" required defaultValue={edit?.percent||10}/></label><label>Minimum subtotal<input type="number" min="0" name="min_subtotal" defaultValue={edit?.min_subtotal||0}/></label><label>Maximum discount<input type="number" min="0" name="max_discount" defaultValue={edit?.max_discount??500}/></label><label>Expiry (optional)<input type="datetime-local" name="expires_at" defaultValue={edit?.expires_at?new Date(new Date(edit.expires_at).getTime()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16):''}/></label><button>{edit?'Save coupon':'Create coupon'}</button>{edit&&<button type="button" onClick={()=>setEdit(null)}>Cancel</button>}</form>{list.map(c=><div className="card row" key={c.id}><b>{c.code} · {c.percent}%</b><span>{c.active?'Active':'Inactive'} · Min ₹{c.min_subtotal} · Max ₹{c.max_discount}</span><div className="row"><button onClick={()=>setEdit(c)}>Edit</button><button onClick={()=>run(api('coupons/'+c.id,'PATCH',{active:!c.active}).then(load))}>{c.active?'Disable':'Enable'}</button><button className="secondary" onClick={()=>confirm('Delete coupon?')&&run(api('coupons/'+c.id,'DELETE').then(load))}>Delete</button></div></div>)}</section>
}

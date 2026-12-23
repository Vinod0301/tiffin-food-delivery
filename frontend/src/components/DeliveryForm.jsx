import {fields} from './Form';
import {useState} from 'react';

const states=['Andaman and Nicobar Islands','Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chandigarh','Chhattisgarh','Dadra and Nagar Haveli and Daman and Diu','Delhi','Goa','Gujarat','Haryana','Himachal Pradesh','Jammu and Kashmir','Jharkhand','Karnataka','Kerala','Ladakh','Lakshadweep','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Puducherry','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal'];
export function DeliveryForm({onSubmit,ordering,error,initial={},addressMode=false,saved=[],onlineAvailable=false,disabled=false}){
  const [address,setAddress]=useState(initial);
  const [method,setMethod]=useState("COD");
  const field=(name,label,attributes={},wide=false)=><label className={wide?'wide':''}>{label}<input name={name} value={address[name]||''} onChange={e=>setAddress(a=>({...a,[name]:e.target.value}))} required {...attributes}/></label>;
  return <form className="delivery-form" onSubmit={e=>onSubmit(fields(e),method)}>
    <div className="wide"><h2>{addressMode?"Saved address":"Delivery details"}</h2></div>
    {!addressMode&&saved.length>0&&<label className="wide">Use saved address<select defaultValue="" onChange={e=>{const a=saved.find(x=>String(x.id)===e.target.value);if(a)setAddress(a)}}><option value="">Enter manually</option>{saved.map(a=><option key={a.id} value={a.id}>{a.label}{a.is_default?" (Default)":""} · {a.city}</option>)}</select></label>}
    {addressMode&&<><label>Address label<select name="label" defaultValue={initial.label||"Home"}><option>Home</option><option>Work</option><option>Other</option></select></label><label>Default address<select name="is_default" defaultValue={initial.is_default?"true":"false"}><option value="false">No</option><option value="true">Yes</option></select></label></>}
    {field('recipient_name','Full name',{autoComplete:'name',placeholder:'Recipient name',maxLength:100})}
    {field('mobile','Mobile number',{type:'tel',inputMode:'numeric',autoComplete:'tel-national',pattern:'[6-9][0-9]{9}',maxLength:10,placeholder:'10-digit mobile number'})}
    {field('house_number','Flat / House no. / Building',{placeholder:'Flat 102, House 12',maxLength:60},true)}
    <label className="wide">Street address / Area<textarea name="street_address" rows={2} required maxLength={200} autoComplete="street-address" value={address.street_address||''} placeholder="Street, locality, neighbourhood" onChange={e=>setAddress(a=>({...a,street_address:e.target.value}))}/></label>
    {field('landmark','Landmark (optional)',{required:false,placeholder:'Near a known place',maxLength:100},true)}
    {field('pincode','PIN code',{inputMode:'numeric',autoComplete:'postal-code',pattern:'[1-9][0-9]{5}',maxLength:6,placeholder:'6-digit PIN code'})}
    {field('city','City / District',{autoComplete:'address-level2',maxLength:80,placeholder:'City or district'})}
    <label className="wide">State / Union territory<select name="state" required autoComplete="address-level1" value={address.state||''} onChange={e=>setAddress(a=>({...a,state:e.target.value}))}><option value="">Select state</option>{states.map(s=><option key={s}>{s}</option>)}</select></label>
    {!addressMode&&<label className="wide">Payment method<select value={method} onChange={e=>setMethod(e.target.value)}><option value="COD">Cash on delivery</option>{onlineAvailable&&<option value="ONLINE">Razorpay test payment</option>}</select></label>}{error&&<p className="wide error" role="alert">{error}</p>}
    <button className="wide primary" disabled={ordering||disabled}>{addressMode?"Save address":ordering?"Placing order…":method==="ONLINE"?"Place order & pay":"Place order · Cash on delivery"}</button>
  </form>
}

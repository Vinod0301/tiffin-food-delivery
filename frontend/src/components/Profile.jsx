import {useEffect,useState} from 'react';
import {api,run} from '../services/api';
import {fields} from './Form';
import {DeliveryForm} from './DeliveryForm';
export function Profile({logout}){
  const [profile,setProfile]=useState(null),[addresses,setAddresses]=useState([]),[editing,setEditing]=useState(null);
  const reload=()=>run(api('addresses').then(setAddresses));
  useEffect(()=>{run(api('profile').then(setProfile));reload()},[]);
  return <section><h2>My profile</h2>{profile&&<div className="card"><h3>{profile.username}</h3><form onSubmit={e=>run(api('profile','PATCH',fields(e)).then(setProfile))}>{['first_name','last_name','email','mobile'].map(name=><label key={name}>{name.replace('_',' ')}<input name={name} type={name==='email'?'email':'text'} defaultValue={profile[name]}/></label>)}<button>Save profile</button></form></div>}
  <div className="card"><h3>Change password</h3><form onSubmit={e=>run(api('profile/password','POST',fields(e)).then(()=>{alert('Password updated. Log in again.');logout()}))}><label>Current password<input type="password" name="current_password" required/></label><label>New password<input type="password" name="new_password" minLength={8} required/></label><button>Change password</button></form></div>
  <div className="section-heading"><h2>Saved addresses</h2><button onClick={()=>setEditing({})}>Add address</button></div><div className="grid">{addresses.map(a=><article className="card" key={a.id}><b>{a.label} {a.is_default?'· Default':''}</b><p>{a.recipient_name}, {a.house_number}, {a.street_address}, {a.city}, {a.state} {a.pincode}</p><p>{a.mobile}</p><div className="row"><button onClick={()=>setEditing(a)}>Edit</button>{!a.is_default&&<button className="secondary" onClick={()=>run(api('addresses/'+a.id,'PATCH',{is_default:true}).then(reload))}>Set default</button>}<button className="secondary" onClick={()=>confirm('Remove address?')&&run(api('addresses/'+a.id,'DELETE').then(reload))}>Delete</button></div></article>)}</div>
  {editing&&<div className="card"><DeliveryForm key={editing.id||'new'} initial={editing} addressMode onSubmit={values=>run(api('addresses'+(editing.id?'/'+editing.id:''),editing.id?'PATCH':'POST',values).then(()=>{setEditing(null);reload()}))}/><button className="secondary" onClick={()=>setEditing(null)}>Cancel edit</button></div>}</section>
}

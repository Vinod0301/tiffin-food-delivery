import {useEffect,useState} from 'react';
import {api} from '../services/api';
export function Reviews({rid}){
  const [data,setData]=useState(null),[error,setError]=useState('');
  useEffect(()=>{setData(null);api('restaurants/'+rid+'/reviews').then(setData).catch(e=>setError(e.message))},[rid]);
  return <section><h2>Customer reviews</h2>{error&&<p className="error">{error}</p>}{data&&<><p><strong>{data.rating===null?'Not rated': '★ '+data.rating.toFixed(1)}</strong> · {data.count} reviews</p><div className="grid">{data.reviews.map(r=><div className="card" key={r.id}><b>{r.username} · ★ {r.rating}/5</b><p>{r.comment}</p><small>{new Date(r.created).toLocaleDateString('en-IN')}</small></div>)}</div></>}</section>
}

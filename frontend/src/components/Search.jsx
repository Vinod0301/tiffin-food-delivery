import {useEffect,useState} from 'react';
import {api} from '../services/api';
import {Photo} from './Photo';
export function Diet({d}){const veg=d.is_veg;return <span className={'diet '+(veg===true?'veg':veg===false?'nonveg':'unknown')}>{veg===true?'● Veg':veg===false?'● Non-veg':'Diet unverified'}</span>}
const initial={q:'',veg:'',min_price:'',max_price:'',min_rating:''};
export function Search({add}){
  const [filters,setFilters]=useState(initial),[page,setPage]=useState(1),[result,setResult]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(true);
  useEffect(()=>{let current=true;setLoading(true);setError('');const timer=setTimeout(async()=>{try{const params=new URLSearchParams(Object.entries(filters).filter(([,v])=>v!==''));params.set('page',page);const data=await api('dishes?'+params);if(current)setResult(data);}catch(e){if(current){setError(e.message);setResult(null);}}finally{if(current)setLoading(false);}},250);return()=>{current=false;clearTimeout(timer);};},[filters,page]);
  const change=(key,value)=>{setFilters(f=>({...f,[key]:value}));setPage(1);};
  return <section><h2>Explore dishes</h2><label><span className="muted">Search all restaurants</span><br/><input className="search" placeholder="Try paneer tikka, dosa, biryani..." value={filters.q} onChange={e=>change('q',e.target.value)}/></label>
    <div className="filters"><label>Food type<select value={filters.veg} onChange={e=>change('veg',e.target.value)}><option value="">All dishes</option><option value="veg">Veg</option><option value="nonveg">Non-veg</option><option value="unknown">Unverified</option></select></label>
    <label>Min price (₹)<input type="number" min="0" value={filters.min_price} onChange={e=>change('min_price',e.target.value)}/></label>
    <label>Max price (₹)<input type="number" min="0" value={filters.max_price} onChange={e=>change('max_price',e.target.value)}/></label>
    <label>Minimum rating<select value={filters.min_rating} onChange={e=>change('min_rating',e.target.value)}><option value="">Any rating</option><option value="3">3+</option><option value="4">4+</option><option value="4.5">4.5+</option></select></label>
    <button onClick={()=>{setFilters(initial);setPage(1)}}>Clear filters</button></div>
    {loading?<p role="status">Loading dishes…</p>:error?<p role="alert" className="error">{error}</p>:result&&<><p className="muted">{result.count} dishes found</p><div className="grid">{result.results.map(d=><article className="card" key={d.id}><Photo d={d}/><div className="row"><b>{d.name}</b><strong>₹{d.price}</strong></div><p className="muted">{d.restaurant_name} · {d.delivery_time} min</p><div className="row"><Diet d={d}/><span>★ {d.rating}</span></div><button onClick={()=>add(d)}>Add to cart</button></article>)}</div>{!result.count&&<p>No matching dishes. Try different filters.</p>}<div className="pagination"><button disabled={!result.previous} onClick={()=>setPage(p=>p-1)}>Previous</button><span>Page {page}</span><button disabled={!result.next} onClick={()=>setPage(p=>p+1)}>Next</button></div></>}
  </section>
}

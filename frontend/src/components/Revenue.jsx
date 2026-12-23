import {useEffect,useState} from 'react';
import {api} from '../services/api';

const rupees=n=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n);
const dayLabel=date=>new Date(date+'T00:00:00Z').toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'UTC'});
function RevenueTile({label,data}){return <article className="card revenue-tile"><span className="muted">{label}</span><strong>{rupees(data.revenue)}</strong><span>{data.orders} delivered {data.orders===1?'order':'orders'}</span></article>}
export function Revenue({rid}){
  const [date,setDate]=useState(''),[result,setResult]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(true),[version,setVersion]=useState(0);
  useEffect(()=>{
    let active=true;setLoading(true);setError('');
    api('restaurants/'+rid+'/revenue'+(date?'?date='+encodeURIComponent(date):''))
      .then(data=>{if(active)setResult(data)})
      .catch(e=>{if(active){setError(e.message);setResult(null)}})
      .finally(()=>{if(active)setLoading(false)});
    return ()=>{active=false};
  },[rid,date,version]);
  const max=result?Math.max(1,...result.daily.map(d=>d.revenue)):1;
  return <section className="revenue">
    <div className="section-heading"><div><h2>Revenue</h2><p className="muted">Delivered orders only · India Standard Time</p></div><button className="secondary" onClick={()=>setVersion(v=>v+1)}>Refresh</button></div>
    {error?<p className="error" role="alert">{error}</p>:null}
    {loading?<p role="status">Loading revenue…</p>:null}
    {result&&!loading&&<>
      <div className="revenue-grid">
        <RevenueTile label={'Today · '+dayLabel(result.today.date)} data={result.today}/>
        <RevenueTile label="This week" data={result.weekly}/><RevenueTile label="This month" data={result.monthly}/><RevenueTile label="All-time revenue" data={result.all_time}/>
      </div>
      <div className="card daily-card">
        <div className="section-heading"><div><h3>Daily revenue</h3><p className="muted">Select a day to view its totals and preceding week.</p></div><label className="date-label">Date<input type="date" value={date||result.selected.date} min="1900-01-08" max={result.today.date} onChange={e=>setDate(e.target.value)}/></label></div>
        <div className="selected-revenue"><strong>{rupees(result.selected.revenue)}</strong><span className="muted">{result.selected.orders} delivered orders on {dayLabel(result.selected.date)}</span></div>
        <div className="chart-scroll"><div className="revenue-chart" aria-label="Revenue for seven days">
          {result.daily.map(d=><div className={'chart-column '+(d.date===result.selected.date?'selected':'')} key={d.date}><strong>{rupees(d.revenue)}</strong><div className="chart-track"><div className="chart-bar" style={{height:(d.revenue/max)*100+'%'}}/></div><span>{dayLabel(d.date)}</span></div>)}
        </div></div>
        <p className="muted">Gross order value; not profit or verified payment settlement.</p>
      </div>
    </>}
  </section>
}

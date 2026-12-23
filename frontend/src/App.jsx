import {useState,useEffect,useRef} from "react";
import {api,run,getSession,setSession} from "./services/api";
import {loadCart,saveCart} from "./services/cart";
import {Form,fields} from "./components/Form";
import {Menu} from "./components/Menu";
import {Orders} from "./components/Orders";
import {details} from "./components/RestaurantDetails";
import {Search} from "./components/Search";
import {OwnerDashboard} from "./components/OwnerDashboard";
import {Revenue} from "./components/Revenue";
import {DeliveryForm} from "./components/DeliveryForm";
import {Profile} from "./components/Profile";
import {Reviews} from "./components/Reviews";
import {AdminAnalytics,Coupons} from "./components/Admin";
import {CheckoutBill} from "./components/CheckoutBill";
import {payOrder} from "./services/payment";
import {loadTheme,saveTheme} from "./services/theme";
const ownerEntry=()=>location.pathname==="/owner/"||new URLSearchParams(location.search).get("panel")==="owner";
export default function App(){
  const [me,setMe]=useState(getSession),[rs,setRs]=useState([]),[tab,setTab]=useState(()=>getSession()?.role==="owner"?"Dashboard":getSession()?.role==="admin"?"Analytics":!getSession()&&ownerEntry()?"Login":"Home"),[open,setOpen]=useState(null),[cart,setCart]=useState(loadCart),[users,setUsers]=useState([]),[q,setQ]=useState("");
  useEffect(()=>{run(api("restaurants").then(setRs))},[me?.role]);
  const [cartReady,setCartReady]=useState(!getSession()),[cartBusy,setCartBusy]=useState(false);
  const [saved,setSaved]=useState([]),[bill,setBill]=useState(null),[coupon,setCoupon]=useState(""),[applied,setApplied]=useState(""),[quoteError,setQuoteError]=useState(""),[quoteLoading,setQuoteLoading]=useState(false);
  const checkoutKey=useRef(null);
  const cartInput=c=>({restaurant:c.r,items:c.items.map(({id,qty})=>({id,qty}))});
  useEffect(()=>{if(!me)saveCart(cart)},[cart,me]);
  useEffect(()=>{
    if(me?.role!=="user"){setCartReady(true);return}
    let active=true;setCartReady(false);
    (async()=>{try{
      let remote=await api("cart");
      const guest=loadCart();
      if(!remote.items.length&&guest.items.length){remote=await api("cart","PUT",cartInput(guest))}
      if(active){setCart(remote);saveCart({r:null,items:[]});setCartReady(true)}
    }catch(e){if(active){alert(e.message);setCartReady(false)}}})();
    api("addresses").then(a=>{if(active)setSaved(a)}).catch(()=>{});
    return ()=>{active=false};
  },[me?.username,me?.role]);
  const commitCart=async c=>{
    if(cartBusy||!cartReady)return;
    if(me?.role==="user"){setCartBusy(true);try{setCart(await api("cart","PUT",cartInput(c)))}catch(e){alert(e.message)}finally{setCartBusy(false)}}
    else setCart(c);
  };
  useEffect(()=>{if(tab==="Cart"&&me?.role==="user")api("addresses").then(setSaved).catch(()=>{})},[tab,me?.username]);
  const [quoteVersion,setQuoteVersion]=useState(0);
  useEffect(()=>{
    checkoutKey.current=null;setBill(null);setQuoteError("");
    if(me?.role!=="user"||!cartReady||!cart.items.length)return;
    let active=true;setQuoteLoading(true);
    api("checkout/quote","POST",{...cartInput(cart),coupon_code:applied}).then(b=>{if(active)setBill(b)}).catch(e=>{if(active)setQuoteError(e.message)}).finally(()=>{if(active)setQuoteLoading(false)});
    return ()=>{active=false};
  },[cart,me?.username,cartReady,applied,quoteVersion]);
  useEffect(()=>{const expired=()=>{setMe(null);setCart({r:null,items:[]});setTab("Login");setOpen(null)};window.addEventListener("tiffin:expired",expired);if(getSession()) api("auth/me").then(p=>{if(getSession()){setSession({...getSession(),...p});setMe(getSession())}}).catch(()=>{});return ()=>window.removeEventListener("tiffin:expired",expired)},[]);
  const [toast,setToast]=useState(null);
  const [ordering,setOrdering]=useState(false);
  const [orderError,setOrderError]=useState("");
  const [afterLogin,setAfterLogin]=useState(false);
  const [theme,setTheme]=useState(loadTheme);
  useEffect(()=>{document.documentElement.dataset.theme=theme;saveTheme(theme)},[theme]);
  const [showRevenue,setShowRevenue]=useState(false);
  useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(null),2000);return()=>clearTimeout(t)},[toast]);
  const staff=me&&me.role!=="user";
  const go=t=>{setTab(t);setOpen(null);setShowRevenue(false);if(t==="Users")run(api("users").then(setUsers))};
  const login=(e)=>{const action=e.nativeEvent.submitter?.value||"login",v=fields(e);
    run(api("auth/"+action,"POST",v).then(s=>{setSession(s);setMe(s);if(s.role!=="user")setCart({r:null,items:[]});go(s.role==="owner"?"Dashboard":s.role==="admin"?"Analytics":afterLogin?"Cart":"Home");setAfterLogin(false)}))};
  const add=d=>{if(!cartReady||cartBusy)return; const rid=d.restaurant||open; if(cart.r&&cart.r!==rid&&!confirm("Start a new cart for this restaurant?"))return;
    const items=cart.r===rid?[...cart.items]:[],i=items.findIndex(x=>x.id===d.id);
    if(i>=0&&items[i].qty>=50)return alert("Maximum 50 portions per dish");
    i<0?items.push({...d,qty:1}):items[i]={...items[i],qty:items[i].qty+1}; commitCart({r:rid,items});setToast({text:`✅ ${d.name} added to cart`})};
  const qty=(id,n)=>{if(!cartReady||cartBusy)return;const d=cart.items.find(x=>x.id===id);if(n>0&&d.qty>=50)return;setToast({text:n>0?`✅ One more ${d.name} added`:d.qty===1?`🗑️ ${d.name} removed from cart`:`➖ One ${d.name} removed`});const items=cart.items.map(x=>x.id===id?{...x,qty:x.qty+n}:x).filter(x=>x.qty>0);commitCart({r:items.length?cart.r:null,items})};
  const logout=()=>{const s=getSession();setSession(null);setMe(null);setCart({r:null,items:[]});saveCart({r:null,items:[]});setSaved([]);setCoupon("");setApplied("");go("Home");if(s)api("auth/logout","POST",{refresh:s.refresh}).catch(()=>{})};
  const checkout=async(delivery_address,payment_method)=>{if(!me){setAfterLogin(true);return go("Login")}if(ordering||!bill||quoteLoading||cartBusy)return;setOrdering(true);setOrderError("");
    try{
      if(!checkoutKey.current)checkoutKey.current=crypto.randomUUID();
      const order=await api("orders","POST",{...cartInput(cart),delivery_address,coupon_code:applied,payment_method,checkout_key:checkoutKey.current});
      setCart({r:null,items:[]});setCoupon("");setApplied("");go("Orders");
      if(payment_method==="ONLINE")try{await payOrder(order.id)}catch(e){alert(e.message)}
    }catch(e){setOrderError(e.message)}finally{setOrdering(false)}
  };
  const tabs=!me?["Home","Cart","Login"]:me.role==="admin"?["Analytics","Restaurants","Orders","Users","Coupons"]:me.role==="owner"?["Dashboard","My menu","Orders","Reviews"]:["Home","Cart","Orders","Profile"];
  return <div><header><h1>Tiffin</h1>{tabs.map(t=><button className={tab===t?"active":""} key={t} onClick={()=>go(t)}>{t}{t==="Cart"&&` (${cart.items.reduce((s,x)=>s+x.qty,0)})`}</button>)}
    <button className="theme-toggle" aria-label={theme==="dark"?"Switch to light theme":"Switch to dark theme"} onClick={()=>setTheme(theme==="dark"?"light":"dark")}>{theme==="dark"?"☀ Light":"☾ Dark"}</button>{me&&<button onClick={logout}>Log out {me.username}</button>}</header><main>
    {import.meta.env.VITE_PUBLIC_DEMO === "1" && <p className="demo-notice" role="note">Portfolio demo only — no real food delivery or charges. Use fictional names, phone numbers and addresses.</p>}
    {open?<div><button className="secondary" onClick={()=>{setOpen(null);setShowRevenue(false)}}>Back</button><h2>{rs.find(r=>r.id===open)?.name}</h2><p>📍 {rs.find(r=>r.id===open)?.address}</p>{staff&&<div className="row"><button className="secondary" onClick={()=>details(rs.find(r=>r.id===open),setRs)}>Edit address and time</button><button className="secondary" onClick={()=>setShowRevenue(v=>!v)}>{showRevenue?"Show menu":"View revenue"}</button></div>}{staff&&showRevenue?<Revenue key={open} rid={open}/>:<Menu info={rs.find(r=>r.id===open)} key={open} r={open} manage={staff} add={add}/>}<Reviews rid={open}/></div>:<div>
    {tab==="Home"&&<div><div className="hero"><h2>Good food, delivered.</h2><p>Discover dishes from your favourite neighbourhood restaurants.</p></div><Search add={add}/><h2>Browse restaurants</h2><input className="search" placeholder="Search restaurant or cuisine" onChange={e=>setQ(e.target.value.toLowerCase())}/>
      <div className="grid">{rs.filter(r=>(r.name+r.cuisine).toLowerCase().includes(q)).map(r=><div className="card" key={r.id}><h3>{r.name}</h3><p>{r.cuisine}<br/>📍 {r.address}<br/>🕒 {r.delivery_time} min<br/> {r.accepting_orders?"Open":"Closed"} · {r.rating===null?"No reviews":"★ "+r.rating.toFixed(1)}</p><button onClick={()=>setOpen(r.id)}>View menu</button></div>)}</div></div>}
    {tab==="Restaurants"&&<div><Form names={["name","cuisine","address","delivery_time","username","password"]} label="Add restaurant and owner" onSave={v=>api("restaurants","POST",v).then(setRs)}/>
      {rs.map(r=><div className="card row" key={r.id}><span>{r.name} ({r.cuisine}) · {r.is_approved?"Approved":"Unapproved"} · {r.is_open?"Open":"Closed"}</span><span><button onClick={()=>{setOpen(r.id);setShowRevenue(false)}}>Manage dishes</button> <button onClick={()=>{setOpen(r.id);setShowRevenue(true)}}>Revenue</button> <button onClick={()=>run(api("restaurants/"+r.id+"/approval","PATCH",{is_approved:!r.is_approved}).then(()=>api("restaurants")).then(setRs))}>{r.is_approved?"Revoke approval":"Approve"}</button></span></div>)}</div>}
    {tab==="Dashboard"&&me?.role==="owner"&&<OwnerDashboard restaurant={rs.find(r=>r.id===me.restaurant)} rid={me.restaurant} go={go} setRs={setRs}/>}
    {tab==="My menu"&&me?.role==="owner"&&<div><div className="hero"><h2>{rs.find(r=>r.id===me.restaurant)?.name||"My menu"}</h2><p>Manage your food catalogue</p></div>{rs.filter(r=>r.id===me.restaurant).map(r=><p key={r.id}>📍 {r.address}, 🕒 {r.delivery_time} min <button onClick={()=>details(r,setRs)}>Edit</button></p>)}<Menu r={me.restaurant} info={rs.find(r=>r.id===me.restaurant)} manage/></div>}
    {tab==="Analytics"&&me?.role==="admin"&&<AdminAnalytics/>}
    {tab==="Coupons"&&me?.role==="admin"&&<Coupons/>}
    {tab==="Profile"&&me?.role==="user"&&<Profile logout={logout}/>}
    {tab==="Reviews"&&me?.role==="owner"&&<Reviews rid={me.restaurant}/>}
    {tab==="Orders"&&<Orders staff={staff} onReorder={c=>{setCart(c);go("Cart")}}/>}
    {tab==="Users"&&users.map(u=><div className="card row" key={u.id}><span>{u.username} ({u.role}) · {u.is_active?"Active":"Inactive"}</span>{u.role!=="admin"&&<button onClick={()=>run(api("users/"+u.id+"/account","PATCH",{is_active:!u.is_active}).then(()=>api("users")).then(setUsers))}>{u.is_active?"Deactivate":"Activate"}</button>}</div>)}
    {tab==="Login"&&<div className="card login-card"><h2>{ownerEntry()?"Restaurant owner login":"Welcome to Tiffin"}</h2><form className="login-form" onSubmit={login}><label>Username<input name="username" autoComplete="username" required/></label><label>Password<input name="password" type="password" autoComplete="current-password" required/></label><button value="login">Log in</button>{!ownerEntry()&&<button className="secondary" value="register">Create account</button>}</form>{ownerEntry()&&<a href="/">Go to customer website</a>}</div>}
    {tab==="Cart"&&(!cartReady?<p>Loading your account cart… Refresh if unavailable.</p>:cart.items.length?<div><div className="section-heading"><h2>Your cart</h2><button className="secondary" onClick={()=>commitCart({r:null,items:[]})}>Clear cart</button><button className="secondary" onClick={()=>go("Home")}>Continue shopping</button></div><div className="checkout-layout"><section className="card cart-summary"><h3>{rs.find(r=>r.id===cart.r)?.name||"Order summary"}</h3>{cart.items.map(x=><div className="cart-line" key={x.id}><div><b>{x.name}</b><p className="muted">₹{x.price} each</p></div><div className="quantity"><button aria-label={"Remove one "+x.name} onClick={()=>qty(x.id,-1)}>-</button><span>{x.qty}</span><button aria-label={"Add one "+x.name} onClick={()=>qty(x.id,1)}>+</button></div><strong>₹{x.price*x.qty}</strong></div>)}
      {me?<CheckoutBill bill={bill} coupon={coupon} setCoupon={setCoupon} apply={()=>{setApplied(coupon);setQuoteVersion(v=>v+1)}} error={quoteError} loading={quoteLoading}/>:<div className="row total"><strong>Estimated subtotal</strong><strong>₹{cart.items.reduce((s,x)=>s+x.price*x.qty,0)}</strong></div>}<p className="muted">Final prices and availability are checked when you order.</p></section><section className="card delivery-card">{me?<DeliveryForm onSubmit={checkout} ordering={ordering} error={orderError} saved={saved} initial={saved.find(a=>a.is_default)||{}} onlineAvailable={!!bill?.online_available} disabled={!bill||quoteLoading||cartBusy}/>:<><h2>Sign in to checkout</h2><p className="muted">Your cart is saved while you log in.</p><button onClick={()=>{setAfterLogin(true);go("Login")}}>Log in to order</button></>}</section></div></div>:<p>Your cart is empty. Pick a restaurant from Home.</p>)}
    </div>}</main>{toast&&<div className="toast" role="status">{toast.text}</div>}</div>;
}

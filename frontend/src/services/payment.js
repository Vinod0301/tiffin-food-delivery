import {api} from './api';
let scriptPromise;
function load(){
  if(window.Razorpay)return Promise.resolve();
  if(!scriptPromise)scriptPromise=new Promise((resolve,reject)=>{
    const script=document.createElement('script');script.src='https://checkout.razorpay.com/v1/checkout.js';
    script.onload=resolve;script.onerror=()=>{scriptPromise=null;script.remove();reject(new Error('Unable to load Razorpay checkout. Retry from Orders.'))};document.head.appendChild(script);
  });
  return scriptPromise;
}
export async function payOrder(id){
  const p=await api('orders/'+id+'/pay','POST',{});
  if(p.paid)return;
  await load();
  return new Promise((resolve,reject)=>{
    const checkout=new window.Razorpay({key:p.key,amount:p.amount,currency:p.currency,order_id:p.order_id,name:'Tiffin',description:'Test-mode food order',handler:async response=>{try{await api('orders/'+id+'/verify-payment','POST',response);resolve()}catch(e){reject(e)}},modal:{ondismiss:()=>reject(new Error('Payment closed. You can retry from Orders.'))}});
    checkout.on('payment.failed',()=>reject(new Error('Test payment failed. Retry from Orders.')));
    checkout.open();
  });
}

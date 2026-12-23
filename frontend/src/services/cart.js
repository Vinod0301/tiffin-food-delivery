import {readStorage,writeStorage} from './api.js';
const KEY='tiffin.cart.v2';
export const emptyCart=()=>({r:null,items:[]});
export function loadCart(){
  const cart=readStorage(KEY,emptyCart());
  if(!cart||!Array.isArray(cart.items))return emptyCart();
  const items=cart.items.filter(x=>Number.isInteger(x.id)&&Number.isInteger(x.qty)&&x.qty>0&&x.qty<=50);
  return items.length?{r:cart.r,items}:emptyCart();
}
export const saveCart=cart=>writeStorage(KEY,cart);

import test from 'node:test';
import assert from 'node:assert/strict';
import {getSession,setSession,api} from '../src/services/api.js';
import {loadCart,saveCart} from '../src/services/cart.js';
const data=new Map();
globalThis.localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)};
test('login survives reloading storage; logout clears it',()=>{
  setSession({username:'customer',access:'access',refresh:'refresh'});
  assert.equal(getSession().username,'customer');
  setSession(null);
  assert.equal(getSession(),null);
});
test('cart survives loading again and invalid rows are removed',()=>{
  saveCart({r:1,items:[{id:1,qty:2,name:'Dosa',price:100},{id:2,qty:0}]});
  assert.deepEqual(loadCart(),{r:1,items:[{id:1,qty:2,name:'Dosa',price:100}]});
  data.set('tiffin.cart.v2','broken');
  assert.deepEqual(loadCart(),{r:null,items:[]});
});
test('expired access token refreshes and retries request',async()=>{
  setSession({access:'old',refresh:'r1'});
  const calls=[];
  globalThis.fetch=async(url,options)=>{
    calls.push([url,options.headers.Authorization]);
    if(url.endsWith('auth/refresh'))return new Response(JSON.stringify({access:'new',refresh:'r2'}),{status:200});
    if(options.headers.Authorization==='Bearer old')return new Response(JSON.stringify({detail:'expired'}),{status:401});
    return new Response(JSON.stringify({username:'customer'}),{status:200});
  };
  assert.equal((await api('auth/me')).username,'customer');
  assert.equal(getSession().refresh,'r2');
  assert.deepEqual(calls,[['/api/auth/me','Bearer old'],['/api/auth/refresh',undefined],['/api/auth/me','Bearer new']]);
});

test('theme choice persists and defaults safely to light',async()=>{
  const {loadTheme,saveTheme}=await import('../src/services/theme.js');
  assert.equal(loadTheme(),'light');
  saveTheme('dark');
  assert.equal(loadTheme(),'dark');
  saveTheme('light');
  assert.equal(loadTheme(),'light');
});

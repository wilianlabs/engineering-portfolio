const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const source=fs.readFileSync(require('node:path').join(__dirname,'../public/sw.js'),'utf8');
function setup(fail=false){
 const handlers={},stores=new Map(),writes=[];
 let skipped=false,claimed=false;
 function url(k){return typeof k==='string'?new URL(k,'https://oficora.com.br').href:k.url;}
 const caches={async keys(){return [...stores.keys()]},async delete(k){return stores.delete(k)},async open(k){
  if(!stores.has(k))stores.set(k,new Map());const m=stores.get(k);
  return {async put(k,v){writes.push(url(k));m.set(url(k),v.clone())},async match(k){return m.get(url(k))?.clone()}};
 }};
 class Req extends Request{constructor(input,options){super(typeof input==='string'?new URL(input,'https://oficora.com.br'):input,options)}}
 const ctx={URL,Request:Req,Response,Promise,caches,fetch:async r=>{if(fail)throw new Error('offline');const response=new Response('PUBLIC',{status:200,headers:{'cache-control':'public,max-age=0'}});Object.defineProperty(response,'type',{value:'basic'});return response;},
 self:{location:{origin:'https://oficora.com.br'},addEventListener(n,fn){handlers[n]=fn},skipWaiting(){skipped=true},clients:{claim(){claimed=true}}}};
 vm.runInNewContext(source,ctx);
 async function lifecycle(name){let p;handlers[name]({waitUntil(q){p=q}});await p;}
 async function fetchEvent(request){let p;handlers.fetch({request,respondWith(q){p=q}});return p;}
 return {ctx,handlers,stores,writes,lifecycle,fetchEvent,flags:()=>({skipped,claimed})};
}
function req(path,more={}){return {url:'https://oficora.com.br'+path,method:'GET',mode:'navigate',headers:new Headers(),...more};}
test('install caches exactly seven credential-free public resources, no takeover',async()=>{
 const s=setup();await s.lifecycle('install');assert.equal(s.writes.length,7);assert.ok(s.writes.every(x=>new URL(x).pathname.startsWith('/pwa/')));assert.deepEqual(s.flags(),{skipped:false,claimed:false});
});
test('failed installation rejects and leaves active version storage untouched',async()=>{
 const s=setup(true);s.stores.set('oficora-pwa-shell-old',new Map());await assert.rejects(s.lifecycle('install'));assert.equal(s.writes.length,0);assert.ok(s.stores.has('oficora-pwa-shell-old'));
});
test('shell installation rejects private or no-store responses',async()=>{
 for(const value of ['private,max-age=60','no-store']){
  const s=setup();s.ctx.fetch=async()=>{const r=new Response('PRIVATE',{headers:{'cache-control':value}});Object.defineProperty(r,'type',{value:'basic'});return r;};await assert.rejects(s.lifecycle('install'));assert.equal(s.writes.length,0);
 }
});
test('shell installation fetches without credentials and rejects redirects',async()=>{
 const s=setup();const seen=[];s.ctx.fetch=async r=>{seen.push(r);const response=new Response('PUBLIC');Object.defineProperty(response,'type',{value:'basic'});Object.defineProperty(response,'redirected',{value:true});return response;};await assert.rejects(s.lifecycle('install'));assert.ok(seen.every(r=>r.credentials==='omit'&&r.redirect==='error'));assert.equal(s.writes.length,0);
});
test('activation removes only this apps old cache prefix',async()=>{
 const s=setup();s.stores.set('oficora-pwa-shell-old',new Map());s.stores.set('other-app',new Map());await s.lifecycle('activate');assert.ok(!s.stores.has('oficora-pwa-shell-old'));assert.ok(s.stores.has('other-app'));assert.deepEqual(s.flags(),{skipped:false,claimed:false});
});
test('POST, external calls and private API requests are not intercepted',async()=>{
 const s=setup();for(const r of [req('/campus/order.php',{method:'POST'}),req('/campus/order.php',{mode:'cors'}),req('/',{url:'https://mercadopago.com.br/pay'})])assert.equal(await s.fetchEvent(r),undefined);assert.equal(s.writes.length,0);
});
test('paid file downloads are never replaced or persisted',async()=>{
 const s=setup();for(const p of ['/campus/pluginfile.php/1/a.pdf','/campus/draftfile.php/1/a','/campus/enrol/oficoramp/downloads.php?id=1','/campus/mod/customcert/view.php?id=3'])assert.equal(await s.fetchEvent(req(p)),undefined);
});
test('query variants and authorization do not use shell cache',async()=>{
 const s=setup();assert.equal(await s.fetchEvent(req('/pwa/app.js?token=abc',{mode:'cors'})),undefined);
 assert.equal(await s.fetchEvent(req('/pwa/icons/icon-192.png',{mode:'cors',headers:new Headers({Authorization:'Bearer qa'})})),undefined);assert.equal(s.writes.length,0);
});
test('navigations preserve redirects/errors and force no-store without cache writes',async()=>{
 const s=setup();let seen;s.ctx.fetch=async r=>{seen=r;return new Response('NOT FOUND',{status:404});};
 const r=await s.fetchEvent(new Request('https://oficora.com.br/campus/course/view.php?id=1'));
 // Native Request has mode cors in node: set navigate in a real clone-shaped request.
 const fake=req('/campus/course/view.php?id=1');
 // Worker Request constructor reads input objects as URL strings in Node. Use an actual request
 // with overridden mode; Chromium integration test covers real browser navigation.
 const nav=new Request(fake.url);Object.defineProperty(nav,'mode',{value:'navigate'});
 const out=await s.fetchEvent(nav);assert.equal(out.status,404);assert.equal(seen.cache,'no-store');assert.equal(s.writes.length,0);
});
test('offline fallback is generic503 and does not expose requested query or user',async()=>{
 const s=setup();await s.lifecycle('install');s.ctx.fetch=async()=>{throw new Error('offline')};
 const nav=new Request('https://oficora.com.br/campus/course/view.php?token=SECRET');Object.defineProperty(nav,'mode',{value:'navigate'});
 const out=await s.fetchEvent(nav);assert.equal(out.status,503);assert.equal(out.headers.get('cache-control'),'no-store');assert.ok(!(await out.text()).includes('SECRET'));assert.equal(s.writes.length,7);
});

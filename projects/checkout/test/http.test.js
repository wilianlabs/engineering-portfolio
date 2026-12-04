import test from 'node:test';import assert from 'node:assert/strict';import {spawn} from 'node:child_process';import {mkdtemp,rm} from 'node:fs/promises';import {tmpdir} from 'node:os';import {join,resolve,sep} from 'node:path';import {randomUUID,createHash} from 'node:crypto';import {once} from 'node:events';import net from 'node:net';import Stripe from 'stripe';import {database,checkout} from '../core.js';
test('HTTP preserva corpo assinado, isola pedido e persiste pagamento',async()=>{
 const folder=await mkdtemp(join(tmpdir(),'checkout-test-')),path=join(folder,'orders.sqlite'),db=database(path),token='a'.repeat(64),owner=createHash('sha256').update(token).digest('hex');
 const stub={checkout:{sessions:{create:async()=>({id:'cs_test_http',livemode:false,url:'https://checkout.stripe.com/c/pay/cs_test_http'})}}};
 const order=await checkout(db,stub,{owner,request:randomUUID(),product:'oficina-demo',baseUrl:'http://localhost:3003'});db.close();
 const probe=net.createServer();await new Promise(r=>probe.listen(0,'127.0.0.1',r));const port=probe.address().port;await new Promise(r=>probe.close(r));
 const secret='whsec_synthetic_http_only',stripe=new Stripe('sk_test_synthetic_http_only');
 const child=spawn(process.execPath,['server.js'],{cwd:join(import.meta.dirname,'..'),env:{...process.env,PORT:String(port),BASE_URL:`http://localhost:${port}`,DB_PATH:path,STRIPE_SECRET_KEY:'sk_test_synthetic_http_only',STRIPE_WEBHOOK_SECRET:secret},stdio:['ignore','pipe','pipe']});
 try{
  await Promise.race([once(child.stdout,'data'),once(child,'exit').then(()=>{throw Error('Servidor encerrou antes de iniciar.');}),new Promise((_,reject)=>{const timer=setTimeout(()=>reject(Error('Timeout do servidor')),10000);timer.unref();})]);
  const base=`http://127.0.0.1:${port}`,cookie={Cookie:'demo_owner='+token};
  assert.equal((await fetch(base+'/api/orders/'+order.id)).status,404);
  assert.equal((await fetch(base+'/api/orders/'+order.id,{headers:cookie})).status,200);
  assert.equal((await fetch(base+'/api/checkout',{method:'POST',headers:cookie,body:'{}'})).status,403);
  const event={id:'evt_http',type:'checkout.session.completed',livemode:false,data:{object:{id:'cs_test_http',livemode:false,metadata:{order_id:order.id},client_reference_id:order.id,amount_total:4900,currency:'brl',payment_status:'paid'}}};
  const payload=JSON.stringify(event),signature=stripe.webhooks.generateTestHeaderString({payload,secret});
  assert.equal((await fetch(base+'/webhook',{method:'POST',body:payload})).status,400);
  const send=()=>fetch(base+'/webhook',{method:'POST',headers:{'Stripe-Signature':signature},body:payload});
  assert.equal((await send()).status,200);assert.deepEqual(await(await send()).json(),{duplicate:true});
  assert.equal((await(await fetch(base+'/api/orders/'+order.id,{headers:cookie})).json()).status,'paid');
 }finally{child.kill();await once(child,'exit');const check=database(path);try{assert.equal(check.prepare('SELECT status FROM orders').get().status,'paid');}finally{check.close();assert.ok(resolve(folder).startsWith(resolve(tmpdir())+sep+'checkout-test-'));await rm(folder,{recursive:true,force:true});}}
});

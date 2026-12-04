import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createApp } from '../server.js';
import { openStore } from '../store.js';
import { createWorker, enqueue } from '../jobs.js';
import { visitPeriod } from '../customer.js';

test('horários: datas impossíveis, precisão, fuso, passado e duração',()=>{
  for(const [a,b] of [['2032-02-30T10:00:00Z','2032-03-01T11:00:00Z'],['2032-07-10T10:00','2032-07-10T11:00'],['2000-01-01T10:00:00Z','2000-01-01T11:00:00Z'],['2032-07-10T10:00:00Z','2032-07-10T14:00:00Z'],['2032-07-10T10:00:00Z','2032-07-10T10:00:00Z']]) assert.throws(()=>visitPeriod(a,b));
  assert.equal(visitPeriod('2032-02-29T10:00:00Z','2032-02-29T11:00:00Z')[1]-visitPeriod('2032-02-29T10:00:00Z','2032-02-29T11:00:00Z')[0],3600000);
});

test('contas e agenda: isolamento, concorrência, edição, logout e persistência',async()=>{
  const folder=await mkdtemp(resolve(import.meta.dirname,'../test-db-')),dbPath=resolve(folder,'test.sqlite');
  let app=await createApp({dbPath,password:'admin-only-test-password'}),base;
  const listen=async()=>{await new Promise(r=>app.server.listen(0,'127.0.0.1',r));base=`http://127.0.0.1:${app.server.address().port}`;};
  const close=()=>new Promise(r=>app.server.close(r));
  const call=async(path,method='GET',data,cookie='',extra={})=>{
    const res=await fetch(base+path,{method,headers:{'Content-Type':'application/json','X-Requested-With':'pousada',Cookie:cookie,...extra},body:data===undefined?undefined:JSON.stringify(data)});
    return {status:res.status,data:await res.json(),cookie:res.headers.get('set-cookie')?.split(';')[0]};
  };
  const credentials={name:'Ana Exemplo',email:'ana@example.invalid',password:'test-only-passphrase'};
  const visit={starts_at:'2032-08-01T13:00:00.000Z',ends_at:'2032-08-01T14:00:00.000Z'};
  try {
    await listen();
    assert.equal((await call('/api/appointments')).status,401);
    assert.equal((await call('/api/account/register','POST',{...credentials,password:'short'})).status,400);
    assert.equal((await call('/api/account/register','POST',credentials,'',{Origin:'https://foreign.example'})).status,403);
    const a=await call('/api/account/register','POST',credentials);assert.equal(a.status,201);assert.ok(a.cookie);
    const b=await call('/api/account/register','POST',{...credentials,name:'Beto Exemplo',email:'beto@example.invalid'});assert.equal(b.status,201);
    assert.equal((await call('/api/account/register','POST',credentials)).status,409);
    assert.equal((await call('/api/admin/mail','GET',undefined,a.cookie)).status,401);
    const results=await Promise.all([call('/api/appointments','POST',visit,a.cookie),call('/api/appointments','POST',visit,b.cookie)]);
    assert.deepEqual(results.map(r=>r.status).sort(),[201,409]);
    const winner=results.findIndex(r=>r.status===201), owner=winner===0?a:b, other=winner===0?b:a, saved=results[winner].data;
    const route='/api/appointments/'+saved.id;
    assert.equal((await call('/api/appointments','GET',undefined,other.cookie)).data.appointments.length,0);
    for(const method of ['GET','PATCH','DELETE']) assert.equal((await call(route,method,method==='GET'?undefined:{...visit,version:1},other.cookie)).status,404);
    assert.equal((await call(route,'PATCH',{...visit,version:1,starts_at:'2032-08-01T14:00:00Z',ends_at:'2032-08-01T15:00:00Z'},owner.cookie)).status,200);
    assert.equal((await call(route,'DELETE',{version:1},owner.cookie)).status,409);
    assert.equal((await call('/api/appointments','POST',visit,other.cookie)).status,201); // Adjacent visits allowed.
    assert.equal((await call(route,'DELETE',{version:2},owner.cookie)).status,200);
    assert.equal((await call(route,'PATCH',{...visit,version:3},owner.cookie)).status,409);
    await close();app=await createApp({dbPath,password:'admin-only-test-password'});await listen();
    assert.equal((await call(route,'GET',undefined,owner.cookie)).data.status,'cancelled');
    assert.equal((await call('/api/account/logout','POST',{},owner.cookie)).status,200);
    assert.equal((await call('/api/account/me','GET',undefined,owner.cookie)).status,401);
    const auth=await call('/api/account/login','POST',credentials);assert.equal(auth.status,200);
    assert.equal((await call('/api/account/login','POST',{...credentials,password:'wrong-long-password'})).status,401);
    const check=openStore(dbPath);
    assert.equal(check.db.prepare('SELECT count(*) AS n FROM demo_mailbox').get().n,0); // HTTP never runs transport.
    assert.ok(check.db.prepare('SELECT count(*) AS n FROM mail_jobs').get().n>=5);
    const users=check.db.prepare('SELECT * FROM customers').all();assert.notEqual(users[0].salt,users[1].salt);assert.notEqual(users[0].password_hash,users[1].password_hash);
    check.db.close();
  } finally {await close();await rm(folder,{recursive:true,force:true});}
});

test('fila: deduplicação, workers concorrentes, leases, retentativas e falha final',()=>{
  const store=openStore(':memory:');let time=1000;
  const worker=createWorker(store,{now:()=>time,leaseMs:100});
  try {
    enqueue(store.db,'one','teste@example.invalid','Assunto','Corpo',time);
    enqueue(store.db,'one','teste@example.invalid','Assunto','Corpo',time);
    assert.equal(store.db.prepare('SELECT count(*) AS n FROM mail_jobs').get().n,1);
    const job=worker.claim();assert.equal(worker.claim(),null);
    time+=101;const recovered=worker.claim();assert.equal(recovered.attempts,2);
    assert.equal(worker.complete(job),false);assert.equal(worker.complete(recovered),true);assert.equal(worker.complete(recovered),false);
    assert.equal(store.db.prepare('SELECT count(*) AS n FROM demo_mailbox').get().n,1);
    enqueue(store.db,'two','teste@example.invalid','Falha','Corpo',time);
    for(let attempt=1;attempt<=3;attempt++){const j=worker.claim();assert.equal(j.attempts,attempt);worker.reject(j);assert.equal(worker.claim(),null);time+=10000;}
    assert.equal(store.db.prepare("SELECT state FROM mail_jobs WHERE event_key='two'").get().state,'failed');
    enqueue(store.db,'crashes','teste@example.invalid','Crash','Corpo',time);
    for(let i=0;i<3;i++){assert.ok(worker.claim());time+=101;}
    assert.equal(worker.claim(),null);assert.equal(store.db.prepare("SELECT state FROM mail_jobs WHERE event_key='crashes'").get().state,'failed');
  }finally{store.db.close();}
});

test('fila persistida: outro processo lógico entrega depois de reabrir o banco',async()=>{
  const folder=await mkdtemp(resolve(import.meta.dirname,'../test-db-')),path=resolve(folder,'queue.sqlite');
  let store=openStore(path);createWorker(store);enqueue(store.db,'persistent','worker@example.invalid','Persistência','Teste');store.db.close();
  try{store=openStore(path);const worker=createWorker(store);assert.equal(worker.runOnce().state,'sent');assert.equal(worker.runOnce(),null);assert.equal(store.db.prepare('SELECT count(*) AS n FROM demo_mailbox').get().n,1);}finally{store.db.close();await rm(folder,{recursive:true,force:true});}
});

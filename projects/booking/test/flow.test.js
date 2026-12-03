import test from 'node:test';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createApp } from '../server.js';
import { dates } from '../store.js';

test('datas reais, ordem e limite de noites',()=>{
  assert.throws(()=>dates('2030-02-30','2030-03-04'));
  assert.throws(()=>dates('2030-05-01','2030-05-01'));
  assert.throws(()=>dates('2000-01-01','2000-01-02'));
  assert.throws(()=>dates('2030-01-01','2030-02-15'));
  assert.equal(dates('2032-02-28','2032-03-01'),2);
});

test('fluxo HTTP, proteção, conflitos, concorrência e persistência',async()=>{
  // The test database stays in the project and never touches the demo database.
  const folder=await mkdtemp(resolve(import.meta.dirname,'../test-db-'));
  const password=randomBytes(24).toString('hex'), dbPath=resolve(folder,'test.sqlite');
  let app=await createApp({dbPath,password});
  let base, cookie='';
  const listen=async()=>{await new Promise(resolve=>app.server.listen(0,'127.0.0.1',resolve));base=`http://127.0.0.1:${app.server.address().port}`;};
  const close=()=>new Promise(resolve=>app.server.close(resolve));
  const call=async(path,method='GET',value,headers={})=>{
    const response=await fetch(base+path,{method,headers:{'Content-Type':'application/json','X-Requested-With':'pousada',Cookie:cookie,...headers},body:value===undefined ? undefined : JSON.stringify(value)});
    return {status:response.status,data:await response.json(),headers:response.headers};
  };
  const booking={room_id:1,check_in:'2032-07-10',check_out:'2032-07-13',guests:2,name:'Visitante Teste',email:'teste@example.invalid',phone:'00000000000'};
  try {
    await listen();
    assert.equal((await call('/api/admin/state')).status,401);
    assert.equal((await call('/api/login','POST',{password:'incorreta'})).status,401);
    assert.equal((await call('/api/login','POST',{password},{Origin:'https://outro.example'})).status,403);
    assert.equal((await call('/api/login','POST',{password},{'X-Requested-With':''})).status,403);
    const auth=await call('/api/login','POST',{password});assert.equal(auth.status,200);
    assert.match(auth.headers.get('set-cookie'),/HttpOnly; SameSite=Strict/);
    cookie=auth.headers.get('set-cookie').split(';')[0];
    assert.equal((await call('/api/admin/state')).status,200);
    assert.equal((await call('/api/reservations','POST',{...booking,guests:3})).status,400);
    assert.equal((await call('/api/reservations','POST',{...booking,email:'inválido'})).status,400);
    assert.equal((await call('/api/reservations','POST',{...booking,check_out:booking.check_in})).status,400);
    const parallel=await Promise.all([call('/api/reservations','POST',booking),call('/api/reservations','POST',booking)]);
    assert.deepEqual(parallel.map(r=>r.status).sort(),[201,409]);
    const saved=parallel.find(r=>r.status===201).data;
    assert.equal(saved.status,'pendente');assert.equal(saved.total,840);
    const availability=await call('/api/rooms?check_in=2032-07-10&check_out=2032-07-13&guests=2');
    assert.equal(availability.data.rooms[0].available,false);
    const adjacent=await call('/api/reservations','POST',{...booking,check_in:'2032-07-13',check_out:'2032-07-14'});assert.equal(adjacent.status,201);
    const route='/api/admin/reservations/'+saved.id;
    assert.equal((await call(route,'PATCH',{status:'confirmada'})).status,200);
    const block={room_id:1,check_in:booking.check_in,check_out:booking.check_out,reason:'Manutenção fictícia'};
    assert.equal((await call('/api/admin/blocks','POST',block)).status,409);
    assert.equal((await call(route,'PATCH',{status:'cancelada'})).status,200);
    assert.equal((await call('/api/admin/blocks','POST',block)).status,201);
    assert.equal((await call('/api/reservations','POST',booking)).status,409);
    assert.equal((await call(route,'PATCH',{status:'confirmada'})).status,409);
    const state=await call('/api/admin/state');
    assert.equal((await call('/api/admin/blocks/'+state.data.blocks[0].id,'DELETE')).status,200);
    assert.equal((await call(route,'PATCH',{status:'pendente'})).status,200);
    assert.equal((await call(route,'PATCH',{status:'paga'})).status,400);
    assert.equal((await call('/api/admin/logout','POST',{})).status,200);
    assert.equal((await call('/api/admin/state')).status,401);
    for(const path of ['/server.js','/data/reservas.sqlite','/.env','/assets/../../../server.js']) assert.equal((await fetch(base+path)).status,404);
    for(const path of ['/','/portfolio/caso-pousada.html','/pousada/','/pousada/admin','/assets/style.css','/assets/booking.js','/assets/paisagem.svg']) assert.equal((await fetch(base+path)).status,200);
    await close();app=await createApp({dbPath,password});await listen();
    assert.equal((await call('/api/admin/state')).status,401);
    const auth2=await call('/api/login','POST',{password});cookie=auth2.headers.get('set-cookie').split(';')[0];
    const persisted=await call('/api/admin/state');assert.equal(persisted.data.reservations.length,2);assert.equal(persisted.data.reservations.find(r=>r.id===saved.id).status,'pendente');
    for(let i=0;i<8;i++)await call('/api/login','POST',{password:'falha'});
    assert.equal((await call('/api/login','POST',{password:'falha'})).status,429);
  } finally {await close();await rm(folder,{recursive:true,force:true});}
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {request, availabilityPath} from '../react/api.js';
import {createApp} from '../server.js';

test('React API client exercises availability, reservation and stale availability conflict against real server', async () => {
  const {server} = await createApp({dbPath:':memory:'});
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  const fetcher = (path, options) => fetch(base+path,options);
  try {
    const query = {check_in:'2033-04-10',check_out:'2033-04-12',guests:'2'};
    const catalog = await request(availabilityPath(query), undefined, fetcher);
    assert.equal(catalog.rooms[0].available,true);
    const payload = {...query,guests:2,room_id:1,name:'Pessoa Fictícia',email:'teste@example.invalid',phone:'00000000000'};
    const saved = await request('/api/reservations',payload,fetcher);
    assert.equal(saved.status,'pendente');
    assert.equal(saved.total,560);
    await assert.rejects(request('/api/reservations',payload,fetcher),error => error.status === 409);
    assert.equal((await request(availabilityPath(query),undefined,fetcher)).rooms[0].available,false);
    assert.equal((await fetch(base+'/pousada/react')).status,200);
    assert.equal((await fetch(base+'/assets/react.css')).status,200);
  } finally { await new Promise(resolve => server.close(resolve)); }
});

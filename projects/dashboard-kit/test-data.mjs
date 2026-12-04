import test from 'node:test';import assert from 'node:assert/strict';import {readDataset} from './data.js';
const config={url:()=> 'https://public.example/data',normalize:raw=>({rows:raw})};
test('falha HTTP/rede não cai em amostra silenciosamente; nova tentativa funciona',async()=>{
  let calls=0;await assert.rejects(readDataset(config,{mode:'live',query:'a',fetcher:async()=>{calls++;return{ok:false,status:503};}}),/503/);assert.equal(calls,1);
  await assert.rejects(readDataset(config,{mode:'live',query:'a',fetcher:async()=>{throw Error('offline');}}),/offline/);
  assert.deepEqual((await readDataset(config,{mode:'live',query:'a',fetcher:async()=>({ok:true,json:async()=>[]})})).result.rows,[]);
});
test('amostra conserva data de captura, exige payload e nunca se declara atualização atual',async()=>{
  const received='2026-12-04T00:00:00Z';const result=await readDataset(config,{mode:'sample',query:'a',fetcher:async()=>({ok:true,json:async()=>({capturedAt:received,payloads:{a:[1]}})}),now:()=> '2099-01-01T00:00:00Z'});assert.equal(result.received,received);
  await assert.rejects(readDataset(config,{mode:'sample',query:'a',fetcher:async()=>({ok:true,json:async()=>({})})}),/Amostra/);
});

import test from 'node:test';import assert from 'node:assert/strict';
import {transition,decode,persist,KEY} from '../public/model.js';
const task={id:'sample',title:'Implementar',description:'Exemplo',stage:'todo'};
test('CRUD e movimento preservam origem; exclusão e entradas inválidas',()=>{
  const empty=Object.freeze([]),added=transition(empty,{type:'add',task});assert.equal(empty.length,0);
  const moved=transition(added,{type:'move',id:task.id,stage:'doing'});assert.equal(added[0].stage,'todo');assert.equal(moved[0].stage,'doing');
  const edited=transition(moved,{type:'edit',id:task.id,title:' Alterada ',description:''});assert.equal(edited[0].title,'Alterada');assert.equal(edited[0].stage,'doing');
  assert.deepEqual(transition(edited,{type:'remove',id:task.id}),[]);
  assert.throws(()=>transition(added,{type:'add',task}));assert.throws(()=>transition(added,{type:'move',id:task.id,stage:'unknown'}));assert.throws(()=>transition(added,{type:'remove',id:'missing'}));assert.throws(()=>transition([],{type:'add',task:{...task,title:'  '}}));
});
test('persistência recarregável e falha de quota não transforma estado em sucesso',()=>{
  const saved=new Map(),storage={setItem:(k,v)=>saved.set(k,v)};persist(storage,[task]);assert.deepEqual(decode(saved.get(KEY)),[task]);assert.deepEqual(decode(null),[]);
  assert.throws(()=>persist({setItem(){throw Error('Quota');}},[task]),/Quota/);
  for(const raw of ['invalid','{}',JSON.stringify({version:1,tasks:[task,task]}),JSON.stringify({version:1,tasks:[{...task,stage:'x'}]})])assert.throws(()=>decode(raw));
});

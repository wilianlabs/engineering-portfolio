import test from 'node:test';import assert from 'node:assert/strict';
import {normalize} from '../public/config.js';
const variable=(id,unit,value)=>({id,unidade:unit,resultados:[{series:[{localidade:{id:'4106902',nome:'Curitiba (PR)'},serie:{'2022':value}}]}]});
test('preserva unidade/período e marcadores ausentes não viram zero',()=>{const data=normalize([variable('93','Pessoas','1773718'),variable('614','Habitante por quilômetro quadrado','...')]);assert.equal(data.period,'Censo 2022');assert.equal(data.rows[0].values['93'],1773718);assert.equal(data.rows[0].values['614'],null);assert.equal(data.rows[0].values['6318'],null);});
test('recusa formato e unidade inesperados, mantendo vazio explícito',()=>{assert.throws(()=>normalize({}));assert.throws(()=>normalize([variable('93','Dólares','1')]));assert.deepEqual(normalize([]).rows,[]);});

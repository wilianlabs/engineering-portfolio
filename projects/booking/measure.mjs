// Local HTTP measurement, not Lighthouse, rendering time or a production benchmark.
import { writeFile, mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
const base=process.env.DEMO_URL||'http://127.0.0.1:3000';
if(!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(base)) throw Error('Esta medição é restrita ao servidor local.');
const paths=['/pousada/','/assets/style.css','/assets/booking.js','/assets/common.js','/assets/paisagem.svg','/assets/quarto.svg','/pousada/agenda','/assets/agenda.js'];
const results=[];
for(const path of paths){
  const times=[];let bytes=0;
  for(let i=0;i<11;i++){const start=performance.now(),res=await fetch(base+path);if(!res.ok)throw Error(`${path}: ${res.status}`);bytes=(await res.arrayBuffer()).byteLength;if(i>0)times.push(performance.now()-start);}
  times.sort((a,b)=>a-b);results.push({path,bytes,medianMs:Number(((times[4]+times[5])/2).toFixed(2)),maxMs:Number(times.at(-1).toFixed(2))});
}
const report={measuredAt:new Date().toISOString(),runtime:process.version,platform:process.platform,base,conditions:'Loopback; uma requisição de aquecimento e dez medidas sequenciais por recurso; sem limitação de CPU/rede; inclui leitura do corpo; não mede renderização/Core Web Vitals; outros processos podem afetar resultados.',results};
await mkdir(resolve(import.meta.dirname,'docs'),{recursive:true});
await writeFile(resolve(import.meta.dirname,'docs/http-measurement.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));

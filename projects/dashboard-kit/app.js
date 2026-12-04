import * as config from './config.js';
import {chartRows,drawChart} from './chart.js';
import {readDataset} from './data.js';
const $=s=>document.querySelector(s);let dataset=null,requestId=0,controller=null;
const number=v=>v===null||v===undefined?'Não disponível':v.toLocaleString('pt-BR',{maximumFractionDigits:2});
for(const [id,value]of Object.entries({brand:config.brand,title:config.title,eyebrow:config.eyebrow,description:config.description,limitation:config.limitation}))$('#'+id).textContent=value;
document.title=config.brand+' · Painel';$('#source-link').href=config.docs;$('#license-link').href=config.license;
for(const q of config.queries){const o=document.createElement('option');o.value=q.id;o.textContent=q.label;$('#query').append(o);}
for(const m of config.metrics){const o=document.createElement('option');o.value=m.key;o.textContent=`${m.label} (${m.unit})`;$('#metric').append(o);}
function render(){
  if(!dataset)return;
  const focus=dataset.rows.find(r=>r.id===$('#focus').value)||dataset.rows[0];$('#cards').replaceChildren();$('#focus-label').textContent=focus?'Destaque: '+focus.label:'Sem dados';
  for(const metric of config.metrics){const div=document.createElement('div');div.className='card';const label=document.createElement('span'),value=document.createElement('strong'),unit=document.createElement('span');label.textContent=metric.label;value.textContent=number(focus?.values[metric.key]);unit.textContent=metric.unit+' · '+dataset.period;div.append(label,value,unit);$('#cards').append(div);}
  const metric=config.metrics.find(m=>m.key===$('#metric').value),rows=chartRows(dataset.rows,metric.key,$('#filter').value);$('#chart-title').textContent=metric.label+' · '+dataset.period;$('#empty').hidden=rows.length>0;drawChart($('#chart'),rows,metric.unit);
  const table=$('#table');table.replaceChildren();const head=document.createElement('thead'),tr=document.createElement('tr');for(const name of ['Referência',...config.metrics.map(m=>m.label+' ('+m.unit+')')]){const th=document.createElement('th');th.scope='col';th.textContent=name;tr.append(th);}head.append(tr);table.append(head);const body=document.createElement('tbody');for(const row of rows){const tr=document.createElement('tr');for(const value of [row.label,...config.metrics.map(m=>number(row.values[m.key]))]){const td=document.createElement('td');td.textContent=value;tr.append(td);}body.append(tr);}table.append(body);
}
async function load(mode){
  const id=++requestId;controller?.abort();const requestController=new AbortController();controller=requestController;const signal=requestController.signal,timeout=setTimeout(()=>requestController.abort(),12000),query=$('#query').value;
  dataset=null;$('#data').hidden=true;$('#source').textContent='';$('#status').className='';$('#status').textContent='Carregando dados…';$('#live').disabled=true;$('#sample').disabled=true;
  try{
    const {result,received}=await readDataset(config,{mode,query,signal});
    if(id!==requestId)return;dataset=result;$('#focus').replaceChildren();for(const row of result.rows){const option=document.createElement('option');option.value=row.id;option.textContent=row.label;$('#focus').append(option);}$('#filter').value='';$('#data').hidden=false;
    $('#status').className=mode==='sample'?'sample':'';$('#status').textContent=mode==='sample'?'MODO AMOSTRA — fotografia documentada; não representa atualização ao vivo.':result.rows.length?'Dados consultados na fonte.':'A fonte não retornou registros.';
    $('#source').textContent=`Fonte: ${config.source}. Referência: ${result.period}. ${mode==='sample'?'Amostra coletada':'Consulta realizada'} em ${new Date(received).toLocaleString('pt-BR')}. ${result.note||''}`;render();
  }catch(error){if(id!==requestId)return;$('#status').className='error';$('#status').textContent=(error.name==='AbortError'?'A consulta excedeu 12 segundos.':error.message)+' Tente novamente ou escolha a amostra documentada.';}
  finally{clearTimeout(timeout);if(id===requestId){$('#live').disabled=false;$('#sample').disabled=false;}}
}
$('#live').onclick=()=>load('live');$('#sample').onclick=()=>load('sample');$('#query').onchange=()=>load('live');for(const id of ['focus','metric','filter'])$('#'+id).addEventListener('input',render);load('live');

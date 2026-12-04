import {api,message,escapeHTML} from './common.js';
const $=selector=>document.querySelector(selector), notice=$('#notice');
const format=time=>new Date(time).toLocaleString('pt-BR',{dateStyle:'short',timeStyle:'short'});
const local=time=>{const d=new Date(time);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);};
let editing=null, rows=[];
$('#timezone').textContent=Intl.DateTimeFormat().resolvedOptions().timeZone;
function reset(){editing=null;$('#visit').reset();$('#form-title').textContent='Agendar visita';$('#save').textContent='Agendar';$('#discard').hidden=true;}
function signedOut(){rows=[];reset();$('#visits').replaceChildren();$('#auth').hidden=false;$('#account').hidden=true;}
async function load(){
  const data=await api('/api/appointments'); rows=data.appointments;
  $('#visits').innerHTML=rows.length ? rows.map(r=>`<article class="visit"><strong>${escapeHTML(format(r.starts_at))} → ${escapeHTML(format(r.ends_at))}</strong><p>${r.status==='scheduled'?'Agendada':'Cancelada'}</p>${r.status==='scheduled'?`<button data-edit="${r.id}" class="secondary">Alterar horário</button><button data-cancel="${r.id}" class="secondary">Cancelar visita</button>`:''}</article>`).join(''):'<p>Nenhuma visita. Escolha um horário para começar.</p>';
}
async function signedIn(user){$('#auth').hidden=true;$('#account').hidden=false;$('#greeting').textContent=`Olá, ${user.name}`;await load();}
async function action(button,fn){button.disabled=true;try{await fn();}catch(error){message(notice,error.message,true);if(error.status===401)signedOut();}finally{button.disabled=false;}}
for(const type of ['login','register']) $('#'+type).addEventListener('submit',event=>{
  event.preventDefault();const form=event.currentTarget, input=Object.fromEntries(new FormData(form));
  action(form.querySelector('button'),async()=>{const user=await api(`/api/account/${type}`,{method:'POST',body:JSON.stringify(input)});form.reset();await signedIn(user);message(notice,'Conta conectada. Sua agenda está pronta.');});
});
$('#logout').onclick=()=>action($('#logout'),async()=>{await api('/api/account/logout',{method:'POST',body:'{}'});signedOut();message(notice,'Sessão encerrada.');});
$('#refresh').onclick=()=>action($('#refresh'),load);
$('#discard').onclick=reset;
$('#visit').onsubmit=event=>{
  event.preventDefault();const input=Object.fromEntries(new FormData(event.currentTarget));
  action($('#save'),async()=>{
    const payload={starts_at:new Date(input.start).toISOString(),ends_at:new Date(input.end).toISOString(),...(editing?{version:editing.version}:{})};
    await api('/api/appointments'+(editing?`/${editing.id}`:''),{method:editing?'PATCH':'POST',body:JSON.stringify(payload)});
    reset();await load();message(notice,'Visita salva. A mensagem está na fila local de demonstração.');
  });
};
$('#visits').onclick=event=>{
  const button=event.target.closest('button');if(!button)return;
  const row=rows.find(r=>r.id===(button.dataset.edit||button.dataset.cancel));if(!row)return;
  if(button.dataset.edit){editing=row;$('#visit').elements.start.value=local(row.starts_at);$('#visit').elements.end.value=local(row.ends_at);$('#form-title').textContent='Alterar visita';$('#save').textContent='Salvar alteração';$('#discard').hidden=false;$('#visit').elements.start.focus();}
  else if(confirm('Cancelar esta visita demonstrativa?')) action(button,async()=>{await api(`/api/appointments/${row.id}`,{method:'DELETE',body:JSON.stringify({version:row.version})});reset();await load();message(notice,'Visita cancelada. Horário liberado.');});
};
api('/api/account/me').then(signedIn).catch(error=>{signedOut();if(error.status!==401)message(notice,'Não foi possível conectar. Recarregue para tentar novamente.',true);});

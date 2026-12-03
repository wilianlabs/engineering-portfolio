import {api,money,dateBR,message,escapeHTML as esc} from './common.js';
const login=document.querySelector('#login-panel'), dashboard=document.querySelector('#dashboard'), notice=document.querySelector('#admin-message');
let state;
const roomName=id=>state.rooms.find(r=>r.id===id)?.name || 'Quarto';
function renderReservations(){
  const filter=document.querySelector('#status-filter').value;
  const rows=state.reservations.filter(r=>!filter || r.status===filter);
  document.querySelector('#reservations').innerHTML=rows.length ? `<table><caption class="admin-note">Reservas fictícias · ${rows.length} registro(s)</caption><thead><tr><th scope="col">Hóspede / protocolo</th><th scope="col">Estadia</th><th scope="col">Valor fictício</th><th scope="col">Status</th><th scope="col">Alterar status</th></tr></thead><tbody>${rows.map(r=>`<tr><td><strong>${esc(r.name)}</strong><p>${esc(r.email)}<br>${esc(r.phone)}<br>${esc(r.id)}</p></td><td>${roomName(r.room_id)}<p>${dateBR(r.check_in)} a ${dateBR(r.check_out)}<br>${r.guests} hóspede(s)</p></td><td>${money(r.total)}</td><td><span class="status ${r.status}">${r.status}</span></td><td><form class="status-form" data-id="${r.id}"><label><span class="admin-note">Novo status</span><select name="status" aria-label="Status da solicitação ${r.id}">${['pendente','confirmada','cancelada'].map(s=>`<option ${s===r.status ? 'selected' : ''}>${s}</option>`).join('')}</select></label><button class="secondary small" type="submit">Salvar</button></form></td></tr>`).join('')}</tbody></table>` : '<p class="notice">Nenhuma solicitação neste filtro. Faça uma reserva no site para experimentar o fluxo.</p>';
}
function render(){
  document.querySelector('#stats').innerHTML=['pendente','confirmada','cancelada'].map((s,i)=>`<div class="stat"><strong>${state.reservations.filter(r=>r.status===s).length}</strong><span>${['Pendentes','Confirmadas','Canceladas'][i]}</span></div>`).join('');
  renderReservations();
  document.querySelector('#blocks').innerHTML=state.blocks.length ? state.blocks.map(b=>`<div class="block-row"><p><strong>${roomName(b.room_id)}</strong> · ${dateBR(b.check_in)} a ${dateBR(b.check_out)}<br>${esc(b.reason)}</p><button class="secondary small" data-unblock="${b.id}">Remover bloqueio</button></div>`).join('') : '<p class="admin-note">Nenhum bloqueio cadastrado.</p>';
}
function showLogin(){login.hidden=false;dashboard.hidden=true;document.querySelector('#logout').hidden=true;state=null;document.querySelector('#reservations').replaceChildren();}
async function refresh(){
  state=await api('/api/admin/state');login.hidden=true;dashboard.hidden=false;document.querySelector('#logout').hidden=false;
  document.querySelector('#block-room').innerHTML=state.rooms.map(r=>`<option value="${r.id}">${r.name}</option>`).join('');render();
}
function error(e){if(e.status===401){showLogin();message(document.querySelector('#login-message'),'Sua sessão terminou. Entre novamente.',true);}else message(notice,e.message,true);}
document.querySelector('#login-form').addEventListener('submit',async e=>{
  e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;
  try{await api('/api/login',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});e.target.reset();await refresh();message(notice,'Acesso autorizado. Os dados desta área são demonstrativos.');}
  catch(e){message(document.querySelector('#login-message'),e.message,true);}finally{button.disabled=false;}
});
document.querySelector('#logout').onclick=async()=>{try{await api('/api/admin/logout',{method:'POST',body:'{}'});showLogin();message(document.querySelector('#login-message'),'Sessão encerrada.');}catch(e){error(e);}};
document.querySelector('#status-filter').onchange=renderReservations;
document.querySelector('#reservations').addEventListener('submit',async e=>{
  if(!e.target.matches('.status-form'))return;e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;
  try{const status=new FormData(e.target).get('status');await api('/api/admin/reservations/'+e.target.dataset.id,{method:'PATCH',body:JSON.stringify({status})});await refresh();message(notice,`Status alterado para ${status}. Nenhuma mensagem foi enviada ao hóspede.`);}
  catch(e){error(e);}finally{button.disabled=false;}
});
document.querySelector('#block-form').addEventListener('submit',async e=>{
  e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;
  try{const b=Object.fromEntries(new FormData(e.target));b.room_id=Number(b.room_id);await api('/api/admin/blocks',{method:'POST',body:JSON.stringify(b)});e.target.reset();await refresh();message(notice,'Período bloqueado. O quarto não receberá novas solicitações nessas datas.');}
  catch(e){error(e);}finally{button.disabled=false;}
});
document.querySelector('#blocks').onclick=async e=>{
  const button=e.target.closest('[data-unblock]');if(!button)return;button.disabled=true;
  try{await api('/api/admin/blocks/'+button.dataset.unblock,{method:'DELETE'});await refresh();message(notice,'Bloqueio removido.');}catch(e){error(e);}finally{button.disabled=false;}
};
try{await refresh();}catch(e){if(e.status!==401)message(document.querySelector('#login-message'),e.message,true);}

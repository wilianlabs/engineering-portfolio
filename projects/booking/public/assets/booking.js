import {api,money,dateBR,message,escapeHTML as esc} from './common.js';
const search=document.querySelector('#search'), grid=document.querySelector('#rooms'), searchMessage=document.querySelector('#search-message');
const dialog=document.querySelector('#booking-dialog'), form=document.querySelector('#booking-form');
let result, selection=null, query=null, requestNumber=0;
function render() {
  grid.innerHTML=result.rooms.map(r=>`<article class="room"><img src="/assets/quarto.svg" alt="Ilustração conceitual da ${r.name}; ambiente fictício" loading="lazy"><div class="room-body"><div class="room-meta">Até ${r.capacity} hóspedes · ${r.area}</div><h3>${r.name}</h3><p>${r.description}</p><ul class="amenities">${r.amenities.map(a=>`<li>${a}</li>`).join('')}</ul><div class="price"><div><strong>${money(r.price)}</strong><small>por noite · valor fictício</small></div><button data-room="${r.id}" ${query && !r.available ? 'disabled' : ''} aria-label="${query && !r.available ? 'Indisponível' : 'Selecionar'} ${r.name}">${query ? r.available ? 'Solicitar reserva' : 'Indisponível' : 'Escolher datas'}</button></div>${query && r.available ? `<div class="total">${result.nights} noite(s) · Total ${money(r.total)}</div>` : ''}</div></article>`).join('');
}
async function searchRooms(scroll=false) {
  const seq=++requestNumber;
  const button=search.querySelector('button');button.disabled=true;
  try {
    const next=Object.fromEntries(new FormData(search));
    const loaded=await api('/api/rooms?'+new URLSearchParams(next));
    if(seq!==requestNumber)return;
    query=next;result=loaded;render();
    const count=result.rooms.filter(r=>r.available).length;
    message(searchMessage,count ? `${count} acomodação(ões) disponível(is) para ${dateBR(query.check_in)} a ${dateBR(query.check_out)}. Valores demonstrativos, sem cobrança.` : 'Nenhuma acomodação disponível. Tente outras datas ou menos hóspedes.');
    if(scroll)document.querySelector('#acomodacoes').scrollIntoView({block:'start'});
  }catch(e){query=null;if(result)render();message(searchMessage,e.message,true);}
  finally{button.disabled=false;}
}
search.addEventListener('submit',e=>{e.preventDefault();searchRooms(true);});
search.addEventListener('input',()=>{requestNumber++;query=null;if(result)render();message(searchMessage,'Datas ou hóspedes alterados. Consulte novamente para atualizar a disponibilidade.');});
grid.addEventListener('click',e=>{
  const button=e.target.closest('[data-room]');if(!button)return;
  if(!query){document.querySelector('#reservar').scrollIntoView();document.querySelector('#check-in').focus();return;}
  selection={...query,guests:Number(query.guests),room_id:Number(button.dataset.room)};
  const room=result.rooms.find(r=>r.id===selection.room_id);
  document.querySelector('#booking-summary').textContent=`${room.name} · ${dateBR(query.check_in)} a ${dateBR(query.check_out)} · ${selection.guests} hóspede(s) · ${money(room.total)} no total.`;
  form.reset();message(document.querySelector('#booking-error'),'');
  document.querySelector('#booking-content').hidden=false;document.querySelector('#booking-success').hidden=true;dialog.showModal();
});
const close=()=>dialog.close();document.querySelector('#close-dialog').onclick=close;document.querySelector('#done').onclick=close;
form.addEventListener('submit',async e=>{
  e.preventDefault();const button=form.querySelector('button[type=submit]');button.disabled=true;button.textContent='Enviando…';
  try {
    const values=Object.fromEntries(new FormData(form));delete values.demo;
    const saved=await api('/api/reservations',{method:'POST',body:JSON.stringify({...selection,...values})});
    document.querySelector('#booking-content').hidden=true;
    const success=document.querySelector('#booking-success');success.hidden=false;
    document.querySelector('#success-detail').textContent=`Protocolo ${saved.id}. Valor demonstrativo: ${money(saved.total)}. Guarde este número para localizar a solicitação na demonstração.`;success.focus();
    await searchRooms();
  }catch(e){message(document.querySelector('#booking-error'),e.message,true);}
  finally{button.disabled=false;button.textContent='Enviar solicitação';}
});
try {
  result=await api('/api/rooms');
  for(const el of search.querySelectorAll('input[type=date]'))el.min=result.today;
  render();
}catch(e){grid.innerHTML=`<p class="notice error">${esc(e.message)} Recarregue a página para tentar novamente.</p>`;}

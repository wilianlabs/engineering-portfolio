import {stages,labels,KEY,decode,transition,persist} from './model.js';
const $=s=>document.querySelector(s);let tasks=[],editing=null,blocked=false;
function node(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function announce(text,error=false){$('#notice').textContent=error?'':text;$('#failure').hidden=!error;$('#failure').textContent=error?text:'';}
function openEditor(task){editing=task?.id||null;$('#form').reset();$('#form-error').textContent='';$('#editor-title').textContent=task?'Editar tarefa':'Nova tarefa';$('#form').elements.title.value=task?.title||'';$('#form').elements.description.value=task?.description||'';$('#editor').showModal();}
function apply(action){
  if(blocked)throw Error('Armazenamento indisponível. Os dados existentes foram preservados.');
  const next=transition(tasks,action);persist(localStorage,next);tasks=next;render();
}
function safely(fn){try{fn();}catch(error){announce(error.message,true);}}
function render(){
  $('#board').replaceChildren();$('#total').textContent=tasks.length;$('#sample').disabled=tasks.length>0||blocked;$('#new').disabled=blocked;
  for(const stage of stages){
    const column=node('section',undefined,'column');column.dataset.stage=stage;column.setAttribute('aria-label',labels[stage]);
    const rows=tasks.filter(t=>t.stage===stage),heading=node('h2',labels[stage]);heading.append(node('span',String(rows.length),'count'));column.append(heading);
    if(!rows.length)column.append(node('p','Nenhuma tarefa nesta etapa.','empty'));
    for(const task of rows){
      const card=node('article',undefined,'task');card.draggable=true;card.dataset.id=task.id;
      card.append(node('h3',task.title));if(task.description)card.append(node('p',task.description));
      const label=node('label','Mover para'),select=node('select');select.setAttribute('aria-label',`Mover ${task.title} para`);
      for(const option of stages){const el=node('option',labels[option]);el.value=option;select.append(el);}select.value=stage;
      select.onchange=()=>{safely(()=>{apply({type:'move',id:task.id,stage:select.value});announce(`Tarefa movida para ${labels[select.value]}.`);$('#board').querySelector(`[data-id="${task.id}"] select`)?.focus();});};label.append(select);card.append(label);
      const actions=node('div',undefined,'task-actions'),edit=node('button','Editar','secondary'),remove=node('button','Excluir','secondary');
      edit.setAttribute('aria-label',`Editar ${task.title}`);remove.setAttribute('aria-label',`Excluir ${task.title}`);edit.onclick=()=>openEditor(task);
      remove.onclick=()=>{if(confirm(`Excluir a tarefa “${task.title}”?`))safely(()=>{apply({type:'remove',id:task.id});announce('Tarefa excluída.');$('#new').focus();});};actions.append(edit,remove);card.append(actions);
      card.addEventListener('dragstart',event=>{event.dataTransfer.setData('text/plain',task.id);event.dataTransfer.effectAllowed='move';});column.append(card);
    }
    column.ondragover=event=>{event.preventDefault();event.dataTransfer.dropEffect='move';column.classList.add('over');};
    column.ondragleave=()=>column.classList.remove('over');
    column.ondrop=event=>{event.preventDefault();column.classList.remove('over');const id=event.dataTransfer.getData('text/plain');safely(()=>{apply({type:'move',id,stage});announce(`Tarefa movida para ${labels[stage]}.`);});};$('#board').append(column);
  }
}
$('#new').onclick=()=>openEditor();$('#close').onclick=()=>$('#editor').close();
$('#form').onsubmit=event=>{event.preventDefault();const form=event.currentTarget,data=Object.fromEntries(new FormData(form));try{apply(editing?{type:'edit',id:editing,...data}:{type:'add',task:{...data,id:crypto.randomUUID(),stage:'todo'}});$('#editor').close();announce('Tarefa salva neste navegador.');$('#new').focus();}catch(error){$('#form-error').textContent=error.message;}};
$('#sample').onclick=async()=>{try{const response=await fetch('/sample.json');if(!response.ok)throw Error('Falha ao carregar exemplo.');const sample=decode(await response.text());if(tasks.length)throw Error('O exemplo só pode ser carregado em quadro vazio.');persist(localStorage,sample);tasks=sample;render();announce('Exemplo fictício carregado.');}catch(error){announce(error.message,true);}};
$('#export').onclick=()=>{const blob=new Blob([JSON.stringify({version:1,tasks},null,2)],{type:'application/json'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='meu-quadro.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);};
window.addEventListener('storage',event=>{if(event.key===KEY){try{tasks=decode(event.newValue);render();announce('Quadro atualizado por outra aba. Revise antes de editar.');}catch(error){blocked=true;render();announce(error.message,true);}}});
try{tasks=decode(localStorage.getItem(KEY));}catch(error){blocked=true;announce('Não foi possível ler o quadro: '+error.message,true);}render();

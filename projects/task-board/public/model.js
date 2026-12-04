export const stages=['todo','doing','done'];
export const labels={todo:'A fazer',doing:'Em andamento',done:'Concluído'};
export const KEY='wilian-task-board-v1';
function validate(task){
  if(!task||typeof task.id!=='string'||!/^[a-zA-Z0-9-]{1,80}$/.test(task.id))throw Error('Identificador inválido.');
  if(typeof task.title!=='string'||!task.title.trim()||task.title.trim().length>140)throw Error('Título deve ter de 1 a 140 caracteres.');
  if(typeof task.description!=='string'||task.description.length>1000)throw Error('Descrição aceita até 1.000 caracteres.');
  if(!stages.includes(task.stage))throw Error('Coluna inválida.');
  return {...task,title:task.title.trim()};
}
export function decode(raw){
  if(raw===null)return [];
  const data=JSON.parse(raw);
  if(data.version!==1||!Array.isArray(data.tasks)||data.tasks.length>500)throw Error('Formato salvo inválido. O original foi preservado.');
  const tasks=data.tasks.map(validate);
  if(new Set(tasks.map(t=>t.id)).size!==tasks.length)throw Error('Identificadores repetidos no arquivo salvo.');
  return tasks;
}
export function transition(tasks,action){
  let result;
  if(action.type==='add'){
    if(tasks.length>=500)throw Error('Limite demonstrativo: 500 tarefas.');
    if(tasks.some(t=>t.id===action.task.id))throw Error('Identificador já existe.');
    result=[...tasks,validate(action.task)];
  }else{
    if(!tasks.some(t=>t.id===action.id))throw Error('Tarefa não encontrada. Atualize a página.');
    if(action.type==='remove')result=tasks.filter(t=>t.id!==action.id);
    else if(action.type==='edit')result=tasks.map(t=>t.id===action.id?validate({...t,title:action.title,description:action.description}):t);
    else if(action.type==='move')result=tasks.map(t=>t.id===action.id?validate({...t,stage:action.stage}):t);
    else throw Error('Operação inválida.');
  }
  return result;
}
export function persist(storage,tasks){
  const encoded=JSON.stringify({version:1,tasks});
  decode(encoded);storage.setItem(KEY,encoded); // Caller changes rendered state only after success.
}

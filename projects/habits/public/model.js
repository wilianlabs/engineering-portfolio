export const uuid=value=>typeof value==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value);
export function validate(op){
 if(!op||!uuid(op.opId)||!uuid(op.habitId)||!['create','rename','mark','delete'].includes(op.type))throw Error('Operação inválida.');
 const result={opId:op.opId,habitId:op.habitId,type:op.type};
 if(['create','rename'].includes(op.type)){if(typeof op.value!=='string'||!op.value.trim()||op.value.trim().length>80)throw Error('Nome deve ter 1 a 80 caracteres.');result.value=op.value.trim();}
 if(op.type==='mark'){if(typeof op.value!=='boolean'||!/^\d{4}-\d{2}-\d{2}$/.test(op.date)||!Number.isFinite(Date.parse(op.date+'T12:00:00Z'))||new Date(op.date+'T12:00:00Z').toISOString().slice(0,10)!==op.date)throw Error('Data ou registro inválido.');result.date=op.date;result.value=op.value;}
 return result;
}
export function apply(habits,raw){const op=validate(raw),next=structuredClone(habits),index=next.findIndex(h=>h.id===op.habitId),existing=next[index];if(op.type==='create'){if(!existing)next.push({id:op.habitId,name:op.value,days:{},deleted:false});return next;}if(!existing||existing.deleted)return next;if(op.type==='rename')existing.name=op.value;if(op.type==='delete')existing.deleted=true;if(op.type==='mark'){if(op.value)existing.days[op.date]=true;else delete existing.days[op.date];}return next;}
export function enqueue(state,op){if(state.queue.length>=200)throw Error('Limite de 200 operações pendentes. Sincronize antes de continuar.');const clean=validate(op);return{...state,habits:apply(state.habits,clean),queue:[...state.queue,clean]};}
export function reconcile(state,snapshot,ack){const queue=state.queue.filter(op=>!ack.includes(op.opId));return{habits:queue.reduce(apply,snapshot),queue};}
export function load(raw){if(!raw)return{habits:[],queue:[]};const state=JSON.parse(raw);if(!Array.isArray(state.habits)||!Array.isArray(state.queue)||state.queue.length>200||state.habits.some(h=>!uuid(h.id)||typeof h.name!=='string'||!h.days||typeof h.days!=='object'||Array.isArray(h.days)))throw Error('Dados locais inválidos; preserve o conteúdo antes de investigar.');state.queue.forEach(validate);return state;}

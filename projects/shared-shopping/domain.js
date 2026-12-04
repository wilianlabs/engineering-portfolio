import {DatabaseSync} from 'node:sqlite';
import {createHash} from 'node:crypto';
const uuid=v=>typeof v==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
export class Problem extends Error{constructor(status,message){super(message);this.status=status;}}
function text(value,max,label){if(typeof value!=='string'||!value.trim()||value.trim().length>max)throw new Problem(400,`${label} inválido.`);return value.trim();}
export function database(path=':memory:'){const db=new DatabaseSync(path);db.exec(`PRAGMA busy_timeout=5000;
CREATE TABLE IF NOT EXISTS lists(id TEXT PRIMARY KEY,title TEXT NOT NULL,revision INTEGER NOT NULL,last_actor TEXT NOT NULL,last_alias TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS items(list_id TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(list_id,id));
CREATE TABLE IF NOT EXISTS operations(list_id TEXT,id TEXT,payload TEXT NOT NULL,PRIMARY KEY(list_id,id));`);return db;}
function key(token){if(!/^[a-f0-9]{64}$/.test(token||''))throw new Problem(401,'Código da lista inválido.');return createHash('sha256').update(token).digest('hex');}
function snapshot(db,id){const list=db.prepare('SELECT title,revision,last_actor AS lastActor,last_alias AS lastAlias FROM lists WHERE id=?').get(id);if(!list)throw new Problem(404,'Lista não encontrada neste servidor.');return{...list,items:db.prepare('SELECT body FROM items WHERE list_id=? ORDER BY id').all(id).map(x=>JSON.parse(x.body))};}
export function execute(db,token,raw){const id=key(token);if(!raw||typeof raw!=='object')throw new Problem(400,'Requisição inválida.');if(raw.action==='get')return snapshot(db,id);
 if(!uuid(raw.opId)||!uuid(raw.actor))throw new Problem(400,'Identificador inválido.');const op={action:raw.action,opId:raw.opId,actor:raw.actor,alias:text(raw.alias,40,'Participante')};
 if(raw.action==='create')op.title=text(raw.title,80,'Título');
 else if(['add','update'].includes(raw.action)){if(!uuid(raw.itemId))throw new Problem(400,'Item inválido.');Object.assign(op,{itemId:raw.itemId,name:text(raw.name,100,'Nome'),quantity:text(raw.quantity,40,'Quantidade')});if(raw.action==='update'){if(!Number.isInteger(raw.version)||raw.version<1||typeof raw.checked!=='boolean')throw new Problem(400,'Versão ou marcação inválida.');Object.assign(op,{version:raw.version,checked:raw.checked});}}
 else throw new Problem(400,'Ação inválida.');
 db.exec('BEGIN IMMEDIATE');try{const payload=JSON.stringify(op),previous=db.prepare('SELECT payload FROM operations WHERE list_id=? AND id=?').get(id,op.opId);if(previous){if(previous.payload!==payload)throw new Problem(409,'Operação reutilizada com conteúdo diferente.');const result=snapshot(db,id);db.exec('COMMIT');return result;}
 if(op.action==='create'){if(db.prepare('SELECT 1 FROM lists WHERE id=?').get(id))throw new Problem(409,'Este código já pertence a uma lista.');db.prepare('INSERT INTO lists VALUES(?,?,1,?,?)').run(id,op.title,op.actor,op.alias);}
 else{snapshot(db,id);const row=db.prepare('SELECT body FROM items WHERE list_id=? AND id=?').get(id,op.itemId);let item;
 if(op.action==='add'){if(row)throw new Problem(409,'Item já existente.');item={id:op.itemId,name:op.name,quantity:op.quantity,checked:false,version:1};}
 else{if(!row)throw new Problem(404,'Item não encontrado.');const old=JSON.parse(row.body);if(old.version!==op.version)throw new Problem(409,`Outra pessoa alterou este item (versão atual ${old.version}). Carregue a versão atual e revise sua alteração.`);item={...old,name:op.name,quantity:op.quantity,checked:op.checked,version:old.version+1};}
 db.prepare('INSERT INTO items VALUES(?,?,?) ON CONFLICT(list_id,id) DO UPDATE SET body=excluded.body').run(id,op.itemId,JSON.stringify(item));db.prepare('UPDATE lists SET revision=revision+1,last_actor=?,last_alias=? WHERE id=?').run(op.actor,op.alias,id);}
 db.prepare('INSERT INTO operations VALUES(?,?,?)').run(id,op.opId,payload);const result=snapshot(db,id);db.exec('COMMIT');return result;
 }catch(error){db.exec('ROLLBACK');throw error;}}

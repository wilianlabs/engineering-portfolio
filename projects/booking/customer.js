import { randomBytes, scrypt, createHash, timingSafeEqual } from 'node:crypto';
import { promisify } from 'node:util';
import { fail } from './domain.js';
import { installQueue, enqueue } from './jobs.js';

const derive = promisify(scrypt);
const digest = value => createHash('sha256').update(value).digest('hex');
const id = () => randomBytes(24).toString('hex');
const validText = (value,min,max,label) => {
  if(typeof value!=='string' || value.trim().length<min || value.trim().length>max) fail(`Confira ${label}.`);
  return value.trim();
};
function credentials(b) {
  const email=validText(b.email,5,120,'o e-mail').toLowerCase();
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) fail('E-mail inválido.');
  if(typeof b.password!=='string' || b.password.length<12 || b.password.length>128) fail('Use senha de 12 a 128 caracteres.');
  return {email,password:b.password};
}
export function visitPeriod(start,end,now=Date.now()) {
  const parse = value => {
    if(typeof value!=='string' || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00(?:\.000)?Z$/.test(value)) fail('Use horário ISO UTC com precisão de minutos.');
    const time=Date.parse(value);
    if(!Number.isFinite(time) || new Date(time).toISOString()!==value.replace(/:00Z$/,':00.000Z')) fail('Data ou horário inválido.');
    return time;
  };
  const a=parse(start), b=parse(end);
  if(a<now || b<=a || b-a>3*3600000) fail('Visitas devem ser futuras e durar até 3 horas.');
  return [a,b];
}

export function installCustomers(store) {
  const {db}=store;
  installQueue(db);
  db.exec(`CREATE TABLE IF NOT EXISTS customers (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      salt TEXT NOT NULL, password_hash TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS customer_sessions (
      token_hash TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), expires INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS appointments (
      id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
      starts_at INTEGER NOT NULL, ends_at INTEGER NOT NULL CHECK(ends_at>starts_at),
      status TEXT NOT NULL DEFAULT 'scheduled' CHECK(status IN ('scheduled','cancelled')),
      version INTEGER NOT NULL DEFAULT 1);
    CREATE INDEX IF NOT EXISTS appointment_period ON appointments(starts_at,ends_at);
    CREATE INDEX IF NOT EXISTS appointment_owner ON appointments(customer_id);`);
}

export function customerRoutes(store,{secure,rate,body}) {
  const {db,transaction}=store;
  installCustomers(store);
  const dummySalt=randomBytes(16).toString('hex');
  const conflict=(start,end,except='')=>db.prepare("SELECT id FROM appointments WHERE status='scheduled' AND starts_at<? AND ends_at>? AND id<>? LIMIT 1").get(end,start,except);
  const view = row => ({id:row.id,starts_at:new Date(row.starts_at).toISOString(),ends_at:new Date(row.ends_at).toISOString(),status:row.status,version:row.version});
  function session(req) {
    const sid=/(?:^|;\s*)customer=([a-f0-9]{48})(?:;|$)/.exec(req.headers.cookie||'')?.[1];
    return sid ? db.prepare(`SELECT customers.id,customers.name,customers.email FROM customer_sessions
      JOIN customers ON customers.id=customer_sessions.customer_id WHERE token_hash=? AND expires>?`).get(digest(sid),Date.now()) : null;
  }
  function issue(req,res,customerId) {
    const old=/(?:^|;\s*)customer=([a-f0-9]{48})(?:;|$)/.exec(req.headers.cookie||'')?.[1];
    if(old) db.prepare('DELETE FROM customer_sessions WHERE token_hash=?').run(digest(old));
    db.prepare('DELETE FROM customer_sessions WHERE expires<=?').run(Date.now());
    const sid=id();
    db.prepare('INSERT INTO customer_sessions VALUES(?,?,?)').run(digest(sid),customerId,Date.now()+4*3600000);
    res.setHeader('Set-Cookie',`customer=${sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=14400${secure?'; Secure':''}`);
  }
  return async function handle(req,res,path,send) {
    if(!path.startsWith('/api/account/') && !path.startsWith('/api/appointments')) return false;
    if(path==='/api/account/register' && req.method==='POST') {
      rate(`register:${req.socket.remoteAddress}`,8);
      const b=await body(req), {email,password}=credentials(b), name=validText(b.name,2,80,'o nome');
      const salt=randomBytes(16).toString('hex'), hash=(await derive(password,salt,64)).toString('hex');
      const customerId=id();
      transaction(()=>{
        if(db.prepare('SELECT id FROM customers WHERE email=?').get(email)) fail('Cadastro indisponível para este e-mail.',409);
        db.prepare('INSERT INTO customers VALUES(?,?,?,?,?)').run(customerId,name,email,salt,hash);
        enqueue(db,`welcome:${customerId}`,email,'Bem-vindo ao Entre Folhas','Cadastro demonstrativo recebido. Nenhuma cobrança ou hospedagem real.');
      });
      issue(req,res,customerId); send(201,{id:customerId,name,email}); return true;
    }
    if(path==='/api/account/login' && req.method==='POST') {
      rate(`customer-login:${req.socket.remoteAddress}`,8);
      const {email,password}=credentials(await body(req));
      const user=db.prepare('SELECT * FROM customers WHERE email=?').get(email);
      const hash=await derive(password,user?.salt || dummySalt,64);
      if(!user || !timingSafeEqual(hash,Buffer.from(user.password_hash,'hex'))) fail('E-mail ou senha incorretos.',401);
      issue(req,res,user.id); send(200,{id:user.id,name:user.name,email:user.email}); return true;
    }
    const user=session(req);
    if(!user) fail('Entre na sua conta para continuar.',401);
    if(path==='/api/account/me' && req.method==='GET') {send(200,user);return true;}
    if(path==='/api/account/logout' && req.method==='POST') {
      const sid=/(?:^|;\s*)customer=([a-f0-9]{48})(?:;|$)/.exec(req.headers.cookie||'')?.[1];
      db.prepare('DELETE FROM customer_sessions WHERE token_hash=?').run(digest(sid));
      res.setHeader('Set-Cookie',`customer=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0${secure?'; Secure':''}`);
      send(200,{ok:true});return true;
    }
    if(path==='/api/appointments' && req.method==='GET') {
      send(200,{appointments:db.prepare('SELECT * FROM appointments WHERE customer_id=? ORDER BY starts_at').all(user.id).map(view)});return true;
    }
    if(path==='/api/appointments' && req.method==='POST') {
      const b=await body(req), [start,end]=visitPeriod(b.starts_at,b.ends_at), appointmentId=id();
      transaction(()=>{
        if(conflict(start,end)) fail('Horário indisponível. Escolha outro intervalo.',409);
        db.prepare('INSERT INTO appointments(id,customer_id,starts_at,ends_at) VALUES(?,?,?,?)').run(appointmentId,user.id,start,end);
        enqueue(db,`visit:${appointmentId}:1`,user.email,'Visita agendada',`Visita demonstrativa: ${new Date(start).toISOString()}.`);
      });
      send(201,view(db.prepare('SELECT * FROM appointments WHERE id=?').get(appointmentId)));return true;
    }
    const match=/^\/api\/appointments\/([a-f0-9]{48})$/.exec(path);
    if(match && ['GET','PATCH','DELETE'].includes(req.method)) {
      const b=req.method==='GET' ? null : await body(req);
      const row=transaction(()=>{
        const row=db.prepare('SELECT * FROM appointments WHERE id=? AND customer_id=?').get(match[1],user.id);
        if(!row) fail('Agendamento não encontrado.',404);
        if(req.method==='GET') return row;
        if(!Number.isInteger(b.version) || b.version!==row.version) fail('Agendamento alterado. Atualize a lista antes de tentar novamente.',409);
        if(row.status==='cancelled') fail('Agendamento cancelado não pode ser alterado.',409);
        if(req.method==='DELETE') db.prepare("UPDATE appointments SET status='cancelled',version=version+1 WHERE id=?").run(row.id);
        else {
          const [start,end]=visitPeriod(b.starts_at,b.ends_at);
          if(conflict(start,end,row.id)) fail('Horário indisponível. Escolha outro intervalo.',409);
          db.prepare('UPDATE appointments SET starts_at=?,ends_at=?,version=version+1 WHERE id=?').run(start,end,row.id);
        }
        enqueue(db,`visit:${row.id}:${row.version+1}`,user.email,req.method==='DELETE'?'Visita cancelada':'Visita alterada','Confira a agenda demonstrativa na sua conta.');
        return db.prepare('SELECT * FROM appointments WHERE id=?').get(row.id);
      });
      send(200,view(row));return true;
    }
    fail('Rota não encontrada.',404);
  };
}

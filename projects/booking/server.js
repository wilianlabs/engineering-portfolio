import http from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { dirname, resolve, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { randomBytes, scryptSync, timingSafeEqual } from 'node:crypto';
import { openStore, rooms, dates, today, fail } from './store.js';
import { customerRoutes } from './customer.js';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const token = () => randomBytes(24).toString('hex');
const text = (v, min, max, field) => {
  if (typeof v !== 'string' || v.trim().length < min || v.trim().length > max) fail(`Confira o campo ${field}.`);
  return v.trim();
};
export async function createApp({dbPath = process.env.DB_PATH || resolve(here,'data/reservas.sqlite'), password = process.env.ADMIN_PASSWORD || token(), secure = process.env.COOKIE_SECURE === '1'} = {}) {
  if (password.length < 12 || password.length > 256) throw new Error('ADMIN_PASSWORD deve ter entre 12 e 256 caracteres.');
  if (dbPath !== ':memory:') await mkdir(dirname(dbPath), {recursive:true});
  const {db, conflict, transaction} = openStore(dbPath);
  const salt = randomBytes(16), passwordHash = scryptSync(password,salt,64);
  const sessions = new Map(), attempts = new Map();
  const cleanup = setInterval(() => {
    for (const [key,v] of sessions) if (v.expires < Date.now()) sessions.delete(key);
    for (const [key,v] of attempts) if (v.until < Date.now()) attempts.delete(key);
  }, 60000).unref();
  function rate(key, max) {
    let v = attempts.get(key);
    if (!v || v.until < Date.now()) { v={count:0,until:Date.now()+600000}; attempts.set(key,v); }
    if (++v.count > max) fail('Muitas tentativas. Aguarde 10 minutos.',429);
  }
  async function body(req) {
    if (!req.headers['content-type']?.startsWith('application/json')) fail('Envie JSON.',415);
    let raw = '';
    for await (const chunk of req) { raw += chunk; if (Buffer.byteLength(raw)>8192) fail('Solicitação muito grande.',413); }
    try { const value=JSON.parse(raw); if (!value || Array.isArray(value) || typeof value !== 'object') throw Error(); return value; }
    catch { fail('Dados inválidos.'); }
  }
  const customers=customerRoutes({db,transaction},{secure,rate,body});
  const server = http.createServer(async (req,res) => {
    res.setHeader('X-Content-Type-Options','nosniff');
    res.setHeader('Referrer-Policy','same-origin');
    res.setHeader('Content-Security-Policy',"default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'");
    res.setHeader('Cache-Control','no-store');
    const send = (status, value) => { res.writeHead(status,{'Content-Type':'application/json; charset=utf-8'}); res.end(JSON.stringify(value)); };
    try {
      const url = new URL(req.url,'http://localhost');
      const path = url.pathname;
      const host = req.headers.host;
      const allowedOrigin = process.env.APP_ORIGIN;
      if (allowedOrigin ? host !== new URL(allowedOrigin).host : !/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host || '')) fail('Host não autorizado.',403);
      if (!['GET','HEAD'].includes(req.method)) {
        // A custom JSON request header plus same-origin validation prevents cross-site form submissions.
        if (req.headers['x-requested-with'] !== 'pousada') fail('Origem não autorizada.',403);
        const origin = req.headers.origin;
        if (origin && origin !== (allowedOrigin || `http://${host}`)) fail('Origem não autorizada.',403);
      }
      if (path.startsWith('/api/')) {
        if(await customers(req,res,path,send)) return;
        const sid = /(?:^|;\s*)session=([a-f0-9]+)/.exec(req.headers.cookie || '')?.[1];
        const session = sessions.get(sid);
        const authenticated = session && session.expires > Date.now();
        if (path.startsWith('/api/admin/') && !authenticated) fail('Entre na administração para continuar.',401);
        if (path === '/api/rooms' && req.method === 'GET') {
          const start=url.searchParams.get('check_in'), end=url.searchParams.get('check_out'), guests=Number(url.searchParams.get('guests') || 1);
          if (!Number.isInteger(guests) || guests < 1 || guests > 4) fail('Escolha de 1 a 4 hóspedes.');
          const nights = start || end ? dates(start,end) : null;
          return send(200,{today:today(),rooms:rooms.map(r=>({...r,available:guests<=r.capacity && (!nights || !conflict(r.id,start,end)),total:nights ? nights*r.price : null})),nights});
        }
        if (path === '/api/reservations' && req.method === 'POST') {
          rate(`booking:${req.socket.remoteAddress}`,30);
          const b=await body(req), nights=dates(b.check_in,b.check_out);
          const room=rooms.find(r=>r.id===b.room_id);
          if (!room || !Number.isInteger(b.guests) || b.guests<1 || b.guests>room.capacity) fail('A quantidade de hóspedes excede a capacidade ou o quarto é inválido.');
          const name=text(b.name,2,80,'nome'), email=text(b.email,5,120,'e-mail'), phone=text(b.phone,8,24,'telefone');
          if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) fail('Informe um e-mail válido.');
          if (!/^[+\d()\s-]+$/.test(phone) || phone.replace(/\D/g,'').length<8) fail('Informe um telefone válido.');
          const id=token().slice(0,12).toUpperCase(), total=nights*room.price;
          transaction(()=>{
            if (conflict(room.id,b.check_in,b.check_out)) fail('Este quarto ficou indisponível no período. Faça uma nova busca.',409);
            db.prepare("INSERT INTO reservations(id,room_id,check_in,check_out,guests,name,email,phone,total,status) VALUES(?,?,?,?,?,?,?,?,?,'pendente')").run(id,room.id,b.check_in,b.check_out,b.guests,name,email,phone,total);
          });
          return send(201,{id,status:'pendente',total});
        }
        if (path === '/api/login' && req.method === 'POST') {
          rate(`login:${req.socket.remoteAddress}`,8);
          const b=await body(req);
          const input=typeof b.password==='string' && b.password.length<=256 ? b.password : '';
          if (!timingSafeEqual(scryptSync(input,salt,64),passwordHash)) fail('Senha incorreta.',401);
          if (sid) sessions.delete(sid);
          const id=token(); sessions.set(id,{expires:Date.now()+4*3600000});
          res.setHeader('Set-Cookie',`session=${id}; HttpOnly; SameSite=Strict; Path=/; Max-Age=14400${secure ? '; Secure' : ''}`);
          return send(200,{ok:true});
        }
        if (path === '/api/admin/logout' && req.method === 'POST') {
          sessions.delete(sid); res.setHeader('Set-Cookie',`session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0${secure ? '; Secure' : ''}`); return send(200,{ok:true});
        }
        if (path === '/api/admin/state' && req.method === 'GET') return send(200,{rooms,reservations:db.prepare('SELECT * FROM reservations ORDER BY created_at DESC,rowid DESC').all(),blocks:db.prepare('SELECT * FROM blocks ORDER BY check_in').all()});
        if (path === '/api/admin/mail' && req.method === 'GET') return send(200,{
          jobs:db.prepare('SELECT id,event_key,recipient,subject,state,attempts,last_error FROM mail_jobs ORDER BY id DESC LIMIT 100').all(),
          mailbox:db.prepare('SELECT * FROM demo_mailbox ORDER BY job_id DESC LIMIT 100').all()
        });
        const statusMatch=path.match(/^\/api\/admin\/reservations\/([A-F0-9]+)$/);
        if (statusMatch && req.method === 'PATCH') {
          const b=await body(req);
          if (!['pendente','confirmada','cancelada'].includes(b.status)) fail('Status inválido.');
          transaction(()=>{
            const r=db.prepare('SELECT * FROM reservations WHERE id=?').get(statusMatch[1]);
            if (!r) fail('Solicitação não encontrada.',404);
            if (b.status!=='cancelada' && conflict(r.room_id,r.check_in,r.check_out,r.id)) fail('Existe conflito de datas. Cancele o bloqueio ou a outra reserva antes.',409);
            db.prepare('UPDATE reservations SET status=? WHERE id=?').run(b.status,r.id);
          }); return send(200,{ok:true});
        }
        if (path === '/api/admin/blocks' && req.method === 'POST') {
          const b=await body(req); dates(b.check_in,b.check_out);
          if (!rooms.some(r=>r.id===b.room_id)) fail('Quarto inválido.');
          const reason=text(b.reason,3,100,'motivo');
          transaction(()=>{
            if(conflict(b.room_id,b.check_in,b.check_out)) fail('Já existe reserva ou bloqueio nesse período.',409);
            db.prepare('INSERT INTO blocks(room_id,check_in,check_out,reason) VALUES(?,?,?,?)').run(b.room_id,b.check_in,b.check_out,reason);
          }); return send(201,{ok:true});
        }
        const blockMatch=path.match(/^\/api\/admin\/blocks\/(\d+)$/);
        if (blockMatch && req.method === 'DELETE') {
          const result=db.prepare('DELETE FROM blocks WHERE id=?').run(Number(blockMatch[1]));
          if (!result.changes) fail('Bloqueio não encontrado.',404);
          return send(200,{ok:true});
        }
        fail('Rota não encontrada.',404);
      }
      if (!['GET','HEAD'].includes(req.method)) fail('Método não permitido.',405);
      let file;
      if (path === '/' || path === '/portfolio/' || path === '/portfolio/index.html') file=resolve(root,'portfolio/index.html');
      else if (path === '/portfolio/caso-pousada.html') file=resolve(root,'portfolio/caso-pousada.html');
      else if (path === '/pousada/' || path === '/pousada/index.html') file=resolve(here,'public/index.html');
      else if (path === '/pousada/react') file=resolve(here,'public/react.html');
      else if (path === '/pousada/agenda') file=resolve(here,'public/agenda.html');
      else if (path === '/pousada/mensagens') file=resolve(here,'public/mail.html');
      else if (path === '/pousada/admin' || path === '/pousada/admin.html') file=resolve(here,'public/admin.html');
      else if (/^\/assets\/[a-z0-9-]+\.(css|js|svg)$/.test(path)) file=resolve(here,'public',path.slice(1));
      else if (/^\/capturas\/[a-z0-9-]+\.jpg$/.test(path)) file=resolve(root,'materiais/capturas',path.split('/').pop());
      else if (/^\/docs\/images\/[a-z0-9-]+\.jpg$/.test(path)) file=resolve(root,'docs/images',path.split('/').pop());
      else if (['/videos/entre-folhas-english.mp4','/videos/entre-folhas-ponteiro-windows.mp4'].includes(path)) file=resolve(root,'materiais',path.slice(1));
      else fail('Página não encontrada.',404);
      const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.jpg':'image/jpeg','.mp4':'video/mp4'};
      const content=await readFile(file);
      res.writeHead(200,{'Content-Type':types[extname(file)]}); res.end(req.method==='HEAD' ? undefined : content);
    } catch(error) {
      const status=error.status || (error.code==='ENOENT' ? 404 : 500);
      if (status===500) console.error('Erro interno:',error.message);
      if (!res.headersSent) send(status,{error:status===500 ? 'Não foi possível concluir. Tente novamente.' : status===404 ? 'Página ou registro não encontrado.' : error.message});
      else res.end();
    }
  });
  server.requestTimeout=15000; server.headersTimeout=10000;
  server.on('close',()=>{clearInterval(cleanup);db.close();});
  return {server,password};
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const {server,password}=await createApp();
  const port=Number(process.env.PORT || 3000);
  server.listen(port,'127.0.0.1',()=>{
    console.log(`Portfólio: http://localhost:${port}\nPousada: http://localhost:${port}/pousada/\nAdministração: http://localhost:${port}/pousada/admin`);
    if (!process.env.ADMIN_PASSWORD) console.log(`Senha temporária de desenvolvimento (muda ao reiniciar): ${password}`);
  });
  for (const signal of ['SIGINT','SIGTERM']) process.on(signal,()=>server.close(()=>process.exit(0)));
}

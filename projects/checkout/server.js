import http from 'node:http';
import {readFile,mkdir} from 'node:fs/promises';
import {resolve,dirname} from 'node:path';
import {randomBytes,createHash} from 'node:crypto';
import Stripe from 'stripe';
import {validateKey,database,catalog,checkout,applyEvent,getOrder,Problem} from './core.js';
const key=process.env.STRIPE_SECRET_KEY||'',secret=process.env.STRIPE_WEBHOOK_SECRET||'';validateKey(key);
const port=Number(process.env.PORT||3003),baseUrl=process.env.BASE_URL||`http://localhost:${port}`;
if(baseUrl!==`http://localhost:${port}`)throw Error('BASE_URL deve ser a origem localhost desta porta.');
const stripe=key?new Stripe(key,{maxNetworkRetries:2,timeout:15000}):null;
const path=resolve(process.env.DB_PATH||'data/orders.sqlite');await mkdir(dirname(path),{recursive:true});const db=database(path);
const files={'/':['index.html','text/html'],'/app.js':['app.js','text/javascript'],'/style.css':['style.css','text/css']};
const send=(res,status,body)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(body));};
async function body(req){const chunks=[];let size=0;for await(const chunk of req){size+=chunk.length;if(size>256000)throw new Problem(413,'Corpo excede limite.');chunks.push(chunk);}return Buffer.concat(chunks);}
const server=http.createServer(async(req,res)=>{
  res.setHeader('Cache-Control','no-store');res.setHeader('Referrer-Policy','no-referrer');res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");
  try{
    if(req.headers.host!==`localhost:${port}`&&req.headers.host!==`127.0.0.1:${port}`)throw new Problem(403,'Host inválido.');
    const url=new URL(req.url,baseUrl);
    if(req.method==='POST'&&url.pathname==='/webhook'){
      if(!stripe||!secret)throw new Problem(503,'Webhook de teste ainda não configurado.');
      const raw=await body(req);let event;
      try{event=stripe.webhooks.constructEvent(raw,req.headers['stripe-signature'],secret);}catch{throw new Problem(400,'Assinatura de webhook inválida.');}
      return send(res,200,applyEvent(db,event));
    }
    let token=(req.headers.cookie||'').split(';').map(x=>x.trim()).find(x=>x.startsWith('demo_owner='))?.slice(11);
    if(!/^[a-f0-9]{64}$/.test(token||'')){token=randomBytes(32).toString('hex');res.setHeader('Set-Cookie',`demo_owner=${token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=604800`);}
    const owner=createHash('sha256').update(token).digest('hex');
    if(req.method==='GET'&&url.pathname==='/api/catalog')return send(res,200,{catalog,configured:!!stripe&&!!secret});
    if(req.method==='GET'&&url.pathname.startsWith('/api/orders/'))return send(res,200,getOrder(db,url.pathname.split('/').at(-1),owner));
    if(req.method==='POST'&&url.pathname==='/api/checkout'){
      if(req.headers.origin!==baseUrl||req.headers['x-demo-request']!=='1')throw new Problem(403,'Origem inválida.');
      if(!secret)throw new Problem(503,'Configure também o segredo do webhook de teste.');
      let input;try{input=JSON.parse((await body(req)).toString());}catch(error){if(error.status)throw error;throw new Problem(400,'JSON inválido.');}
      return send(res,200,await checkout(db,stripe,{owner,request:input.request,product:input.product,baseUrl}));
    }
    if(req.method==='GET'&&files[url.pathname]){const [name,type]=files[url.pathname];const content=await readFile(resolve(import.meta.dirname,'public',name));res.writeHead(200,{'Content-Type':type+'; charset=utf-8'});return res.end(content);}
    throw new Problem(404,'Não encontrado.');
  }catch(error){const status=error.status||502;send(res,status,{error:error.status?error.message:'Falha de integração. Confira o ambiente de teste e tente novamente com a mesma tentativa.'});}
});
server.listen(port,'127.0.0.1',()=>console.log(`Checkout de teste: ${baseUrl} · integração ${stripe&&secret?'configurada, ainda requer validação remota':'pendente de credenciais'}`));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>{db.close();process.exit();}));

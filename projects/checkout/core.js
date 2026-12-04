import {DatabaseSync} from 'node:sqlite';
import {randomUUID} from 'node:crypto';
export const catalog=[{id:'oficina-demo',name:'Oficina de automação — demonstração',amount:4900,currency:'brl'}];
export class Problem extends Error{constructor(status,message){super(message);this.status=status;}}
export function validateKey(key){if(key&&!/^sk_test_[A-Za-z0-9_]+$/.test(key))throw new Error('Somente STRIPE_SECRET_KEY de teste (sk_test_) é permitida.');}
export function database(path=':memory:'){
  const db=new DatabaseSync(path);db.exec(`PRAGMA busy_timeout=5000;
    CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,owner TEXT NOT NULL,request TEXT NOT NULL,product TEXT NOT NULL,amount INTEGER NOT NULL,currency TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',session TEXT UNIQUE,url TEXT,created INTEGER NOT NULL,UNIQUE(owner,request));
    CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,type TEXT NOT NULL,order_id TEXT,created INTEGER NOT NULL);
  `);return db;
}
export function getOrder(db,id,owner){const order=db.prepare('SELECT * FROM orders WHERE id=? AND owner=?').get(id,owner);if(!order)throw new Problem(404,'Pedido não encontrado.');return{id:order.id,product:order.product,amount:order.amount,currency:order.currency,status:order.status,created:order.created};}
export async function checkout(db,stripe,{owner,request,product,baseUrl}){
  if(!stripe)throw new Problem(503,'Integração pendente: configure as credenciais Stripe de teste.');
  if(!/^[a-f0-9-]{36}$/.test(request||''))throw new Problem(400,'Identificador de tentativa inválido.');
  const item=catalog.find(p=>p.id===product);if(!item)throw new Problem(400,'Produto inexistente.');
  db.prepare('INSERT OR IGNORE INTO orders(id,owner,request,product,amount,currency,created) VALUES(?,?,?,?,?,?,?)').run(randomUUID(),owner,request,item.id,item.amount,item.currency,Date.now());
  const order=db.prepare('SELECT * FROM orders WHERE owner=? AND request=?').get(owner,request);
  if(order.product!==product)throw new Problem(409,'Tentativa já vinculada a outro produto.');
  if(order.session&&order.url)return{id:order.id,url:order.url,status:order.status};
  // Limita reenvio além da janela segura da chave de idempotência do provedor.
  if(Date.now()-order.created>23*3600_000)throw new Problem(409,'Tentativa antiga: revise o pedido antes de criar outra.');
  const session=order.session?await stripe.checkout.sessions.retrieve(order.session):await stripe.checkout.sessions.create({mode:'payment',client_reference_id:order.id,
    metadata:{order_id:order.id},line_items:[{price_data:{currency:item.currency,unit_amount:item.amount,product_data:{name:item.name}},quantity:1}],
    success_url:baseUrl+'/?order='+order.id,cancel_url:baseUrl+'/?order='+order.id+'&cancelled=1'},
    {idempotencyKey:'portfolio-order-'+order.id});
  if(session.livemode!==false||!session.id?.startsWith('cs_test_')||!session.url?.startsWith('https://checkout.stripe.com/'))throw new Problem(502,'Sessão inesperada: somente Checkout de teste é aceito.');
  db.prepare('UPDATE orders SET session=?,url=? WHERE id=?').run(session.id,session.url,order.id);
  return{id:order.id,url:session.url,status:order.status};
}
export function applyEvent(db,event){
  if(event.livemode!==false)throw new Problem(400,'Evento live rejeitado.');
  if(!event.id||typeof event.type!=='string')throw new Problem(400,'Evento inválido.');
  const accepted=['checkout.session.completed','checkout.session.async_payment_succeeded','checkout.session.async_payment_failed','checkout.session.expired'];
  if(!accepted.includes(event.type))return{ignored:true};
  const s=event.data?.object;
  if(s?.livemode!==false||!s.id?.startsWith('cs_test_'))throw new Problem(400,'Sessão do evento não é de teste.');
  const id=s.metadata?.order_id;const order=db.prepare('SELECT * FROM orders WHERE id=?').get(id||'');
  if(!order)throw new Problem(400,'Pedido desconhecido no evento.');
  if(order.session&&order.session!==s.id)throw new Problem(400,'Sessão diverge do pedido.');
  if(s.amount_total!==order.amount||s.currency!==order.currency||s.client_reference_id!==order.id)throw new Problem(400,'Valor, moeda ou referência divergem do pedido.');
  let next='processing';
  if(['checkout.session.completed','checkout.session.async_payment_succeeded'].includes(event.type)&&s.payment_status==='paid')next='paid';
  else if(event.type==='checkout.session.async_payment_failed')next='failed';
  else if(event.type==='checkout.session.expired')next='expired';
  else if(event.type==='checkout.session.async_payment_succeeded')throw new Problem(400,'Sucesso sem pagamento confirmado.');
  db.exec('BEGIN IMMEDIATE');
  try{
    if(db.prepare('SELECT 1 FROM events WHERE id=?').get(event.id)){db.exec('COMMIT');return{duplicate:true};}
    // Pago é terminal. Um completed atrasado não apaga falha/expiração já observada.
    const current=db.prepare('SELECT status FROM orders WHERE id=?').get(id).status;
    if(current!=='paid'&&(next==='paid'||!['failed','expired'].includes(current)))db.prepare('UPDATE orders SET status=?,session=COALESCE(session,?) WHERE id=?').run(next,s.id,id);
    db.prepare('INSERT INTO events VALUES(?,?,?,?)').run(event.id,event.type,id,Date.now());db.exec('COMMIT');
    return{processed:true};
  }catch(error){db.exec('ROLLBACK');throw error;}
}

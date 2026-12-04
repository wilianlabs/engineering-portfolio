import { resolve, dirname } from 'node:path';
import { mkdir } from 'node:fs/promises';
import { openStore } from './store.js';
import { createWorker } from './jobs.js';

const dbPath = resolve(process.env.DB_PATH || resolve(import.meta.dirname,'data/reservas.sqlite'));
await mkdir(dirname(dbPath), {recursive:true});
const store = openStore(dbPath);
const worker = createWorker(store);
const once = process.argv.includes('--once');
function tick() {
  try {
    const result = worker.runOnce({simulateFailure:process.env.MAIL_SIMULATE_FAILURE==='1'});
    if (result) console.log(JSON.stringify(result));
  } catch(error) { console.error('Worker local:',error.message); process.exitCode=1; }
}
console.log('Transporte local: grava na demo_mailbox. Nenhuma mensagem sai deste computador.');
tick();
if (once) store.db.close();
else {
  const interval=setInterval(tick,1000);
  for(const signal of ['SIGINT','SIGTERM']) process.on(signal,()=>{clearInterval(interval);store.db.close();process.exit();});
}

import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {resolve,extname} from 'node:path';
import {pathToFileURL} from 'node:url';
const project=process.cwd(), config=await import(pathToFileURL(resolve(project,'settings.mjs')));
const files={'/':resolve(import.meta.dirname,'index.html'),'/app.js':resolve(import.meta.dirname,'app.js'),'/style.css':resolve(import.meta.dirname,'style.css'),'/chart.js':resolve(import.meta.dirname,'chart.js'),'/data.js':resolve(import.meta.dirname,'data.js'),'/config.js':resolve(project,'public/config.js'),'/sample.json':resolve(project,'public/sample.json')};
const server=http.createServer(async(req,res)=>{
  res.setHeader('Cache-Control','no-store');res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Content-Security-Policy',"default-src 'self'; connect-src 'self' https://api.open-meteo.com https://servicodados.ibge.gov.br; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");
  if(!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(req.headers.host||'')){res.writeHead(403);return res.end();}
  const file=files[new URL(req.url,'http://localhost').pathname];
  if(!file||!['GET','HEAD'].includes(req.method)){res.writeHead(404);return res.end('Não encontrado');}
  try{const body=await readFile(file);res.writeHead(200,{'Content-Type':({'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'}[extname(file)])+'; charset=utf-8'});res.end(req.method==='HEAD'?undefined:body);}catch{res.writeHead(500);res.end('Falha ao ler arquivo local.');}
});
const port=Number(process.env.PORT||config.port);server.listen(port,'127.0.0.1',()=>console.log(`Painel: http://localhost:${port}`));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>process.exit()));

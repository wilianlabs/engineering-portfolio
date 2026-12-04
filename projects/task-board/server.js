import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {resolve,extname} from 'node:path';
const files=new Set(['/index.html','/style.css','/app.js','/model.js','/sample.json']);
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8'};
const server=http.createServer(async(req,res)=>{
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");
  res.setHeader('Cache-Control','no-store');
  try {
    if(!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(req.headers.host||'')){res.writeHead(403);return res.end();}
    const path=new URL(req.url,'http://localhost').pathname, file=path==='/'?'/index.html':path;
    if(!files.has(file)||!['GET','HEAD'].includes(req.method)){res.writeHead(404);return res.end('Não encontrado');}
    const body=await readFile(resolve(import.meta.dirname,'public',file.slice(1)));res.writeHead(200,{'Content-Type':types[extname(file)]});res.end(req.method==='HEAD'?undefined:body);
  }catch{res.writeHead(500);res.end('Não foi possível carregar o arquivo.');}
});
server.listen(Number(process.env.PORT||3004),'127.0.0.1',()=>console.log('Quadro: http://localhost:'+(process.env.PORT||3004)));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>process.exit()));

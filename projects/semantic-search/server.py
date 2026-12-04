import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from search import ROOT, build, sources, search

PORT=int(os.environ.get('PORT','3015'))
STORE=ROOT/'data/store.json'
LOCK=threading.Lock()
STATE=None


def commit(imports):
    global STATE
    candidate={'imports':imports,'index':build(sources(imports))}
    STORE.parent.mkdir(parents=True,exist_ok=True)
    temporary=STORE.with_suffix('.tmp')
    temporary.write_text(json.dumps(candidate,ensure_ascii=False),encoding='utf-8')
    temporary.replace(STORE)
    STATE=candidate
    return {'documents':len(sources(imports)),'chunks':len(candidate['index']['chunks']),
            'dimensions':candidate['index']['dimensions'],'hash':candidate['index']['source_sha256']}


class Handler(BaseHTTPRequestHandler):
    def reply(self,status,payload,mime='application/json'):
        data=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status)
        for name,value in {'Content-Type':mime+'; charset=utf-8','Content-Length':str(len(data)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}.items():
            self.send_header(name,value)
        self.end_headers();self.wfile.write(data)

    def allowed(self):
        return self.headers.get('Host') in [f'localhost:{PORT}',f'127.0.0.1:{PORT}']

    def do_GET(self):
        if not self.allowed():
            return self.reply(403,{'error':'Host inválido.'})
        if self.path=='/api/index':
            with LOCK:
                index=STATE['index']
                return self.reply(200,{'documents':len(sources(STATE['imports'])),'chunks':len(index['chunks']),'dimensions':index['dimensions'],'hash':index['source_sha256']})
        files={'/':('public/index.html','text/html'),'/app.js':('public/app.js','text/javascript'),'/style.css':('public/style.css','text/css')}
        if self.path not in files:
            return self.reply(404,{'error':'Não encontrado.'})
        path,mime=files[self.path];self.reply(200,(ROOT/path).read_bytes(),mime)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=f'http://localhost:{PORT}' or self.headers.get('X-Demo-Request')!='1':
            return self.reply(403,{'error':'Origem inválida.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=150000:
                raise ValueError('Corpo excede o limite de 150 KB.')
            data=json.loads(self.rfile.read(size))
            with LOCK:
                if self.path=='/api/search':
                    query=data.get('query')
                    return self.reply(200,{mode:search(STATE['index'],query,mode) for mode in ['lexical','semantic']})
                if self.path=='/api/rebuild':
                    return self.reply(200,commit(STATE['imports']))
                if self.path=='/api/import':
                    title=data.get('title');content=data.get('text')
                    if not isinstance(title,str) or not 1<=len(title.strip())<=100:
                        raise ValueError('Título deve ter 1 a 100 caracteres.')
                    if not isinstance(content,str) or not content.strip() or len(content)>20000:
                        raise ValueError('Texto deve ter 1 a 20000 caracteres.')
                    if len(STATE['imports'])>=20:
                        raise ValueError('Limite de 20 documentos importados.')
                    imports=STATE['imports']+[{'id':str(uuid.uuid4())+'.txt','title':title.strip(),'text':content}]
                    return self.reply(200,commit(imports))
                return self.reply(404,{'error':'Não encontrado.'})
        except (ValueError,AttributeError) as error:
            self.reply(400,{'error':str(error)})
        except OSError:
            self.reply(500,{'error':'Não foi possível salvar o índice local. Estado anterior preservado.'})


if __name__=='__main__':
    imports=json.loads(STORE.read_text(encoding='utf-8'))['imports'] if STORE.exists() else []
    commit(imports)
    print(f'Entre documentos: http://localhost:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from model import predict

ROOT = Path(__file__).parent
MODEL = json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
PORT = int(os.environ.get('PORT', '3014'))


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload, mime='application/json'):
        data = payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get('Host') in [f'localhost:{PORT}', f'127.0.0.1:{PORT}']

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {'error':'Host inválido.'})
        paths={'/':('public/index.html','text/html'),'/app.js':('public/app.js','text/javascript'),'/style.css':('public/style.css','text/css'),'/evaluation.json':('evaluation.json','application/json')}
        if self.path not in paths:
            return self.reply(404, {'error':'Não encontrado.'})
        path,mime=paths[self.path]
        self.reply(200,(ROOT/path).read_bytes(),mime)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin') != f'http://localhost:{PORT}' or self.headers.get('X-Demo-Request') != '1':
            return self.reply(403, {'error':'Origem inválida.'})
        if self.path != '/api/classify':
            return self.reply(404, {'error':'Não encontrado.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size <= 0 or size > 120000:
                raise ValueError('Lote excede o limite de tamanho.')
            data=json.loads(self.rfile.read(size))
            texts=data.get('texts')
            if not isinstance(texts,list) or not 1 <= len(texts) <= 100:
                raise ValueError('Envie de 1 a 100 avaliações.')
            results=[]
            for index,text in enumerate(texts):
                try:
                    results.append({'line':index+1,**predict(MODEL,text)})
                except ValueError as error:
                    results.append({'line':index+1,'error':str(error)})
            self.reply(200,{'results':results,'model_version':MODEL['version']})
        except (ValueError,AttributeError) as error:
            self.reply(400,{'error':str(error)})


if __name__ == '__main__':
    print(f'Entre linhas: http://localhost:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()

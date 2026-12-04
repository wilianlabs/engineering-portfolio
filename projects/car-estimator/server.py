import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from train import ROOT, predict

MODEL=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
REPORT=json.loads((ROOT/'evaluation.json').read_text(encoding='utf-8'))
PORT=int(os.environ.get('PORT','3012'))


class Handler(BaseHTTPRequestHandler):
    def reply(self,status,payload,mime='application/json'):
        data=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status)
        for key,value in {'Content-Type':mime+'; charset=utf-8','Content-Length':str(len(data)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}.items():
            self.send_header(key,value)
        self.end_headers();self.wfile.write(data)

    def allowed(self):
        return self.headers.get('Host') in [f'localhost:{PORT}',f'127.0.0.1:{PORT}']

    def do_GET(self):
        if not self.allowed():
            return self.reply(403,{'error':'Host inválido.'})
        if self.path=='/api/options':
            return self.reply(200,{'transform':MODEL['transform'],'evaluation':REPORT})
        files={'/':('public/index.html','text/html'),'/app.js':('public/app.js','text/javascript'),'/style.css':('public/style.css','text/css')}
        if self.path not in files:
            return self.reply(404,{'error':'Não encontrado.'})
        name,mime=files[self.path];self.reply(200,(ROOT/name).read_bytes(),mime)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=f'http://localhost:{PORT}' or self.headers.get('X-Demo-Request')!='1':
            return self.reply(403,{'error':'Origem inválida.'})
        if self.path!='/api/estimate':
            return self.reply(404,{'error':'Não encontrado.'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 1<=length<=10000:
                raise ValueError('Corpo de requisição inválido.')
            row=json.loads(self.rfile.read(length))
            value=predict(MODEL,row)
            self.reply(200,{'estimate_usd':round(value,2),'baseline_usd':MODEL['baseline_median_usd'],
                           'mae_usd':REPORT['mae_usd'],'warning':'Estimativa histórica de estudo. MAE é erro médio de avaliação, não intervalo de confiança ou garantia individual.'})
        except (ValueError,TypeError,KeyError) as error:
            self.reply(400,{'error':str(error)})


if __name__=='__main__':
    print(f'Valor em contexto: http://localhost:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()

"""Loopback-only UI for synthetic CSV/TSV; does not write uploaded content to disk."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from cleaner import preview

ROOT = Path(__file__).parent
PORT = int(os.environ.get('PORT', '3010'))
FILES = {'/': ('public/index.html', 'text/html'), '/app.js': ('public/app.js', 'text/javascript'),
         '/style.css': ('public/style.css', 'text/css'), '/sample.csv': ('sample.csv', 'text/csv')}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, status, content, kind='application/json'):
        body = json.dumps(content, ensure_ascii=False).encode() if kind == 'application/json' else content
        self.send_response(status)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        return self.headers.get('Host') in [f'localhost:{PORT}', f'127.0.0.1:{PORT}']

    def do_GET(self):
        if not self.host_ok(): return self.send(403, {'error': 'Host não autorizado.'})
        entry = FILES.get(urlsplit(self.path).path)
        if not entry: return self.send(404, {'error': 'Não encontrado.'})
        return self.send(200, (ROOT / entry[0]).read_bytes(), entry[1])

    def do_POST(self):
        if not self.host_ok() or self.headers.get('Origin', f'http://{self.headers.get("Host")}') != f'http://{self.headers.get("Host")}' or self.headers.get('X-Requested-With') != 'sheet-cleaner':
            return self.send(403, {'error': 'Origem não autorizada.'})
        if urlsplit(self.path).path != '/api/preview': return self.send(404, {'error': 'Não encontrado.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size < 1 or size > 2_000_000: return self.send(413, {'error': 'Solicitação deve ter até 2 MB.'})
            if self.headers.get_content_type() != 'application/json': return self.send(415, {'error': 'Envie JSON.'})
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict): raise ValueError('Objeto JSON esperado.')
            result = preview(payload.get('source'), payload.get('delimiter', ','), payload.get('date_policy', 'review'), payload.get('decimal_policy', 'br'))
            return self.send(200, result)
        except (ValueError, TypeError, KeyError) as error:
            return self.send(400, {'error': str(error)})
        except Exception:
            return self.send(400, {'error': 'Arquivo inválido. Confira estrutura e tamanho.'})


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    print(f'Limpeza de planilhas: http://localhost:{PORT}', flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

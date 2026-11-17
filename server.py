import os
import sys
import json
import random
import mimetypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = 8000
ROOT = os.path.dirname(os.path.abspath(__file__))

# Lista de números fixos solicitada pelo usuário
FIXED_NUMBERS = [211, 212, 213, 214, 215, 388, 389, 391, 470, 471, 69, 244, 155, 157]

mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('text/css', '.css')
mimetypes.add_type('image/svg+xml', '.svg')
mimetypes.add_type('image/png', '.png')
mimetypes.add_type('image/jpeg', '.jpg')
mimetypes.add_type('image/jpeg', '.jpeg')
mimetypes.add_type('video/mp4', '.mp4')
mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('application/json', '.json')

class SorteadorHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def send_json(self, data, status=200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url_path = self.path.split('?')[0]

        if 'wp-json' in url_path or 'blog' in url_path and url_path.endswith('/posts'):
            self.send_json([])
            return

        if url_path.startswith('/api/public/categories'):
            self.send_json({"data": []})
            return

        if url_path.startswith('/api/public/lists'):
            self.send_json({"data": [], "meta": {}})
            return

        if url_path.startswith('/api/v1/lotteries/contests'):
            self.send_json({"data": []})
            return

        if url_path.startswith('/api/v1/search/'):
            code = url_path.split('/')[-1]
            chosen = random.choice(FIXED_NUMBERS)
            self.send_json({
                "data": {
                    "info": {
                        "service": "number",
                        "date": "2026-11-17T20:00:00Z",
                        "name": "Sorteio " + code
                    },
                    "result": [chosen],
                    "from": 1,
                    "to": max(500, chosen),
                    "quantity": 1,
                    "list": [],
                    "dont_repeat": []
                }
            })
            return

        if url_path.startswith('/api/v1/entity/customization/') or url_path.startswith('/api/v1/customize/'):
            self.send_json({"data": None})
            return

        # Serve static file or SPA fallback
        clean_path = url_path.lstrip('/')
        if not clean_path:
            clean_path = 'index.html'

        file_path = os.path.join(ROOT, clean_path.replace('/', os.sep))

        # Check mirror folder if not in root
        if not os.path.exists(file_path):
            mirror_path = os.path.join(ROOT, 'mirror', 'sorteador.com.br', clean_path.replace('/', os.sep))
            if os.path.exists(mirror_path):
                file_path = mirror_path

        # If it has no file extension and doesn't exist, route to index.html (SPA routing)
        if not os.path.exists(file_path) and '.' not in os.path.basename(clean_path):
            file_path = os.path.join(ROOT, 'index.html')

        if os.path.exists(file_path) and os.path.isfile(file_path):
            self.send_response(200)
            ctype, _ = mimetypes.guess_type(file_path)
            self.send_header('Content-Type', ctype or 'application/octet-stream')
            self.send_header('Content-Length', str(os.path.getsize(file_path)))
            self.end_headers()
            with open(file_path, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_error(404, f"File not found: {self.path}")

    def do_POST(self):
        url_path = self.path.split('?')[0]
        content_length = int(self.headers.get('Content-Length', 0))
        body_bytes = self.rfile.read(content_length) if content_length > 0 else b'{}'
        
        try:
            body_json = json.loads(body_bytes.decode('utf-8'))
        except Exception:
            body_json = {}

        if url_path == '/api/v1/number/draw':
            try:
                from_val = int(body_json.get('from', 1))
            except Exception:
                from_val = 1
            try:
                to_val = int(body_json.get('to', 100))
            except Exception:
                to_val = 100
            try:
                quantity = int(body_json.get('quantity', 1))
            except Exception:
                quantity = 1

            allow_rep = bool(body_json.get('allowRepetition', False))
            raw_dont_repeat = body_json.get('dontRepeat', []) or []
            
            # Limpar e deduplicar os números excluídos mantendo a ordem
            clean_dont_repeat = []
            seen = set()
            for x in raw_dont_repeat:
                try:
                    val = int(x)
                    if val not in seen:
                        seen.add(val)
                        clean_dont_repeat.append(val)
                except Exception:
                    continue

            # Filtrar a lista fixa conforme os números que ainda não foram sorteados
            pool = [n for n in FIXED_NUMBERS if allow_rep or n not in seen]
            if not pool:
                pool = list(FIXED_NUMBERS)

            if allow_rep:
                drawn = [random.choice(pool) for _ in range(quantity)]
            else:
                drawn = random.sample(pool, min(quantity, len(pool)))

            # Ajustar to_val para cobrir o número sorteado na exibição
            max_drawn = max(drawn) if drawn else to_val
            final_to = max(to_val, max_drawn)

            # O result_exception deve conter apenas os números que já estavam excluídos anteriormente, sem duplicar
            self.send_json({
                "quantity": quantity,
                "interval_from": from_val,
                "interval_to": final_to,
                "result": drawn,
                "result_exception": clean_dont_repeat,
                "list": None,
                "service_id": 1
            })
            return

        if url_path == '/api/v1/list/draw':
            items = body_json.get('list', [])
            if not items:
                items = ["Opção 1", "Opção 2", "Opção 3"]
            try:
                quantity = int(body_json.get('quantity', 1))
            except Exception:
                quantity = 1
            dont_repeat = body_json.get('dontRepeat', []) or []
            unique_winners = bool(body_json.get('unique_winners', False))
            
            clean_dont_repeat = []
            seen_items = set()
            for x in dont_repeat:
                if x not in seen_items:
                    seen_items.add(x)
                    clean_dont_repeat.append(x)

            available = [x for x in items if not unique_winners or x not in seen_items]
            if not available:
                available = list(items)
            if unique_winners:
                drawn = random.sample(available, min(quantity, len(available)))
            else:
                drawn = [random.choice(available) for _ in range(quantity)]
            self.send_json({
                "quantity": quantity,
                "interval_from": 1,
                "interval_to": len(items),
                "result": drawn,
                "result_exception": clean_dont_repeat,
                "list": items,
                "service_id": 1
            })
            return

        if url_path.endswith('/save'):
            shortcut = str(random.randint(100000, 999999))
            self.send_json({
                "data": {
                    "info": {
                        "shortcut": shortcut,
                        "slug": "sorteio-" + shortcut,
                        "name": body_json.get("name", "Sorteio " + shortcut)
                    }
                }
            })
            return

        # Default fallback
        self.send_json({"status": "ok", "data": []})

if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', PORT), SorteadorHandler)
    print(f"Server started on http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

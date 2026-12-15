#!/usr/bin/env python3
"""IngridFlix - servidor local (só biblioteca padrão do Python).

Uso:  python3 server.py   ->  abra http://localhost:8000

Serve o site estático e oferece uma API simples para o painel admin:
  GET  /api/content         -> data/content.json
  POST /api/content         -> grava data/content.json (JSON completo)
  POST /api/upload          -> {filename, data(base64)} grava em photos/
  POST /api/delete-photo    -> {path} apaga a foto de photos/
No GitHub Pages a API não existe: o site só lê data/content.json.
"""
import base64
import json
import os
import re
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PHOTOS = os.path.join(ROOT, "photos")
CONTENT = os.path.join(ROOT, "data", "content.json")
PORT = int(os.environ.get("PORT", 8000))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        if self.path.startswith("/api/content"):
            with open(CONTENT, encoding="utf-8") as f:
                return self._json(200, json.load(f))
        if self.path.startswith("/api/ping"):
            return self._json(200, {"ok": True})
        return super().do_GET()

    def do_POST(self):
        try:
            data = self._body()
            if self.path == "/api/content":
                tmp = CONTENT + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                os.replace(tmp, CONTENT)
                return self._json(200, {"ok": True})

            if self.path == "/api/upload":
                name = os.path.basename(data.get("filename", "foto.jpg"))
                stem, ext = os.path.splitext(name)
                ext = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic") else ".jpg"
                stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", stem).strip("-")[:40] or "foto"
                final = f"{int(time.time() * 1000)}-{stem}{ext}"
                raw = data["data"].split(",", 1)[-1]
                with open(os.path.join(PHOTOS, final), "wb") as f:
                    f.write(base64.b64decode(raw))
                return self._json(200, {"ok": True, "path": f"photos/{final}"})

            if self.path == "/api/delete-photo":
                name = os.path.basename(data.get("path", ""))
                target = os.path.join(PHOTOS, name)
                if name and name != "ingrid-hero.jpg" and os.path.isfile(target):
                    os.remove(target)
                return self._json(200, {"ok": True})

            return self._json(404, {"error": "rota não encontrada"})
        except Exception as e:  # noqa
            return self._json(500, {"error": str(e)})


if __name__ == "__main__":
    os.makedirs(PHOTOS, exist_ok=True)
    print(f"💜 IngridFlix rodando em http://localhost:{PORT}  (admin: /admin.html)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

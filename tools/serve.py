# Preview server that behaves like Cloudflare Pages: /about serves about.html, unknown paths get 404.html
import http.server, os, sys
ROOT = sys.argv[1]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def send_head(s):
        p = s.path.split('?')[0].split('#')[0]
        fs = os.path.join(ROOT, p.lstrip('/'))
        if p != '/' and not os.path.isfile(fs) and os.path.exists(fs.rstrip('/') + '.html'):
            s.path = p.rstrip('/') + '.html' + (s.path[len(p):])
        elif p != '/' and not os.path.exists(fs):
            s.path = '/404.html'
        return super().send_head()
http.server.ThreadingHTTPServer(('', int(sys.argv[2]) if len(sys.argv)>2 else 8765), H).serve_forever()

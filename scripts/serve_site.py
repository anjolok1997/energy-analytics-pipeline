"""Serve a built site locally the way GitHub Pages does (clean URLs: /findings ->
findings.html), so the preview's links work. Usage: python scripts/serve_site.py [dir] [port]"""
import http.server
import os
import sys

root = sys.argv[1] if len(sys.argv) > 1 else "site/dist"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 3000


class CleanURLs(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=root, **kw)

    def send_head(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        local = os.path.join(root, path.lstrip("/"))
        clean = path != "/" and not os.path.splitext(path)[1] and not os.path.isdir(local)
        if clean and os.path.exists(local + ".html"):
            self.path = path + ".html" + self.path[len(path):]
        return super().send_head()


print(f"Serving {root} at http://localhost:{port}  (Ctrl-C to stop)")
http.server.ThreadingHTTPServer(("127.0.0.1", port), CleanURLs).serve_forever()

from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit
import os
root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
 def do_GET(self):
  if urlsplit(self.path).path.lower() in ('/inancin-golgesinde','/inancin-golgesinde/') and urlsplit(self.path).path != '/INANCIN-GOLGESINDE/':
   self.send_response(302); self.send_header('Location','/INANCIN-GOLGESINDE/'); self.end_headers(); return
  super().do_GET()
 def translate_path(self,path):
  if path.startswith('/INANCIN-GOLGESINDE/'): path=path[len('/INANCIN-GOLGESINDE'):]
  return super().translate_path(path)
os.chdir(root/'dist')
with ThreadingHTTPServer(('127.0.0.1',4321),Handler) as server:
 print('http://127.0.0.1:4321/INANCIN-GOLGESINDE/')
 try: server.serve_forever()
 except KeyboardInterrupt: pass

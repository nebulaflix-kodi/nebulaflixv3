# -*- coding: utf-8 -*-
"""Servidor de vídeo falso en 127.0.0.1:8099. Sirve NB_VIDEO (o v.mkv, aquí al lado) para cualquier dirección. Para hacerlo:
  ffmpeg -f lavfi -i testsrc=size=640x360:rate=24 -f lavfi -i sine=300 -t 1500 -c:v libx264 -b:v 700k -c:a aac v.mkv
Con el fichero /tmp/falso.modo se le hace fallar: «lento N», «corta BYTES», «caido», «caduca SEG» o «para»."""
import http.server,os,re,time,socketserver
F=os.environ.get('NB_VIDEO',os.path.join(os.path.dirname(os.path.abspath(__file__)),'v.mkv')); N=os.path.getsize(F); T0={}
def modo():
    try: return open('/tmp/falso.modo').read().split()
    except OSError: return []
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def do_HEAD(s): s.do_GET(True)
    def do_GET(s,cab=False):
        m=modo(); tok=s.path.split('/')[1]; T0.setdefault(tok,time.time())
        open('/tmp/falso.log','a').write(f"{time.strftime('%H:%M:%S')} {s.command} {s.path} {s.headers.get('Range')} {m}\n")
        if m[:1]==['lento']: time.sleep(float(m[1]))
        if m[:1]==['caido'] or (m[:1]==['caduca'] and time.time()-T0[tok]>float(m[1])):
            s.send_response(403); s.send_header('Content-Length','0'); s.end_headers(); return
        r=re.match(r'bytes=(\d+)-(\d*)',s.headers.get('Range') or ''); a,b=(int(r[1]),int(r[2] or N-1)) if r else (0,N-1)
        s.send_response(206 if r else 200); s.send_header('Accept-Ranges','bytes'); s.send_header('Content-Type','video/x-matroska')
        if r: s.send_header('Content-Range',f'bytes {a}-{b}/{N}')
        s.send_header('Content-Length',str(b-a+1)); s.end_headers()
        if cab: return
        with open(F,'rb') as fh:
            fh.seek(a); q=b-a+1; env=0
            while q>0:
                d=fh.read(min(65536,q)); 
                try: s.wfile.write(d)
                except OSError: return
                q-=len(d); env+=len(d); mm=modo()
                if mm[:1]==['corta'] and env>float(mm[1]): s.connection.close(); s.close_connection=True; return
                if mm[:1]==['caido']: s.connection.close(); s.close_connection=True; return
                while modo()[:1]==['para']: time.sleep(.5)
class S(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True; allow_reuse_address=True
S(('127.0.0.1',8099),H).serve_forever()

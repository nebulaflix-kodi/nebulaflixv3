"""Kodi simulado: lo justo para que Skin Shortcuts genere el menú fuera de Kodi."""
import os,shutil
SKIN=os.environ['SS_SKIN']; ENV=os.environ['SS_ENV']
def translatePath(p):
    m={'special://skin/':SKIN+'/','special://profile/':ENV+'/profile/','special://masterprofile/':ENV+'/profile/','special://userdata/':ENV+'/profile/','special://home/':ENV+'/home/','special://xbmc/':ENV+'/home/','special://temp/':'/tmp/'}
    p=p.replace('\\','/')
    for k,v in m.items():
        if p.startswith(k): return v+p[len(k):]
    if p.rstrip('/') in ('special://skin','special://profile'): return m[p.rstrip('/')+'/']
    return p
def exists(p): return os.path.exists(translatePath(p))
def mkdir(p): os.makedirs(translatePath(p),exist_ok=True); return True
def mkdirs(p): return mkdir(p)
def delete(p):
    try: os.remove(translatePath(p)); return True
    except Exception: return False
def copy(a,b): shutil.copy(translatePath(a),translatePath(b)); return True
def rename(a,b): os.replace(translatePath(a),translatePath(b)); return True
def listdir(p):
    p=translatePath(p); d=[];f=[]
    for n in os.listdir(p): (d if os.path.isdir(os.path.join(p,n)) else f).append(n)
    return d,f
class File:
    def __init__(s,p,m='r'): s.f=open(translatePath(p),m.replace('w','w') if 'b' in m else m+'b' if m in('r','w') else m)
    def read(s): return s.f.read().decode('utf-8') if hasattr(s.f,'mode') and 'b' in s.f.mode else s.f.read()
    def readBytes(s): return s.f.read()
    def write(s,x): s.f.write(x.encode('utf-8') if isinstance(x,str) else x); return True
    def close(s): s.f.close()
    def __enter__(s): return s
    def __exit__(s,*a): s.close()
class Stat:
    def __init__(s,p): s.p=translatePath(p)
    def st_mtime(s): return int(os.path.getmtime(s.p))

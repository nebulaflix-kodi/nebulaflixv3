"""Kodi simulado: lo justo para que Skin Shortcuts genere el menú fuera de Kodi."""
import os,re,json
LOGDEBUG=0;LOGINFO=1;LOGWARNING=2;LOGERROR=4;LOGFATAL=6;LOGNONE=7
SKIN=os.environ.get('SS_SKIN')
BUILTINS=[]
def log(msg,level=0):
    if level>=2 or os.environ.get('SS_VERBOSE'): print('LOG',level,msg)
def getInfoLabel(x):
    return {'System.BuildVersion':'21.3 (21.3.0) Git:x','System.ProfileName':'Master user','System.Language':'Spanish','Skin.CurrentTheme':'SKINDEFAULT','Skin.CurrentColourTheme':'SKINDEFAULT','System.ScreenWidth':'1920'}.get(x,'')
def getCondVisibility(c): return False
def getSkinDir(): return 'skin.nebulaflix'
def executebuiltin(c,wait=False): BUILTINS.append(c)
def executeJSONRPC(s):
    d=json.loads(s); return json.dumps({"id":d.get('id',1),"jsonrpc":"2.0","result":{}})
def getLocalizedString(i): return f'$LOCALIZE[{i}]'
def getLanguage(*a,**k): return 'Spanish'
def sleep(ms): pass
def translatePath(p): import xbmcvfs; return xbmcvfs.translatePath(p)
class Monitor:
    def abortRequested(self): return False
    def waitForAbort(self,t=0): return False
class Player:
    def __init__(self,*a): pass
    def isPlaying(self): return False
class Keyboard:
    def __init__(self,*a): pass
def skinHasImage(p):
    return os.path.exists(os.path.join(os.environ['SS_SKIN'],'media',p)) if p else False
def getRegion(k): return ''
def __getattr__(n):
    raise AttributeError(n)

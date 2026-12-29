"""Kodi simulado: lo justo para que Skin Shortcuts genere el menú fuera de Kodi."""
PROPS={}
class Window:
    def __init__(s,i=10000): s.i=i
    def getProperty(s,k): return PROPS.get((s.i,k.lower()),'')
    def setProperty(s,k,v): PROPS[(s.i,k.lower())]=v
    def clearProperty(s,k): PROPS.pop((s.i,k.lower()),None)
class WindowXMLDialog:
    def __init__(s,*a,**k): pass
class WindowXML(WindowXMLDialog): pass
class DialogProgressBG:
    def create(s,*a): pass
    def update(s,*a,**k): pass
    def close(s): pass
class DialogProgress(DialogProgressBG):
    def iscanceled(s): return False
class Dialog:
    def __getattr__(s,n): return lambda *a,**k: None
class ListItem:
    def __init__(s,label='',label2='',*a,**k): s.label=label;s.label2=label2;s.props={};s.art={}
    def getLabel(s): return s.label
    def getLabel2(s): return s.label2
    def setLabel(s,l): s.label=l
    def setLabel2(s,l): s.label2=l
    def setProperty(s,k,v): s.props[k.lower()]=v
    def getProperty(s,k): return s.props.get(k.lower(),'')
    def setArt(s,a): s.art.update(a)
    def getArt(s,k): return s.art.get(k,'')
    def setPath(s,p): s.path=p
    def getPath(s): return getattr(s,'path','')
    def setInfo(s,*a,**k): pass
def getCurrentWindowId(): return 10000
def getCurrentWindowDialogId(): return 9999

"""Kodi simulado: lo justo para que Skin Shortcuts genere el menú fuera de Kodi."""
import os
class Addon:
    def __init__(s,id=None): s.id=id or 'script.skinshortcuts'
    def getAddonInfo(s,k):
        return {'id':s.id,'name':'Skin Shortcuts','version':'2.0.3','path':os.environ['SS_ADDON'],'profile':'special://profile/addon_data/'+s.id+'/'}.get(k,'')
    def getLocalizedString(s,i): return f'$ADDON[{s.id} {i}]'
    def getSetting(s,k): return ''
    def getSettingBool(s,k): return False
    def setSetting(s,k,v): pass

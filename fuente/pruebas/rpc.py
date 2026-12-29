import socket,json,sys
_S=[None]
def _abre():
    s=socket.create_connection(('127.0.0.1',9090),10); s.settimeout(30); _S[0]=s
    _pide('JSONRPC.SetConfiguration',{'notifications':dict.fromkeys('Player Playlist GUI System VideoLibrary AudioLibrary Application Input Other PVR'.split(),False)})
def _pide(m,p):
    s=_S[0]; s.sendall(json.dumps({"jsonrpc":"2.0","id":77,"method":m,"params":p or {}}).encode()); b=b''; d=json.JSONDecoder()
    while True:
        r=s.recv(65536)
        if not r: raise ConnectionError('cerrada')
        b+=r; t=b.decode('utf8','ignore').lstrip()
        while t:
            try: o,i=d.raw_decode(t)
            except ValueError: break
            if o.get('id')==77: return o
            t=t[i:].lstrip()
def rpc(m,p=None):
    for i in (0,1):
        try:
            if _S[0] is None: _abre()
            return _pide(m,p)
        except (ConnectionError,BrokenPipeError,OSError):
            _S[0]=None
            if i: raise
if __name__=='__main__': print(json.dumps(rpc(sys.argv[1],json.loads(sys.argv[2]) if len(sys.argv)>2 else None),ensure_ascii=False)[:3000])

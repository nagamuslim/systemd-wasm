import ssl,socket,struct,threading
import os
C=os.environ.get('CERT_DIR','./certs').rstrip('/')+'/'
ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(C+'good.pem',C+'good.key')
def recvn(c,n):
    b=b''
    while len(b)<n:
        x=c.recv(n-len(b))
        if not x: raise EOFError
        b+=x
    return b
def handle(raw):
    try:
        c=ctx.wrap_socket(raw,server_side=True)
        while True:
            L=struct.unpack('>H',recvn(c,2))[0]; q=recvn(c,L)
            i=12
            while q[i]: i+=q[i]+1
            qt=struct.unpack('>H',q[i+1:i+3])[0]; qend=i+5
            r=q[:2]+b'\x81\x80'+q[4:6]+(b'\x00\x01' if qt==1 else b'\x00\x00')+b'\x00\x00\x00\x00'+q[12:qend]
            if qt==1: r+=b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04'+bytes([203,0,113,50])
            c.sendall(struct.pack('>H',len(r))+r)
    except Exception: pass
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',853)); s.listen(16)
print('dot server up',flush=True)
while True:
    c,_=s.accept(); threading.Thread(target=handle,args=(c,),daemon=True).start()

import ssl,socket,struct,sys
host,sni=sys.argv[1],sys.argv[2]
ctx=ssl.create_default_context()
s=ctx.wrap_socket(socket.create_connection((host,853),timeout=25),server_hostname=sni)
q=b'\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00\x07example\x03com\x00\x00\x01\x00\x01'
s.sendall(struct.pack('>H',len(q))+q); n=struct.unpack('>H',s.recv(2))[0]; r=s.recv(n)
print('DoT OK', s.version(), 'peer cert subject', dict(x[0] for x in s.getpeercert()['subject']).get('commonName'), 'answer', '.'.join(str(b) for b in r[-4:]))

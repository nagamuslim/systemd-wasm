import http.server, ssl, threading, functools, sys
import os
D=os.environ.get('WWW_DIR','./www'); C=os.environ.get('CERT_DIR','./certs').rstrip('/')+'/'
def serve(port, crt, key):
    h=functools.partial(http.server.SimpleHTTPRequestHandler, directory=D)
    h.log_message=lambda *a,**k:None
    s=http.server.ThreadingHTTPServer(('127.0.0.1',port),h)
    c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(C+crt,C+key); s.socket=c.wrap_socket(s.socket,server_side=True)
    threading.Thread(target=s.serve_forever,daemon=True).start()
serve(443,'good.pem','good.key'); serve(8445,'untrusted.pem','untrusted.key'); serve(8446,'wrongname.pem','wrongname.key')
print('https servers up',flush=True); threading.Event().wait()

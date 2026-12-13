#!/bin/bash
# TEST ONLY: local CA + leaf certs for loop.test (strict X.509 extensions, Python 3.13 rejects CAs without keyUsage)
set -euo pipefail; mkdir -p certs; cd certs
mkca(){ openssl req -x509 -newkey rsa:2048 -nodes -keyout $1.key -out $1.pem -days ${DAYS:-30} -subj "/CN=$2" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -addext "subjectKeyIdentifier=hash" 2>/dev/null; }
mk(){ openssl req -newkey rsa:2048 -nodes -keyout $1.key -out $1.csr -subj "/CN=$2" 2>/dev/null; printf "subjectAltName=DNS:$2\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n" > $1.ext; openssl x509 -req -in $1.csr -CA $3.pem -CAkey $3.key -CAcreateserial -out $1.pem -days ${DAYS:-30} -extfile $1.ext 2>/dev/null; }
mkca ca "Local Test Root CA"; mkca evil "Untrusted CA"; mk good loop.test ca; mk untrusted loop.test evil; mk wrongname other.test ca

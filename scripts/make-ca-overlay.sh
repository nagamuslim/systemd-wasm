#!/bin/bash
# TEST ONLY: cpio that adds an extra root CA to the guest trust store. usage: make-ca-overlay.sh ca.pem base-bundle.pem out.cpio
set -euo pipefail; CA=$1; BUNDLE=$2; OUT=$3; W=$(mktemp -d); mkdir -p $W/etc/ssl/certs
cat "$BUNDLE" "$CA" > $W/etc/ssl/cert.pem; cp $W/etc/ssl/cert.pem $W/etc/ssl/certs/ca-certificates.crt
cp "$CA" $W/etc/ssl/certs/$(openssl x509 -hash -noout -in "$CA").0
(cd $W && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT"

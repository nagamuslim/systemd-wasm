#!/bin/bash
curl -s -o /dev/null -m 2 http://127.0.0.1:8765/ || { cd "$(dirname "$0")/../harness" && (setsid nohup node server.js > "${TMPDIR:-/tmp}/harness-server.log" 2>&1 < /dev/null &) ; sleep 2; }

#!/bin/bash
curl -s -o /dev/null -m 2 http://127.0.0.1:8765/ || { cd /home/claude/site && (setsid nohup node server.js > /home/claude/server.log 2>&1 < /dev/null &) ; sleep 2; }

#!/bin/zsh
# Double-click to open the writing desk (only this Mac can reach it).
cd "$(dirname "$0")"
if ! lsof -iTCP:8770 -sTCP:LISTEN >/dev/null 2>&1; then
  nohup ~/video-tools/.venv/bin/python desk/server.py >/tmp/writing-desk.log 2>&1 &
  sleep 1
fi
open "http://127.0.0.1:8770/desk"

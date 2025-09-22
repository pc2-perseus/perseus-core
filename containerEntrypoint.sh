#!/bin/bash
cd perseus || exit
rm -f startup-lock
uvicorn --host 0.0.0.0 --port 8000 --proxy-headers --workers "$PERSEUS_WORKERS" main:app
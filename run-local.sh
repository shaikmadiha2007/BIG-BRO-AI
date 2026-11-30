#!/bin/sh
# No Docker needed: just Python 3.10+
cd "$(dirname "$0")/backend" && python3 -m app.main

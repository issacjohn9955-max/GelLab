#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"

# Finder may start with a narrower PATH than an interactive terminal.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys, tkinter; assert sys.version_info >= (3, 10)' >/dev/null 2>&1; then
    printf '%s\n' 'GelLab 需要带 Tkinter 的 Python 3.10+。可从 https://www.python.org/downloads/macos/ 安装。'
    exit 1
fi
exec python3 main.py

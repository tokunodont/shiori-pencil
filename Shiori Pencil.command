#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/Library/Developer/CommandLineTools/usr/bin:/opt/homebrew/bin:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
if [[ ! -x .venv/bin/python ]]; then uv sync --frozen; fi
if [[ ! -f shiori_pencil/marks.dylib && ! -f shiori_pencil/marks.so ]] && command -v rustc >/dev/null; then
 .venv/bin/python shiori_pencil/build_rust.py || echo 'Using fallback'
fi
exec .venv/bin/python studio/server.py "$@"

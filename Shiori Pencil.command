#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if command -v uv >/dev/null; then
  uv sync --frozen --inexact || {
    echo '依存パッケージの準備に失敗しました。通信環境と上のエラーを確認してください。' >&2
    exit 1
  }
elif [[ ! -x .venv/bin/python ]]; then
  echo '初回は uv が必要です。https://docs.astral.sh/uv/getting-started/installation/ を参照してインストール後、もう一度開いてください。' >&2
  exit 1
fi
if [[ ! -f shiori_pencil/marks.dylib && ! -f shiori_pencil/marks.so ]] && command -v rustc >/dev/null; then
  .venv/bin/python shiori_pencil/build_rust.py || echo 'Numba で描画します。'
fi
exec .venv/bin/python studio/server.py "$@"

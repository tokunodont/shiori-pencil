# 開発と動作確認

[使い始める](../README.md)　·　[描画ガイド](guide.md)

Python 3.11 以降と [uv](https://docs.astral.sh/uv/getting-started/installation/) を用意し、ソースのルートで実行します。更新前の仮想環境に別用途の依存関係がある場合は、別フォルダで試すか、`uv sync` に `--inexact` を付けてください。

```sh
uv sync --locked --extra video
uv run --no-sync shiori-pencil doctor
uv run --no-sync python -m unittest -v
```

通常は Rust の比較テストをスキップします。FFmpeg と video オプションのどちらもない場合は録画テストもスキップします。テストは一時フォルダとローカル接続を使います。

## Rust で高速化する

Rust 1.77 以降とリンカーを用意してください。

```sh
uv run --no-sync python -m shiori_pencil.build_rust
uv run --no-sync shiori-pencil doctor
uv run --no-sync python -m unittest -v
```

次のプロセスから色鉛筆と水彩にローカルの Rust 版を優先します。白黒の `Canvas` は引き続き Numba を使います。`ColorCanvas(..., backend="numba")` で切り替えられます。`SHIORI_BACKEND` 環境変数には `auto`、`rust`、`numba` が使えます。`rust` を指定すると、未ビルドの場合はエラーになります。Rust ソースを変更したら再ビルドしてください。

Rust 版は最大 8192 本ずつ描画順に転送し、重ね合わせや画像の出力前に反映します。同じキャンバスは 1 スレッドで操作してください。配布物にはネイティブバイナリを含めません。

## 困ったとき

| 状況 | 確認すること |
| --- | --- |
| Mac で起動用ファイルが開かない | ターミナルで展開先へ移動し `uv run --frozen shiori-pencil studio` を実行 |
| ブラウザが立ち上がらない | `studio --no-open` にして、表示された 127.0.0.1 の URL を同じ PC で開く |
| 録画が選べない | `uv run --frozen --extra video shiori-pencil studio` で起動し直す |
| 録画に失敗する | システムの FFmpeg が libx264 対応か、出力先に書き込めるかを確認 |
| 見本と手元の絵が異なる | `seed`、`grain`、ライブラリのバージョン、元画像の寸法、描画順をそろえる |
| メモリを多く使う | 小さな画像から試す。白黒の層や `Painting` のチェックポイントを減らす |

問題を報告するときは、OS、`shiori-pencil --version`、`shiori-pencil doctor` の出力と、同梱の見本を使った再現手順を添えてください。ログに含まれる個人名やファイルのパスは伏せてください。

## 見本と配布物を作り直す

作例を変更したときだけ `uv run --no-sync python studio/build_previews.py` で 16 点の見本を再描画します。見本帳の構成や説明、LICENSE、ASSETS.md を変えたら、`uv run --no-sync python tools/showcase.py` で `START.html` を更新します。帆船は `shiori_pencil.demo.crossing().image(grain=7)` を WebP 品質 90 で保存したものです。

```sh
uv run --no-sync python tools/release.py
uv run --no-sync python tools/check_wheel.py
```

`dist/` に ZIP、wheel、ソース配布用 tar.gz、単体の見本帳 HTML、`SHA256SUMS` ができます。スクリプトは公開もアップロードもしません。`check_wheel.py` は新しい Python 3.11 環境に wheel を入れ、リポジトリ外でデモと Studio の描画・ダウンロードを試します。ネットワーク接続が必要になるのは依存関係や Python の取得時です。

公開前には、配布対象と利用条件、作例と参照資料の扱い、Git の履歴、各 OS のテスト結果を確認してください。

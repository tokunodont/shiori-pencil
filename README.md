# Shiori Pencil

Python 3.11 以降で使う鉛筆描画ライブラリ。Numba で筆圧と黒鉛の付着を計算し、reaktiv で変更したレイヤーだけを描き直します。

リポジトリのルートで `uv sync`、動作確認は `uv run python -m unittest`。別のプロジェクトでは `uv add /path/to/shiori-pencil`。

```python
from shiori_pencil import Canvas, Stroke, erase
c = Canvas(size=500, scale=3)
c.set("paper study", Stroke("40 240 180 60 450 310", .5, 2))
c.set("light", erase("170 45 175 140", 8))
c.image(width=320).save("preview.png")
c.set("light", erase("210 45 215 140", 10))
c.image().save("final.png")
print(c.counts)
first, *rest = c.frames()
first.save("process.gif", save_all=True, append_images=rest, duration=250)
```

Stroke は座標列、濃さ、太さ、揺れ幅の順。縦線記号で線を区切ります。set は初回登録順に重ね、同名なら内容を置換。空の set("light") で消去。消しゴムは下の層にも作用します。変更後の合成は全画面単位です。image の box は出力ピクセル単位。frames は現在の線を順に再描画し、置換前の編集履歴は含みません。

初回は JIT コンパイルが発生します。レイヤーごとに 1500 角で約 18 MB を使うため、線はパーツごとにまとめてください。Canvas(cache=".cache") で Joblib の保存を有効化。信頼できるローカル専用フォルダを指定してください。エンジン変更後は古いキャッシュを破棄してください。counts はディスク再利用を含むレイヤー評価回数です。

## 0.2 色鉛筆

```python
from shiori_pencil import ColorCanvas
paper = ColorCanvas(800, 600, "f4e6ce")
paper.line(30, 40, 700, 520, "18294e", width=4, pressure=.72)
paper.save("study.png")
```

ColorCanvas はピクセル単位で即時描画します。line は紙の凹凸と筆圧を考慮します。graphite で Canvas の鉛筆線を重ね、inset で ColorCanvas 同士を合成します。色鉛筆には差分更新や履歴再生はありません。内部では NumPy、Numba、Pillow を使用します。

## v0.3.0 Rust 描画バックエンド

Apple Silicon Mac で動作確認。Python の呼び出し方は同じです。Rust 1.77 以上とリンカーが必要です。リポジトリのルートで実行します。

```sh
uv sync --frozen
uv run python shiori_pencil/build_rust.py
SHIORI_BACKEND=rust uv run python -m unittest
uv run python -c 'from shiori_pencil import ColorCanvas; print(ColorCanvas(8,8).backend)'
```

新しいプロセスではビルド済みの Rust を優先します。未ビルドの場合は Numba で動作します。環境変数 SHIORI_BACKEND または ColorCanvas の backend に auto、rust、numba を指定できます。Rust ソース変更時は再ビルドしてください。バイナリは端末ごとに生成します。

色鉛筆の線は最大8192本ずつ描画順を保って転送し、重ね合わせと出力前に自動で反映します。同じキャンバスへの操作は1スレッドから行ってください。白黒の Canvas は引き続き Numba を使用します。

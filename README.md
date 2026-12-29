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

## v0.4.0 水彩

上記の手順で Rust を再ビルドしてください。水彩部分には Rust が必要です。

```python
from shiori_pencil import ColorCanvas
paper = ColorCanvas(800,800)
paper.line(120,280,520,540,"216075",115)
paper.line(330,290,480,680,"dc8831",135)
paper.watercolor(seed=103, strength=.88, texture=.41, detail=.42)
paper.save("wet.png")
```

watercolor は現在の画面に水彩処理を適用します。strength は混合率、texture は濃淡の揺れ、detail は元の細線を戻す量（各0〜1）。stage は 0、1、2 で初期、40、160ステップ。紙面を512角の計算格子に写し、光学濃度を赤・青の組と緑の組で計算する近似です。縦長の絵ではにじみも縦長になります。inset の feather は縁のぼかし幅（px）、opacity は不透明度です。

shiori_pencil.water.diffuse は 512×512×4 の uint8（水、顔料1、顔料2、紙の凹凸）を受け、3×512×512×2 の顔料を返します。外周1セルは境界として使用。研究用のRattle版は不要です。

## v0.5.0 カラー制作タイムラプス

FFmpeg（libx264 対応）を PATH に置きます。動画は音声なしの MP4。ColorCanvas の実際の描画状態を逐次エンコードします。

```python
from shiori_pencil import ColorCanvas
paper = ColorCanvas(800,800)
with paper.timelapse("drawing.mp4", every=5, size=(1080,1080), fps=24, hold=2) as movie:
    for i in range(400):
        paper.line(80,100+i,720,140+i,"246690")
    movie.capture(12)
    paper.watercolor()
```

every は何本ごとに記録するか、hold は最終フレームの秒数。水彩は Rust が必要で、通常は40・160ステップの状態を記録します。鉛筆合成と inset 後も記録します。capture(12) は現在の絵を12フレーム表示します。録画は再描画時に行い、既存のPNGから履歴を復元する機能はありません。

複数の紙や拡大表示には `with Timelapse("process.mp4") as movie:` の中で `movie.follow(paper, every=10, box=(0,0,400,400))` を使用します。Timelapse は shiori_pencil からインポート。box は左上・右下のピクセル位置。追跡するキャンバスは同時に1枚です。録画に失敗した場合、既存の出力は置換しません。

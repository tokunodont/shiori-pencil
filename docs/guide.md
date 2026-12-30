# 描画ガイド

[はじめに戻る](../README.md)　·　[制作手順の出典](../ARTISTS.md)

コードをファイルに保存したら、ソースのルートで `uv run --frozen python ファイル名.py` を実行します。後の例で同じ出力名を使うと、前の作品は更新されます。

## 鉛筆と消しゴム

```python
from shiori_pencil import Canvas, Stroke, erase

c = Canvas(size=500, scale=3)
c.set("ridge", Stroke("40 240 180 60 450 310", 0.5, 2))
c.set("light", erase("170 45 175 140", 8))
c.image(width=320).save("preview.png")
c.set("light", erase("210 45 215 140", 10))
c.image().save("final.png")
first, *rest = c.frames()
first.save("process.gif", save_all=True, append_images=rest, duration=250)
```

`Canvas` は正方形の白黒の紙です。上の例では 500 × 500 の座標を 3 倍にして、1500 px 角で出力します。`Stroke` には座標列、濃さ、太さ、線の揺れ幅の順に渡します。一本の線には少なくとも 2 点が必要です。線を分けるときは `"10 10 70 30 | 20 20 80 40"` と書きます。

`set` の初回登録順が重ね順です。同じ名前で呼ぶとその層だけを置き換え、`c.set("light")` で空にできます。消しゴムは下の層にも作用します。`frames()` は現在の線を描き順に再現します。置き換える前の状態は記録しません。

変更した層は次に画像が必要になったときに描き直し、最後に全画面を合成します。`c.counts` はディスクからの再利用を含む層ごとの評価回数です。1500 px 角で 1 層約 18 MB を使うので、線はパーツごとにまとめるのがおすすめです。`Canvas(cache=".cache")` で Joblib の保存を有効にできます。自分だけが書き込める場所を使い、エンジンを変更したら古いキャッシュを破棄してください。

## 色鉛筆と水彩

```python
from shiori_pencil import ColorCanvas

page = ColorCanvas(800, 800, paper="fffaf0", seed=83)
page.line(120, 280, 520, 540, "#216075", width=115, pressure=0.4)
page.line(330, 290, 480, 680, "#dc8831", width=135, pressure=0.5)
page.save("dry.png")
page.watercolor(seed=103, strength=0.88, texture=0.41, detail=0.42)
page.save("wet.png")
```

`ColorCanvas` は長方形の紙で、座標は出力ピクセル単位です。色は 6 桁の 16 進数か RGB の 3 値で指定します。`seed` は紙目、`grain` は出力時に足す紙目の強さです。色を重ねた後は画素が変わります。白黒のような層ごとの差し替えには対応しません。

| 操作 | 効果 |
| --- | --- |
| `page.graphite(c, (10, 20), (400, 400))` | 白黒の `Canvas` を指定の位置とサイズで重ねる |
| `page.inset(other, (0, 0), feather=8, opacity=0.7)` | 別の `ColorCanvas` を紙の内側に配置し、縁をぼかす |
| `page.image(box=(0, 0, 400, 400), size=(200, 200))` | 紙の一部を左、上、右、下の順に指定して縮小し、Pillow 画像を返す |
| `page.save("page.png", grain=7)` | その時点の絵を書き出す |

水彩は、`strength` で混合率、`texture` で濃淡の揺れ、`detail` で細線を残す割合を指定します。どれも 0〜1 です。`stage` の 0、1、2 は初期、40 ステップ、160 ステップの状態に対応します。紙全体を 512 × 512 の格子に写してにじみを計算するため、縦長の絵ではにじみも縦長になります。

低水準の `shiori_pencil.water.diffuse` の入力は、水、寒色顔料、暖色顔料、紙の凹凸の順に並んだ 512 × 512 × 4 の uint8 配列です。外周 1 セルは境界に使い、3 時点の顔料の量を 3 × 512 × 512 × 2 で返します。

## 写真を下絵にする

```python
from shiori_pencil import sketch

page = sketch("studio/previews/hopper.webp", long_edge=720, passes=4)
page.save("study.png", grain=8)
page.line(10, 700, 120, 700, "#bc4526", width=5)
page.save("signed.png", grain=8)
```

パスのほかに Pillow の画像も渡せます。向きを補正し、透明部分を白に重ね、長辺 2048 px までの参照画像から輪郭と色を読み取ります。元画像の上限は 4000 万画素です。出力は長辺 1200 px が標準で、最大 4096 px。`size=(幅, 高さ)` で正確な出力寸法に固定すると、縦横比もその寸法に合わせます。描いた画像を新しく保存するため、入力の EXIF は引き継ぎません。

## タイムラプス

`uv run --frozen --extra video python ファイル名.py` で実行します。インストール型なら `python -m pip install ".[video]"` を使います。libx264 対応のシステム FFmpeg がある場合はそちらを優先します。

```python
from shiori_pencil import ColorCanvas

page = ColorCanvas(640, 480)
with page.timelapse("drawing.mp4", every=5, size=(640, 480), fps=24, hold=2) as movie:
    for i in range(240):
        page.line(80, 100 + i, 560, 140 + i, "#246690")
    movie.capture(12)
    page.watercolor()
```

`every` は何本ごとに記録するか、`hold` は最後の絵を何秒残すか、`capture(12)` は現在の絵を 12 フレーム表示する指定です。幅と高さは正の偶数です。線を引くだけでなく、水彩の途中経過や合成後も記録します。既存の PNG から描き順を取り出すことはできません。録画が失敗した場合、以前の MP4 は置き換えません。

別の紙や拡大表示に切り替えるには `from shiori_pencil import Timelapse` とし、`with Timelapse("process.mp4") as movie:` の中で `movie.follow(page, every=10, box=(0, 0, 400, 400))` を呼びます。一度に追跡できる紙は 1 枚です。

## 作例をまとめて描く

以下はソース版の macOS と Linux での例です。Windows では `bash run` を `uv run --frozen python examples/peruse/paint.py` に置き換えてください。録画する場合は `--frozen` の後に `--extra video` を追加します。

```sh
bash run --study
bash run --list
bash run --order hopper hokusai
uv run --frozen python examples/peruse/gallery.py renders
bash run --order monet --until pale_cover --out draft
bash run --order watercolor book-first --film --out comparison
```

`--study` は明暗の習作 3 点を `renders/studies.png` に描きます。`--order` は選んだ順に別プロセスで白紙から描き、`renders/描き順名/` に保存します。`--title "Blue Hour"` で半角英字と単語間のスペースを使った 1〜48 文字のタイトルを入れられます。ファイル名と衝突する語は使えません。同じ場所で再実行すると同名の出力は更新されます。前の結果を残すには `--out` で別の場所を指定してください。

`gallery.py` は完成した画家別の結果から、画像を埋め込んだ `renders/index.html` を作ります。`--until` で途中の工程まで試すと `stop.png` ができます。`--artists` は画家別の 16 種、`--all` は以下の 3 種も含む全 19 種です。

- `watercolor` は、にじみを作ってから細部を描きます。
- `distance` は、壁と遠景を先に描き、灯台もにじませます。
- `book-first` は、本と人物をにじませてから灯台を描きます。

これら 3 種の順番は [orders.json](../examples/peruse/orders.json) で定義します。各工程を一度ずつ含め、各 `step` の `after` に指定した工程を先に実行してください。`Harness.select(*names)` は選択全体を検証します。`Harness.run_many(*names, output=path, runner=render)` は `render(name, folder)` を順に呼び、結果を名前別に返します。独自の runner では毎回新しいキャンバスと録画先を用意します。

ほかの題材で [画家別の手順](../ARTISTS.md) を試すときは、`shiori_pencil.ARTISTS` から手順を選びます。各工程名と `lettering`、`review` をキーにしてキャンバスを受け取る関数を登録し、`artist_harness(canvas, name, operations).run(name)` で実行してください。[atelier.py](../examples/peruse/atelier.py) に構図と工程の実例があります。

`Painting.checkpoint(label)` は画面全体をメモリに複製します。`restore(label)` で画素、描画数、濡れ状態、工程を戻せます。`dry()` はグレーズを許可する状態変更です。実際の乾燥時間は計算しません。

### アルバムの見本

`uv run --frozen python examples/peruse/album.py renders/album` で LUCUBRATION の 16 タイトルを描きます。対応表は [album.py](../shiori_pencil/album.py) にあります。作成済みの見本は `uv run --frozen shiori-pencil studio --samples renders/album` で読み込めます。保存先を変更するときは `--output` を使います。

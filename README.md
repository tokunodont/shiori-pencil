# Shiori Pencil　しおりペンシル

**紙のざらつき、線の揺れ、重ねるほど濃くなる色を、Python で描く。**

![色鉛筆で描いた岬の灯台と赤い帆のヨット。青い海に帆の色が映っている](docs/images/crossing.webp)

*Crossing*　上の絵は [34,993 本の線を引く Python コード](shiori_pencil/demo.py) から生まれました。帆の色を変えると、波に映る色と灯台の屋根も変わります。

白紙から鉛筆や水彩で描くほか、手元の画像を色鉛筆で描き直すこともできます。付属の **Studio** では、窓辺で本を読む人を題材に、16 通りの絵と描き順を見比べられます。

[English](docs/english.md)　·　[描画ガイド](docs/guide.md)　·　[作例の技法と出典](ARTISTS.md)　·　[変更履歴](CHANGELOG.md)

**自分で描いた作品は販売・納品できます。** 作品だけならクレジット表記も使用料も不要です。コードは [MIT](LICENSE) で、著作権表示と許諾文を残せば改変・再販売もできます。同梱の絵とロゴには[別の利用条件](ASSETS.md)があります。

## まず一枚、描いてみる

配布 ZIP を展開したら、**`START.html`** をブラウザで開くと、インストール前に見本を眺められます。ソースを直接取得した場合も、下の手順で描き始められます。

[uv をインストール](https://docs.astral.sh/uv/getting-started/installation/)し、展開したフォルダをターミナルで開いて実行します。初回だけ Python と必要なパッケージの取得、描画処理の準備に少し時間がかかります。

```sh
uv run --frozen shiori-pencil demo
```

フォルダに `crossing.png` ができます。もう一枚、青い帆で描いてみましょう。

```sh
uv run --frozen shiori-pencil demo --accent 235687 --out blue.png
```

同じ名前の画像があると止まります。上書きしたい場合だけ `--force` を付けてください。

## 自分の写真やイラストから描く

```sh
uv run --frozen shiori-pencil sketch photo.jpg
```

元の写真の隣に `photo-sketch.png` ができます。太い線で明暗を置き、少しずつ線を短くして、最後に暗い輪郭を拾います。下の見本で試すには、次のコマンドを使ってください。

```sh
uv run --frozen shiori-pencil sketch studio/previews/hopper.webp --long-edge 720 -o window.png
```

| 元の見本 | 4 回重ねた色鉛筆 |
| --- | --- |
| ![窓辺の読書風景](studio/previews/hopper.webp) | ![光の当たる壁と人物を短い色鉛筆の線で描き直した見本](docs/images/sketch.webp) |

`--passes 2` なら下描きで止まり、`--seed 27` なら線の位置が変わります。写真は端末の中で処理します。

## Studio で描き順を見比べる

Mac では `Shiori Pencil.command` を開きます。ターミナルからは次のコマンドで起動できます。

```sh
uv run --frozen shiori-pencil studio
```

![Studio でホッパーと北斎の技法を並べて比較した画面。下には描画工程のサムネイル](docs/images/studio.webp)

1. **画家と技法** で名前を選ぶと、見本が切り替わります。チェックを入れると複数選べます。
2. **描画する** を押すと、作品名と技法の組み合わせごとに白紙から描きます。完成後は下の再生ボタンで工程をたどれます。
3. **書き出し** から 2560 × 2560 px の PNG や JPEG を保存できます。録画をオンにして描いた場合は MP4 も選べます。

保存先は `renders/studio/作品名/画家名/` です。同じ組み合わせは更新されます。終了は起動したターミナルで **Control + C**。ブラウザが開かない場合は、ターミナルに出た `http://127.0.0.1:…` を開いてください。

Studio はこの PC 内で動作します。作品のアップロード機能はありません。美術館などの資料リンクを開くときは外部サイトに接続します。自分の構図を描くには下の Python API を使います。

### 動画の設定

録画する場合は、Studio の起動時に `--extra video` を付けます。すでに libx264 対応の FFmpeg が使える場合は不要です。

```sh
uv run --frozen --extra video shiori-pencil studio
```

工程再生は各段階を等間隔で見せます。録画では線を引く途中の画面を記録し、無音の MP4 を作ります。録画をオフにして描き直しても前の動画は残ります。

帆船のデモや、写真を鉛筆で描き直すところも録画できます。以下の例では、PNG と同じ名前の MP4 を隣に保存します。

```sh
uv run --frozen --extra video shiori-pencil demo --film -o sailing.png
uv run --frozen --extra video shiori-pencil sketch studio/previews/hopper.webp --film -o drawing.png
```

## Python から描く

Python 3.11 以降の仮想環境では、ソースのルートで `python -m pip install .` を実行できます。wheel を入手した場合は `python -m pip install ファイル名.whl` でも使えます。インストール後は上のコマンドの `uv run --frozen` を省けます。

```python
from shiori_pencil import ColorCanvas

page = ColorCanvas(720, 360, paper="#f8f3e5", seed=83)
for i in range(60):
    page.line(112 + i * 3, 284, 302, 52, "#e54721", width=2, pressure=0.58)
page.line(302, 42, 302, 304, "#132b40", width=3)
page.line(74, 305, 524, 305, "#185989", width=4)
page.save("sail.png", grain=7)
```

線の始点と終点は左上を原点とするピクセル座標です。`width` は太さ、`pressure` は 0〜1 の筆圧。水彩も標準で使えます。Rust は高速化のためのオプションです。

- [鉛筆のレイヤー、消しゴム、水彩、録画、作例の描き順](docs/guide.md)
- [テスト、配布ファイルの作成、困ったときの確認方法](docs/development.md)

動作を確かめるには `uv run --frozen shiori-pencil doctor` を実行してください。FFmpeg が見つからない場合も静止画は描けます。

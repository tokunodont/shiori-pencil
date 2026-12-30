"""Build a self-contained gallery from the finished artist workflows."""

import argparse
import base64
import html
import io
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from PIL import Image

from shiori_pencil import ARTISTS
from shiori_pencil._notices import notice_files


def img(file, width):
    out = io.BytesIO()
    with Image.open(file) as im:
        im.thumbnail((width, 1900))
        im.convert("RGB").save(out, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def collect(root):
    data = []
    sources = Path(__file__).with_name("sources.json")
    for row in json.loads(sources.read_text(encoding="utf-8")):
        key = row[0]
        if key not in ARTISTS or len(row[-1].split()) != len(ARTISTS[key]):
            raise ValueError(f"sources.json の工程名を確認してください（{key}）")
        url = urlsplit(row[2])
        if url.scheme != "https" or not url.hostname:
            raise ValueError(f"sources.json の出典 URL を確認してください（{key}）")
        folder = root / key
        history = folder / "steps.json"
        if not history.exists():
            continue
        steps = json.loads(history.read_text(encoding="utf-8"))
        if steps != ARTISTS[key] + ["lettering", "review"]:
            print(f"{key} は制作途中のためスキップしました。", file=sys.stderr)
            continue
        data.append(
            [
                *row,
                img(folder / "preview.png", 800),
                img(folder / "Window.png", 450),
                [img(folder / (step + ".png"), 480) for step in steps[:-1]],
            ]
        )
    if not data:
        raise ValueError(
            "完成した作例がありません。先に ./run --order hopper hokusai を実行してください"
        )
    return data


TEMPLATE = """<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PERUSE / 制作過程の比較</title>
<style>
  body { background: #f6f4ef; color: #1e303b; margin: 3.2vw; font: 14px/1.65 system-ui }
  h1 { letter-spacing: .12em; font-size: 36px; margin: 0 }
  h2 { font-size: 15px }
  header, nav, section { display: flex; align-items: center; gap: 14px; flex-wrap: wrap }
  header { justify-content: space-between; border-bottom: 1px solid; padding-bottom: 10px }
  small { letter-spacing: .12em }
  nav { margin: 18px 0 }
  button { background: none; color: inherit; border: 1px solid #b3b4b0;
           border-radius: 5px; padding: 7px 12px; font: inherit; cursor: pointer }
  button[aria-pressed=true] { background: #213642; color: white }
  main { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, max(210px, 17vw)), 1fr)); gap: 1.5vw }
  article { min-width: 0 }
  .zoom { width: 100%; border: none; padding: 0; border-radius: 0; cursor: zoom-in }
  img { display: block; width: 100%; max-height: 67vh; object-fit: contain }
  b, a { color: #99502e }
  summary, label { cursor: pointer }
  input { accent-color: #99502e }
  details { padding: 8px 0; border-top: 1px solid #b3b4b0 }
  dialog { background: #faf9f5; border: none; max-width: 90vw }
  dialog img { max-height: 85vh; cursor: zoom-out }
  dialog::backdrop { background: #13242cee }
  footer { margin-top: 30px }
  pre { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 12px }
</style>

<header><h1>PERUSE</h1><small>SHIORI PENCIL　 /　 STUDY_COUNT</small></header>
<nav aria-label="表示する画家"><button id="all">全選択</button><button id="none">解除</button></nav>
<section aria-label="表示方法">
  <button data-mode="full">完成画</button>
  <button data-mode="crop">窓の拡大</button>
  <button data-mode="steps">工程を比較</button>
  <input type="range" aria-label="制作の進み具合" min="0" value="0" hidden>
  <button id="play" hidden>自動再生</button>
</section>
<p id="note" hidden>各工程を等間隔で表示します。実際の制作時間とは異なります。</p>
<p id="empty" hidden>画家を選んでください。</p>
<main></main>
<template>
  <article>
    <h2></h2>
    <button class="zoom"><img></button>
    <p></p>
    <details>
      <summary>描き順と出典</summary>
      <p class="sequence"></p>
      <b>資料の記録</b><p class="evidence"></p>
      <b>今回の翻案</b><p class="interpretation"></p>
      <a target="_blank" rel="noopener noreferrer"></a>
    </details>
  </article>
</template>
<dialog aria-label="拡大表示"><img alt="拡大表示"><button>閉じる</button></dialog>
<footer>各作例の技法をPERUSEに翻案。配色と筆触も変えています。画像をクリックすると拡大できます。
<details>
  <summary>作品とコードの利用条件</summary>
  <p>ご自身の素材で描いた独自の作品は商用利用できます。この画面の作例やロゴは MIT ライセンスの対象外です。
  <a download="ASSETS.md" href="data:text/markdown;charset=utf-8;base64,ASSET_TERMS">作例の利用条件を保存</a></p>
  <pre lang="en">MIT_TEXT</pre>
</details>
</footer>

<script>
const data = DATA;
const $ = selector => document.querySelector(selector);
const slider = $('input[type=range]');
const play = $('#play');
const dialog = $('dialog');
const modes = document.querySelectorAll('[data-mode]');
let mode = 'full';
let timer;

function stop() {
  clearInterval(timer);
  timer = null;
  play.textContent = '自動再生';
}

const cards = data.map(([key, name, url, source, evidence, interpretation, steps, full, crop, frames], i) => {
  const label = document.createElement('label');
  const check = document.createElement('input');
  check.type = 'checkbox';
  check.checked = true;
  label.append(check, name);
  $('nav').insertBefore(label, $('#all'));

  const article = $('template').content.firstElementChild.cloneNode(true);
  const find = selector => article.querySelector(selector);
  const image = find('img');
  const names = [...steps.split(' '), 'タイトル'];
  image.alt = name;
  find('h2').textContent = String(i + 1).padStart(2, '0') + '　' + name;
  find('.sequence').textContent = names.join(' → ');
  find('.evidence').textContent = evidence;
  find('.interpretation').textContent = interpretation;
  find('a').textContent = source;
  find('a').href = url;
  find('.zoom').setAttribute('aria-label', name + 'を拡大');
  find('.zoom').onclick = () => {
    stop();
    $('dialog img').src = image.src;
    dialog.showModal();
  };
  $('main').append(article);
  return {article, check, image, names, caption: find('p'), full, crop, frames};
});

slider.max = Math.max(...cards.map(card => card.frames.length - 1));
dialog.onclick = () => dialog.close();

function render() {
  const process = mode === 'steps';
  slider.hidden = play.hidden = $('#note').hidden = !process;
  $('#empty').hidden = cards.some(card => card.check.checked);
  play.disabled = !$('#empty').hidden;
  modes.forEach(button => button.setAttribute('aria-pressed', button.dataset.mode === mode));
  cards.forEach(card => {
    card.article.hidden = !card.check.checked;
    if (card.article.hidden) return;
    const j = Math.round(slider.value * (card.frames.length - 1) / slider.max);
    card.image.src = process ? card.frames[j] : card[mode];
    card.caption.textContent = process ? (j + 1) + ' / ' + card.frames.length + '　' + card.names[j] : '';
  });
}

modes.forEach(button => button.onclick = () => {
  stop();
  mode = button.dataset.mode;
  render();
});
$('nav').onchange = slider.oninput = () => { stop(); render(); };
for (const button of [$('#all'), $('#none')]) {
  button.onclick = () => {
    stop();
    cards.forEach(card => card.check.checked = button.id === 'all');
    render();
  };
}
play.onclick = () => {
  if (timer) return stop();
  slider.value = 0;
  render();
  play.textContent = '停止';
  timer = setInterval(() => {
    slider.stepUp();
    render();
    if (slider.value === slider.max) stop();
  }, 920);
};
render();
</script>
</html>
"""


def main():
    parser = argparse.ArgumentParser(
        description="描画済みの作例をひとつの HTML で比較します。"
    )
    parser.add_argument("root", nargs="?", type=Path, default=Path("renders"))
    args = parser.parse_args()
    try:
        data = collect(args.root)
        count = "1 STUDY" if len(data) == 1 else f"{len(data)} STUDIES"
        # Never let a source label end the inline script element.
        payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
        notices = notice_files()
        page = (
            TEMPLATE.replace("STUDY_COUNT", count)
            .replace("const data = DATA;", "const data = " + payload + ";")
            .replace(
                "MIT_TEXT",
                html.escape(notices["LICENSE"].read_text(encoding="utf-8")),
                1,
            )
            .replace(
                "ASSET_TERMS",
                base64.b64encode(notices["ASSETS.md"].read_bytes()).decode("ascii"),
                1,
            )
        )
        path = args.root / "index.html"
        with TemporaryDirectory(dir=args.root) as tmp:
            output = Path(tmp) / path.name
            output.write_text(page, encoding="utf-8")
            output.replace(path)
        print(path.resolve())
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

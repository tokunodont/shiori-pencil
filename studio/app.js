const $ = id => document.getElementById(id)
const el = (tag, text, className) => {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  if (className) node.className = className
  return node
}
const image = (src, alt = '') => Object.assign(new Image(), { src, alt })
const artistNotes = {
  monet: '細かな筆触と反射光', vangogh: 'うねる線と厚塗り', cezanne: '鉛筆と淡い色面',
  turner: '水彩のにじみ', hopper: '光と影の色面', rembrandt: '褐色の地と金の光',
  leonardo: '陰影とぼかし', hokusai: '主版と重ね摺り', sesshu: '淡墨と濃墨',
  schiele: '素描と部分着彩', seurat: '色の点描', matisse: '切り紙と色の配置',
  degas: '版とパステル', klee: '転写線と水彩', vermeer: '滑らかな彩色と光点',
  munch: '木目と色の版',
}
let config, meta, title, keys, files = {}
let busy = false, compare = false, zoom = false, timer, frame = 1
const active = () => keys.at(-1)
const ready = key => files[title]?.[key]
const sampleTitle = key => config.tracks[config.orders.indexOf(key)]
const url = (key, name) => '/image/' + title + '/' + key + '/' + name
const preview = key => '/previews/' + key + '.webp'
const steps = key => [...config.plans[key], 'lettering', 'preview']
const labels = key => [...meta[key][6].split(' '), '作品名', '完成']
const index = key => Math.round(frame * (steps(key).length - 1))
const short = i => String(i).padStart(2, '0')

async function read(path) {
  const res = await fetch(path)
  if (!res.ok) throw Error(path)
  return res.json()
}

function message(text, error = false) {
  $('status').textContent = text
  $('status').classList.toggle('error', error)
}

function show(...nodes) {
  $('body').replaceChildren(...nodes)
  $('dialog').showModal()
}

$('dialog').onclose = () => $('body').replaceChildren()
$('dialog').onclick = event => {
  if (event.target === $('dialog')) $('dialog').close()
}

function stop() {
  clearInterval(timer)
  timer = null
  $('play').textContent = '▶'
  $('play').setAttribute('aria-label', '工程を再生')
}

function select(selection) {
  stop()
  keys = selection
  zoom = compare = false
  frame = 1
  controls()
  draw()
  hint()
}

function hint() {
  const k = active()
  if (!k) return message('画家を選んでください。')
  if (compare && !keys.every(ready)) return message('描画すると同じ作品名で比較できます。')
  if (ready(k)) return message('画像を押すと拡大できます。再描画すると画像が更新されます。')
  const lead = config.previews.includes(k) ? '見本「' + sampleTitle(k) + '」　' : ''
  message(lead + '描画すると工程を再生し、画像を保存できます。')
}

function setupList() {
  const list = $('list')
  for (const key of config.orders) {
    const row = el('div', null, 'artist')
    row.dataset.key = key
    const choose = el('button')
    if (config.previews.includes(key)) {
      const thumb = el('span', null, 'thumb')
      thumb.append(image(preview(key)))
      choose.append(thumb)
    }
    const name = el('span', meta[key][1])
    name.append(el('small', artistNotes[key]))
    choose.append(name)
    choose.onclick = () => select([key])
    const check = el('input')
    check.type = 'checkbox'
    check.setAttribute('aria-label', meta[key][1] + 'を複数選択に含める')
    check.onchange = () => select(check.checked ? [...keys, key] : keys.filter(k => k !== key))
    row.append(choose, check)
    list.append(row)
  }
}

function controls() {
  for (const row of $('list').children) {
    const chosen = keys.includes(row.dataset.key)
    const [choose, check] = row.children
    row.classList.toggle('chosen', chosen)
    choose.setAttribute('aria-pressed', chosen)
    check.checked = chosen
    choose.disabled = check.disabled = busy
  }
  $('all').textContent = keys.length === config.orders.length ? '全解除' : '全選択'
  $('all').disabled = $('track').disabled = busy
  $('film').disabled = busy || !config.video
  $('run').disabled = busy || !keys.length
  const count = keys.length > 1 ? keys.length + '枚を' : ''
  $('run').textContent = busy ? '描画中…' : count + (keys.some(ready) ? '再描画する' : '描画する')
  $('compare').disabled = busy || keys.length < 2
  $('compare').textContent = compare ? '単独表示' : '比較'
  $('compare').setAttribute('aria-pressed', compare)
  $('exportBtn').disabled = busy || !keys.some(ready)
}

function picture(key) {
  const fig = el('figure')
  const name = meta[key][1]
  if (ready(key)) {
    const src = url(key, zoom ? 'Window.png' : steps(key)[index(key)] + '.png')
    const enlarge = el('button', null, 'enlarge')
    enlarge.setAttribute('aria-label', name + 'を拡大')
    enlarge.append(image(src, name))
    enlarge.onclick = () => {
      stop()
      show(image(frame === 1 && !zoom ? url(key, title + '.jpg') : src, name))
    }
    fig.append(enlarge)
  } else if (config.previews.includes(key)) {
    fig.append(image(preview(key), name + 'の見本'))
  } else {
    fig.append(el('p', '「描画する」を押して作品を作ります。'))
  }
  if (compare) {
    fig.append(el('figcaption', name + '　' + (ready(key)
      ? zoom ? '窓の部分' : labels(key)[index(key)] : '見本')))
  }
  return fig
}

function draw() {
  const key = active()
  const saved = key && ready(key)
  $('info').disabled = !key
  $('zoom').disabled = $('play').disabled = !saved || (compare && !keys.every(ready)) || busy
  $('zoom').textContent = zoom ? '全体表示' : '窓を拡大'
  $('name').textContent = !key ? '画家を選択' : compare ? keys.length + '作品を比較'
    : meta[key][1] + '　/　' + title
  const canvas = $('canvas')
  canvas.replaceChildren()
  $('timeline').replaceChildren()
  $('step').textContent = $('counter').textContent = ''
  if (!key) return
  canvas.classList.toggle('compare', compare)
  canvas.style.setProperty('--columns', compare ? Math.min(keys.length, 3) : 1)
  canvas.append(...(compare ? keys : [key]).map(picture))
  const stages = steps(key)
  const current = index(key)
  const tags = labels(key)
  $('step').textContent = !saved ? '' : zoom ? '完成画の部分拡大' : tags[current]
  $('counter').textContent = saved ? current + 1 + ' / ' + stages.length : stages.length + ' 工程'
  $('timeline').classList.toggle('outline', !saved)
  stages.forEach((step, i) => {
    if (!saved) {
      const tag = el('span', tags[i])
      tag.prepend(el('small', short(i + 1)))
      $('timeline').append(tag)
      return
    }
    const btn = el('button')
    btn.title = tags[i]
    btn.setAttribute('aria-pressed', current === i)
    btn.append(image(url(key, step + '.png'), tags[i]))
    btn.onclick = () => {
      stop()
      zoom = false
      frame = i / (stages.length - 1)
      draw()
      $('timeline').children[i].focus({preventScroll: true})
    }
    $('timeline').append(btn)
  })
}

$('track').onchange = event => {
  title = event.target.value
  select([config.orders[config.tracks.indexOf(title)]])
  $('list').querySelector('.chosen').scrollIntoView({block: 'nearest'})
}
$('all').onclick = () => select(keys.length === config.orders.length ? [] : [...config.orders])
$('zoom').onclick = () => { stop(); frame = 1; zoom = !zoom; draw() }
$('compare').onclick = () => {
  stop()
  zoom = false
  compare = !compare
  controls()
  draw()
  hint()
}
$('play').onclick = () => {
  if (timer) return stop()
  zoom = false
  frame = 0
  draw()
  $('play').textContent = 'Ⅱ'
  $('play').setAttribute('aria-label', '工程を一時停止')
  const count = Math.max(...(compare ? keys : [active()]).map(k => steps(k).length)) - 1
  let i = 0
  timer = setInterval(() => {
    frame = ++i / count
    draw()
    if (i >= count) stop()
  }, 900)
}
$('info').onclick = () => {
  const [, name, href, source, history, approach, stages] = meta[active()]
  const link = el('a', source + ' ↗')
  if (href.startsWith('https://')) {
    Object.assign(link, {href, target: '_blank', rel: 'noopener noreferrer'})
  }
  show(el('h2', name), el('p', stages.split(' ').join(' → ')),
    el('h3', '資料からわかること'), el('p', history),
    el('h3', 'この作品でのアレンジ'), el('p', approach), link)
}
const termsText = () => $('termsText').content.cloneNode(true)
$('terms').onclick = () => show(el('h2', '作品とコードの利用条件'), termsText())
$('exportBtn').onclick = () => {
  const cards = keys.filter(ready).map(k => {
    const card = el('div', null, 'formats')
    card.append(el('h3', meta[k][1]))
    const movie = ready(k) === 2
    for (const file of [title + '.png', title + '.jpg', ...(movie ? ['Peruse.mp4'] : [])]) {
      const link = el('a', file.split('.')[1].toUpperCase() + ' ↓')
      link.href = '/download/' + title + '/' + k + '/' + file
      card.append(link)
    }
    if (movie) {
      card.append(el('small', '前回録画した動画です。録画なしで再描画しても動画は残ります。'))
      const video = el('video')
      video.controls = true
      video.preload = 'metadata'
      video.src = url(k, 'Peruse.mp4')
      card.append(video)
    }
    return card
  })
  const terms = el('details')
  terms.append(el('summary', 'Studio の作例は MIT ライセンスの対象外です。利用条件を見る'), termsText())
  show(el('h2', title + '　書き出し'), el('p', '画像は 2560 × 2560 px。MP4 は録画した作品のみです。'), terms, ...cards)
}

function disconnected() {
  busy = false
  stop()
  if (config) controls()
  message('接続が切れました。ターミナルで Studio を起動し、表示された URL を開いてください。', true)
}

async function poll(rendering = false) {
  try {
    const status = await read('/status')
    files = status.files
    busy = status.busy
    if (busy) {
      message(status.progress)
      controls()
      if (!$('canvas').children.length) draw()
      setTimeout(() => poll(true), 1000)
      return
    }
    compare = keys.length > 1 && keys.every(ready)
    controls()
    draw()
    if (status.error) message(status.error, true)
    else if (rendering && keys.every(ready)) message('描画が完了しました。「書き出し」から保存できます。')
    else hint()
  } catch {
    disconnected()
  }
}

$('run').onclick = async () => {
  if (busy || !keys.length) return
  stop()
  zoom = false
  frame = 1
  busy = true
  controls()
  draw()
  message('描画を準備中…')
  try {
    const res = await fetch('/render', {
      method: 'POST',
      headers: {'X-Studio': config.token, 'Content-Type': 'application/json'},
      body: JSON.stringify([title, keys, $('film').checked]),
    })
    if (!res.ok && res.status !== 409) {
      busy = false
      controls()
      draw()
      message(res.status === 422 ? (await res.json()).error : 'ページを再読み込みして、もう一度お試しください。', true)
      return
    }
    await poll(true)
  } catch {
    disconnected()
  }
}

try {
  config = await read('/config')
  meta = Object.fromEntries(config.artists.map(row => [row[0], row]))
  title = config.tracks[0]
  keys = [config.orders[0]]
  config.tracks.forEach((t, i) => $('track').add(new Option(short(i + 1) + '　' + t, t)))
  if (!config.video) $('videoHint').textContent = '録画には FFmpeg が必要です。README の動画の設定をご覧ください。'
  setupList()
  await poll()
} catch {
  disconnected()
}

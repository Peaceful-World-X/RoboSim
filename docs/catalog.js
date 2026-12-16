const $ = id => document.getElementById(id)
const node = (tag, text, className) => {
  const element = document.createElement(tag)
  if (text != null) element.textContent = text
  if (className) element.className = className
  return element
}

const language = {current: "en"}
try { if (localStorage.getItem("robosim.lang") === "zh") language.current = "zh" } catch {}
const requestedLanguage = new URLSearchParams(location.search).get("lang")
if (["en", "zh"].includes(requestedLanguage)) language.current = requestedLanguage
const tr = (en, zh) => language.current === "zh" ? zh : en
const names = {
  Generalization: "泛化", Precision: "精度", Memory: "记忆", "Long-Horizon": "长程", Open: "开放",
  Visual: "视觉", Relational: "关系", Procedural: "过程推理", Untagged: "无属性标注",
  "Atomic Tasks": "原子任务", "Beverage Preparation": "饮品制作", "Cleaning and Sanitizing": "清洁消毒",
  Cooking: "烹饪", "Food Preparation": "食材准备", "Organizing and Storage": "整理收纳", Serving: "摆盘上菜",
  "Pick and Place": "抓取与放置", "Sorting and Stacking": "排序与堆叠",
  "Bimanual Cooperation": "双臂协作", "Tool Use and Interaction": "工具使用与交互操作",
  "Bimanual Tasks": "双臂任务", "Mobile Long-Horizon": "移动长程任务", "Mobile Pick-and-Place": "移动抓取放置",
  "Dexterous & Precise": "灵巧精细操作", "S1 · Instruction Following & Robustness": "第一季 · 指令跟随与鲁棒性",
  "S1 · Spatial Reasoning": "第一季 · 空间推理", "S1 · General Manipulation": "第一季 · 通用操作",
  "S2 · Dexterous Manipulation": "第二季 · 灵巧操作", "S2 · Precision Manipulation": "第二季 · 精密操作",
  "S2 · Whole-Body Coordination": "第二季 · 全身协调", "S2 · Cross-Embodiment Transfer": "第二季 · 跨机型迁移",
  Training: "训练集", "Held-out evaluation": "留出评测", standard: "标准任务", random: "随机变体"
}
const groupOrder = {
  twin: ["Pick and Place", "Sorting and Stacking", "Bimanual Cooperation", "Tool Use and Interaction"],
  dojo: ["Generalization","Precision","Memory","Long-Horizon","Open"],
  liberopro: ["LIBERO-Spatial","LIBERO-Object","LIBERO-Goal","LIBERO-10"],
  libero: ["LIBERO-Spatial","LIBERO-Object","LIBERO-Goal","LIBERO-100"],
  casa: ["Atomic Tasks","Beverage Preparation","Cleaning and Sanitizing","Cooking","Food Preparation","Organizing and Storage","Serving"],
  lab: ["Visual","Relational","Procedural","Untagged"]
}
const clipNames = {
  world: ["World view","全局视角"], overlook: ["Overhead view","高位主视角"], training: ["Training demo","训练示范"],
  success: ["Successful demo","成功演示"], replay: ["Model replay","模型回放"],
  demo: ["Task demo","任务演示"], frame: ["Initial frame","初始画面"]
}
const groupName = k => tr(k === "standard" ? "Standard" : k === "random" ? "Random" : k, names[k] || k)
const title = t => tr(t.name, t.nameZh || t.name)
const pressed = (el, active) => el.setAttribute("aria-pressed", String(active))
function pickButton(text, active, action) {
  const b = node("button", text)
  b.type = "button"
  pressed(b, active)
  b.addEventListener("click", action)
  return b
}

let platforms = [], platform, group = "", filter = "", selected, mediaKind = ""
let preferredWorldModel = ""
const entryCount = () => platforms.reduce((n,p) => n + p.tasks.length, 0)

function labels() {
  document.documentElement.lang = tr("en","zh-CN")
  const strings = {
    heading: ["Dataset browser","数据集预览"], platformTitle: ["Platforms","仿真平台"],
    platformLabel: ["Platforms","平台"], taskLabel: ["Tasks","任务"], starLabel: ["GitHub stars","GitHub 收藏数"],
    catTitle: ["Categories","任务类别"], tasksTitle: ["Tasks","具体任务"], previewTitle: ["Task preview","任务预览"]
  }
  for (const [id, pair] of Object.entries(strings)) $(id).textContent = tr(...pair)
  $("search").placeholder = tr("Search task name or ID","搜索中英文任务名或 ID")
  $("search").setAttribute("aria-label", $("search").placeholder)
  $("star").title = tr("Open RoboSim on GitHub to star it","在 GitHub 打开 RoboSim 并加星")
  $("visits").title = tr("Page views for RoboSim","RoboSim 页面访问次数")
  $("visitBadge").alt = tr("Visits unavailable","访问量暂不可用")
  $("platformCount").textContent = platforms.length
  $("taskCount").textContent = entryCount()
  for (const key of ["en","zh"]) pressed($(key),language.current === key)
}

function showPlatforms() {
  $("platforms").replaceChildren(...platforms.map(p => {
    const b = pickButton(null, p === platform, () => {
      platform = p
      group = filter = ""
      selected = undefined
      $("search").value = ""
      redraw()
    })
    b.dataset.platform = p.key
    const date = node("time", p.date)
    date.dateTime = "20"+p.date.slice(0,2)+"-"+p.date.slice(2)
    date.title = date.dateTime
    b.append(date,node("span",p.name))
    return b
  }))
}

function showFilter() {
  const bySplit = platform.key === "liberopro"
  const byVariant = platform.key === "dojo"
  const el = $("filter")
  el.hidden = !(byVariant || bySplit)
  if (el.hidden) return
  const options = bySplit ? ["Training","Held-out evaluation"] : ["standard","random"]
  const label = bySplit ? tr("All splits","全部划分") : tr("All configurations","全部配置")
  el.setAttribute("aria-label", bySplit ? tr("Dataset split","数据划分") : tr("Configuration","配置类型"))
  el.replaceChildren(new Option(label,""), ...options.map(o => new Option(groupName(o),o)))
  el.value = filter
}

function renderList() {
  const query = $("search").value.trim().toLowerCase()
  const matches = platform.tasks.filter(t =>
    (!filter || t.split === filter || t.variant === filter) &&
    [t.id, t.id.replaceAll("_"," "), t.name, t.nameZh].some(s => s?.toLowerCase().includes(query))
  )
  const groups = new Set([...groupOrder[platform.key] || [], ...platform.tasks.flatMap(t => t.categories)])
  $("cats").replaceChildren(...["",...groups].map(name => {
    const n = name ? matches.filter(t => t.categories.includes(name)).length : matches.length
    const b = pickButton(name ? groupName(name) : tr("All tasks","全部任务"), name === group, () => {
      group = name
      $("tasks").scrollTop = 0
      renderList()
    })
    b.append(node("span",n,"total"))
    return b
  }))
  const rows = group ? matches.filter(t => t.categories.includes(group)) : matches
  $("count").textContent = rows.length
  if (!rows.includes(selected)) {
    selected = rows[0]
    mediaKind = ""
  }
  const fragment = document.createDocumentFragment()
  for (const t of rows) {
    const b = pickButton(null,t === selected,() => {
      if (t === selected) return
      selected = t
      mediaKind = ""
      for (const button of $("tasks").querySelectorAll("[aria-pressed=true]")) pressed(button,false)
      pressed(b,true)
      renderPreview()
    })
    b.className = "task"
    b.dataset.task = t.id
    const thumb = node("img")
    thumb.alt = ""
    thumb.loading = "lazy"
    thumb.decoding = "async"
    thumb.src = t.worldViews?.[0]?.poster || t.poster || t.image
    b.append(thumb, node("span",title(t)))
    if (t.clips.length || t.worldViews?.length) {
      const glyph = node("span","▷","play-glyph")
      glyph.setAttribute("aria-hidden","true")
      b.append(glyph)
    }
    fragment.append(b)
  }
  if (!rows.length) fragment.append(node("p",tr("No matching tasks","没有匹配的任务"),"empty"))
  $("tasks").replaceChildren(fragment)
  renderPreview()
}

function renderPreview() {
  const detail = $("detail")
  const old = detail.querySelector("video")
  if (old) {old.pause(); old.removeAttribute("src"); old.load()}
  detail.replaceChildren()
  const t = selected
  if (!t) return
  const frameLabel = t.split === "Held-out evaluation" || platform.key === "dojo" ? clipNames.frame : ["Dataset frame","数据集画面"]
  const frame = ["frame", t.image]
  const choices = [...t.clips, frame]
  const worldViews = t.worldViews || []
  const world = worldViews.find(view => view.code === preferredWorldModel) || worldViews[0]
  if (world) choices.unshift(["world", world.video])
  const current = choices.find(([k]) => k === mediaKind) ||
    (t.split === "Held-out evaluation" ? frame : choices[0])
  mediaKind = current[0]
  const figure = node("figure")
  if (mediaKind === "frame") {
    const img = node("img")
    img.src = current[1]
    img.alt = title(t)
    figure.append(img)
  } else {
    const video = node("video")
    video.src = current[1]
    video.poster = mediaKind === "world" ? world.poster : t.poster || t.image
    video.setAttribute("aria-label",title(t))
    video.controls = video.muted = video.playsInline = video.autoplay = video.loop = true
    video.addEventListener("error",() => {
      if (!video.isConnected) return
      mediaKind = "frame"
      renderPreview()
      $("detail").prepend(node("p",tr("Video unavailable. Showing the dataset frame.","视频暂不可用，已显示数据集画面。"),"empty"))
    },{once:true})
    figure.append(video)
  }
  const controls = node("div",null,"media-controls")
  for (const [kind] of choices) {
    const b = pickButton(tr(...(kind === "frame" ? frameLabel : clipNames[kind])), kind === mediaKind, () => {
      if (kind !== mediaKind) {mediaKind = kind; renderPreview()}
    })
    b.dataset.kind = kind
    controls.append(b)
  }
  if (mediaKind === "world") {
    const label = node("label",tr("Robot","机型"),"world-model")
    const select = node("select")
    for (const view of worldViews) select.add(new Option(view.model, view.code))
    select.value = world.code
    select.onchange = () => {
      preferredWorldModel = select.value
      renderPreview()
      $("worldModel").focus()
    }
    select.id = "worldModel"
    label.append(select)
    controls.append(label)
  }
  const meta = node("dl")
  function field(label,value) {
    const pair = node("div")
    pair.append(node("dt",label),node("dd",value))
    meta.append(pair)
  }
  field(tr("Category","任务类别"),t.categories.map(groupName).join(" / "))
  field(tr("Robot","机型"),mediaKind === "world" ? world.model : t.robot)
  if (mediaKind === "world") field(tr("Camera","相机"),world.camera)
  if (t.split) field(tr("Dataset split","数据划分"),groupName(t.split))
  if (t.variant) field(tr("Configuration","配置类型"),groupName(t.variant))
  if (t.layouts != null) field(tr("Layouts","布局数量"),t.layouts)
  detail.append(figure,controls,node("h3",title(t)),node("p",t.id,"id"),meta)
}

function redraw() {
  labels()
  showPlatforms()
  showFilter()
  $("tasks").scrollTop = 0
  renderList()
}

async function loadStars() {
  const count = $("starCount")
  try {
    const response = await fetch("https://api.github.com/repos/Peaceful-World-X/RoboSim")
    if (!response.ok) return
    const {stargazers_count: stars} = await response.json()
    if (Number.isInteger(stars) && stars >= 0) {
      count.textContent = String(stars)
      count.hidden = false
    }
  } catch {
    // The repository link remains usable if GitHub is unavailable.
  }
}
loadStars()

async function start() {
  const response = await fetch("./catalog.json?v=2")
  if (!response.ok) throw Error("Catalog HTTP "+response.status)
  platforms = await response.json()
  platform = platforms.find(p => p.key === "dojo") || platforms[0]
  $("search").oninput = () => {$("tasks").scrollTop = 0; renderList()}
  $("filter").onchange = e => {filter = e.target.value; $("tasks").scrollTop = 0; renderList()}
  for (const key of ["en","zh"]) $(key).onclick = () => {
    if (language.current === key) return
    language.current = key
    const url = new URL(location.href)
    if (url.searchParams.has("lang")) {
      url.searchParams.set("lang", key)
      history.replaceState(null, "", url)
    }
    try {localStorage.setItem("robosim.lang",key)} catch {}
    redraw()
  }
  redraw()
  $("status").hidden = true
}
start().catch(error => {
  $("status").textContent = tr("Could not load the catalog. Refresh to retry.","目录加载失败，请刷新重试。")
  console.error(error)
})

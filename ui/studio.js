import {
  createIcons,
  Play,
  Settings,
  Youtube,
  LayoutGrid,
  ListVideo,
  CalendarClock,
  ChartNoAxesCombined,
  Sparkles,
  WandSparkles,
  ChevronDown,
  Mic,
  MicOff,
  Lock,
  Smartphone,
  Clapperboard,
  SlidersHorizontal,
  Search,
  CircleCheck,
  Clock,
  Film,
  CalendarDays,
  FolderOpen,
  X,
  Check,
  Video,
  RotateCw,
  ArrowLeft,
  ArrowRight,
  Copy,
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
  RefreshCw,
  Send,
  ExternalLink,
  Download,
  Save,
  Link2,
  Unlink,
  Eye,
  Globe,
  CircleAlert,
  Timer,
  CirclePlay,
  Monitor,
  Files,
} from "lucide";
const icons = {
  Play,
  Settings,
  Youtube,
  LayoutGrid,
  ListVideo,
  CalendarClock,
  ChartNoAxesCombined,
  Sparkles,
  WandSparkles,
  ChevronDown,
  Mic,
  MicOff,
  Lock,
  Smartphone,
  Clapperboard,
  SlidersHorizontal,
  Search,
  CircleCheck,
  Clock,
  Film,
  CalendarDays,
  FolderOpen,
  X,
  Check,
  Video,
  RotateCw,
  ArrowLeft,
  ArrowRight,
  Copy,
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
  RefreshCw,
  Send,
  ExternalLink,
  Download,
  Save,
  Link2,
  Unlink,
  Eye,
  Globe,
  CircleAlert,
  Timer,
  CirclePlay,
  Monitor,
  Files,
};
const $ = (s) => document.querySelector(s);
const main = $("#main"),
  modal = $("#modal");
const pages = {
  studio: ["layout-grid", "สตูดิโอ"],
  queue: ["list-video", "คิวการสร้าง"],
  publish: ["calendar-clock", "รอเผยแพร่"],
  channel: ["chart-no-axes-combined", "แดชบอร์ดช่อง"],
};
const states = {
  draft: ["แบบร่าง", "gray"],
  queued: ["เข้าคิว", "yellow"],
  rendering: ["กำลังสร้าง", ""],
  ready: ["รอเผยแพร่", ""],
  scheduled: ["ตั้งเวลาแล้ว", "yellow"],
  upload_queue: ["รออัปโหลด", "yellow"],
  uploading: ["กำลังอัปโหลด", ""],
  uploaded: ["อัปโหลดแล้ว", "green"],
  cancelled: ["ยกเลิกแล้ว", "gray"],
  error: ["พบปัญหา", "red"],
  unknown: ["ตรวจสอบการอัปโหลด", "red"],
};
const privacy = {
  private: "Private",
  unlisted: "Unlisted",
  scheduled: "ตั้งเวลาเผยแพร่",
  public: "Public",
  unknown: "ตรวจสอบใน YouTube",
};
const immediatePrivacy = {
  private: "Private · ส่วนตัว",
  unlisted: "Unlisted · ผู้ที่มีลิงก์",
  public: "Public · สาธารณะ",
};
const active = ["queued", "rendering", "uploading", "upload_queue"];
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const icon = (name) => `<i data-lucide="${name}"></i>`;
const paint = () => createIcons({ icons });
const button = (action, text, name, style = "btn", extra = "") =>
  `<button type="button" class="${style}" data-action="${action}" ${extra}>${name ? icon(name) : ""}${esc(text)}</button>`;
const tiny = (act, title, name) =>
  button(act, "", name, "icon", `aria-label="${title}" title="${title}"`);
const opts = (options, value) =>
  Object.entries(options)
    .map(
      ([k, v]) =>
        `<option value="${esc(k)}" ${String(k) === String(value) ? "selected" : ""}>${esc(v)}</option>`,
    )
    .join("");
const menu = (label, key, values, value, extra = "") =>
  `<label>${label}<select name="${key}" ${extra}>${opts(Array.isArray(values) ? Object.fromEntries(values.map((x) => [x, x])) : values, value)}</select></label>`;
const field = (label, key, value, extra = "", kind = "text") =>
  `<label>${label}<input type="${kind}" name="${key}" value="${esc(value)}" ${extra}></label>`;
const area = (label, key, value, rows = 3) =>
  `<label>${label}<textarea name="${key}" rows="${rows}">${esc(value)}</textarea></label>`;
const check = (label, key, value) =>
  `<label class="check"><input type="checkbox" name="${key}" ${value ? "checked" : ""}>${label}</label>`;
const when = (t) =>
  new Date(t * 1000).toLocaleString("th-TH", {
    dateStyle: "medium",
    timeStyle: "short",
  });
const badge = (state) =>
  `<span class="badge ${states[state][1]}">${icon(state === "uploaded" ? "circle-check" : state === "error" ? "circle-alert" : "clock")}${states[state][0]}</span>`;
let data,
  options,
  draft,
  edit,
  toastTimer,
  page,
  filter = "",
  search = "",
  busy = false,
  lastState = "";
let channelRows = [],
  nextPage = null,
  channelInfo = null,
  channelBusy = false;

async function api(path, body) {
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Studio": "1" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const value = await res.json();
  if (!res.ok) throw Error(value.error || "เกิดข้อผิดพลาด");
  return value;
}
function toast(message) {
  const elem = $("#toast");
  elem.textContent = message;
  elem.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (elem.hidden = true), 5200);
}
function popup(title, html, accept, callback) {
  modal.innerHTML = `<div class="row between mb-5"><h2>${esc(title)}</h2>${tiny("close", "ปิด", "x")}</div>
 <form class="space-y-4">${html}${accept ? `<div class="row justify-end pt-2">${button("close", "ยกเลิก")}<button class="primary" type="submit">${accept}</button></div>` : ""}</form>`;
  const form = modal.querySelector("form");
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (!callback) return;
    const submit = form.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await callback(read(form));
      modal.close();
    } catch (err) {
      form.querySelector(".danger")?.remove();
      form.insertAdjacentHTML(
        "beforeend",
        `<p class="danger">${esc(err.message)}</p>`,
      );
    } finally {
      submit.disabled = false;
    }
  };
  modal.showModal();
  paint();
}
modal.onclose = () => modal.replaceChildren();
function read(form) {
  const values = Object.fromEntries(new FormData(form));
  form
    .querySelectorAll("input[type=checkbox]")
    .forEach((c) => (values[c.name] = c.checked));
  for (const k of ["count", "duration", "seed"])
    if (k in values) values[k] = Number(values[k]);
  return values;
}
function nav() {
  $("#nav").innerHTML = Object.entries(pages)
    .map(
      ([k, [i, t]]) =>
        `<a href="#${k}" class="${page === k || (page === "edit" && k === "studio") ? "active" : ""}">${icon(i)}${t}</a>`,
    )
    .join("");
  $("#connect").innerHTML =
    icon("youtube") +
    (data.auth.pending
      ? "รอ Google…"
      : data.connected
        ? "เชื่อมต่อแล้ว"
        : "เชื่อมต่อช่อง");
  $("#connect").disabled = data.auth.pending;
  paint();
}
function composer() {
  const chip = (action, text, i) =>
    `<button class="pill" data-action="${action}">${icon(i)}${esc(text)}${icon("chevron-down")}</button>`;
  return `<div class="hero">
 <img class="camera" src="/static/camera.png" alt="">
 <div class="hero-inner">
 <h1 class="row">สร้างวิดีโอจากไอเดีย ${icon("sparkles")}</h1>
 <p>เล่าไอเดียของคุณ แล้วให้ AI ช่วยเขียนพรอมป์ต์ให้ทุกซีน</p>
 <div class="composer">
 <textarea id="idea" aria-label="ไอเดียวิดีโอ" maxlength="10000" placeholder="เช่น แมวส้มเปิดร้านกาแฟเล็ก ๆ ในป่ามหัศจรรย์...">${esc(draft.idea)}</textarea>
 <div class="actionbar">
 ${chip("advanced", draft.count + " ซีน", "clapperboard")}
 ${chip("advanced", draft.ratio || "อัตโนมัติ", draft.ratio === "9:16" ? "smartphone" : "monitor")}
 ${chip("voice", draft.voice ? "มีเสียงพากย์" : "ไม่พากย์", draft.voice ? "mic" : "mic-off")}
 ${chip("privacy", draft.privacy === "scheduled" ? "ตั้งเวลา" : privacy[draft.privacy], draft.privacy === "scheduled" ? "calendar-clock" : draft.privacy === "private" ? "lock" : "link-2")}
 ${tiny("advanced", "ตั้งค่าการสร้าง", "sliders-horizontal")}
 ${button("plan", busy ? "กำลังเขียน…" : "สร้างพรอมป์ต์", "wand-sparkles", "primary", busy ? "disabled" : "")}
 </div></div>
 ${draft.privacy === "scheduled" ? `<div class="mt-2">เผยแพร่สาธารณะ ${when(draft.publish_at)}</div>` : ""}
 </div></div>`;
}
function shot(s, i, p) {
  return `<button class="shot" data-action="scene" data-index="${i}" data-id="${p.id}">
 <div class="art">${s.thumb ? `<img src="${esc(s.thumb)}" alt="">` : icon("film")}
 <span class="num">ซีน ${i + 1}</span><span class="time">0:${String(s.duration).padStart(2, "0")}</span>
 <span class="play">${icon("play")}</span></div><span class="caption">${esc(s.title || "ซีน " + (i + 1))}</span></button>`;
}
function card(p) {
  const duration = p.scenes.reduce((n, s) => n + s.duration, 0);
  const status = p.state;
  const canCancel = [
    "queued",
    "rendering",
    "upload_queue",
    "uploading",
    "scheduled",
    "ready",
  ].includes(status);
  const done = p.scenes.filter((s) => s.file).length;
  return `<article class="card" data-id="${p.id}">
 <div class="row between">
 <div><div class="row"><h3>${esc(p.title)}</h3>${badge(status)}</div>
 <div class="row meta"><span>${icon("clapperboard")}${p.scenes.length} ซีน</span><span>${icon("clock")}${duration} วินาที</span><span>${icon("smartphone")}${esc(p.ratio || "Auto")}</span>
 <span>${icon("calendar-days")}${p.publish_at && p.privacy === "scheduled" ? "เผยแพร่ " + when(p.publish_at) : when(p.updated)}</span>
 ${status === "rendering" ? `<span>${done}/${p.scenes.length} ซีน</span>` : ""}
 ${p.auto_upload && ["queued", "rendering"].includes(status) ? `<span>${icon("send")}สร้างเสร็จแล้วอัปโหลด ${privacy[p.privacy]}</span>` : ""}</div></div>
 <div class="row">
 ${canCancel ? button("cancel", "ยกเลิก", null, "btn danger") : ""}
 ${p.final ? button("preview", "ดูวิดีโอ", "circle-play") : ""}
 ${p.final && ["ready", "scheduled"].includes(status) ? button("upload-now", "อัปโหลดตอนนี้", "send", "primary") : ""}
 ${status === "uploaded" || status === "unknown" ? button("copy", "ทำสำเนาเพื่อแก้ไข", "copy", "btn soft") : !active.includes(status) ? button("open", "เปิดโปรเจกต์", "folder-open", "btn soft") : ""}
 ${p.youtube ? `<a class="icon" title="เปิด YouTube Studio" target="_blank" rel="noopener" href="https://studio.youtube.com/video/${encodeURIComponent(p.youtube)}/edit">${icon("external-link")}</a>` : ""}
 </div></div>
 ${p.note ? `<p class="note">${esc(p.note)}</p>` : ""}
 <div class="shots">${p.scenes
   .slice(0, 4)
   .map((s, i) => shot(s, i, p))
   .join("")}</div>
 ${p.scenes.length > 4 ? button("all-scenes", "ดูทั้งหมด " + p.scenes.length + " ซีน", "files", "btn mt-4") : ""}
 </article>`;
}
function visible(p) {
  if (
    page === "queue" &&
    !["queued", "rendering", "error", "cancelled"].includes(p.state)
  )
    return false;
  if (
    page === "publish" &&
    ![
      "ready",
      "scheduled",
      "upload_queue",
      "uploading",
      "error",
      "unknown",
    ].includes(p.state)
  )
    return false;
  return (
    (!filter || p.state === filter) &&
    [p.title, p.idea].some((t) =>
      t.toLowerCase().includes(search.toLowerCase()),
    )
  );
}
function list() {
  const rows = data.projects.filter(visible);
  $("#list").innerHTML =
    rows.map(card).join("") ||
    `<div class="empty">${icon("film")}${search || filter ? "ไม่พบโปรเจกต์ที่ตรงกัน" : page === "queue" ? "ยังไม่มีงานในคิว" : page === "publish" ? "ยังไม่มีวิดีโอรอเผยแพร่" : "เริ่มโปรเจกต์แรกด้วยไอเดียด้านบน"}</div>`;
  paint();
}
function render() {
  nav();
  if (page === "edit") {
    editor();
    return;
  }
  if (page === "channel") {
    channel();
    return;
  }
  main.innerHTML = `${page === "studio" ? composer() : ""}
 <div class="row between section" style="${page === "studio" ? "" : "margin-top:0"}">
 <h2>${page === "studio" ? "โปรเจกต์ล่าสุด" : pages[page][1]}</h2>
 <div class="row"><div class="search">${icon("search")}<input id="search" aria-label="ค้นหาโปรเจกต์" placeholder="ค้นหาโปรเจกต์" value="${esc(search)}"></div>
 <select id="filter" class="filter" aria-label="กรองสถานะ">${opts(
   {
     "": "ทุกสถานะ",
     ...Object.fromEntries(
       Object.entries(states)
         .filter(
           ([key]) =>
             page === "studio" || data.projects.some((p) => p.state === key),
         )
         .map(([k, v]) => [k, v[0]]),
     ),
   },
   filter,
 )}</select></div></div><div id="list"></div>`;
  $("#search").oninput = (e) => {
    search = e.target.value;
    list();
  };
  $("#filter").onchange = (e) => {
    filter = e.target.value;
    list();
  };
  if ($("#idea")) $("#idea").oninput = (e) => (draft.idea = e.target.value);
  list();
}
function advanced(p) {
  const models = options.models;
  const fields = (model) => {
    const m = models.video[model];
    const pick = (list, value) => (list.includes(value) ? value : list[0]);
    const durations = m.duration.length ? m.duration : [p.duration];
    return `${menu("ความยาวต่อซีน (วินาที)", "duration", durations, pick(durations, p.duration))}
    ${menu("สัดส่วนภาพ", "ratio", m.ratio.length ? m.ratio : { "": "อัตโนมัติ" }, pick(m.ratio, p.ratio))}
    ${menu("ความละเอียด", "resolution", m.resolution.length ? m.resolution : { "": "อัตโนมัติ" }, pick(m.resolution, p.resolution))}
    ${m.seed ? field("Seed ร่วมทุกซีน", "seed", p.seed, 'min="0" max="2147483647" required', "number") : '<p class="muted">โมเดลนี้ใช้รายละเอียดตัวละครร่วมกันและไม่รองรับ Seed</p>'}
    ${m.reference ? `<div class="wide">${check("ส่งภาพกลางซีนแรกให้ OpenRouter อ้างอิงหน้าตาตัวละคร", "reference", p.reference)}</div>` : ""}
    ${m.first ? `<div class="wide">${check("ใช้เฟรมสุดท้ายเป็นเฟรมแรกของซีนถัดไป", "match_frame", p.match_frame)}</div>` : ""}`;
  };
  popup(
    "ตั้งค่าการสร้าง",
    `<div class="fields">
 <div class="wide">${field("โมเดลเขียนพรอมป์ต์", "text_model", p.text_model, 'list="texts" required')}<datalist id="texts">${opts(
   models.text.reduce((a, t) => {
     a[t] = t;
     return a;
   }, {}),
   "",
 )}</datalist></div>
 <div class="wide">${menu("โมเดลวิดีโอ", "model", Object.keys(models.video), p.model)}</div>
 ${page !== "edit" ? field("จำนวนซีน", "count", p.count, 'min="1" max="30" required', "number") : ""}
 <div id="capabilities" class="contents">${fields(p.model)}</div></div>
 <p class="muted">ใช้รายละเอียดตัวละครชุดเดียวกันทุกซีน เมื่อเปลี่ยนโมเดลหรือ Seed ระบบจะสร้างภาพใหม่ทุกซีน</p>
 ${button("models", "อัปเดตโมเดลจาก OpenRouter", "refresh-cw", "btn")}`,
    "ใช้การตั้งค่า",
    (v) => {
      if (page === "edit" && (v.duration !== p.duration || v.model !== p.model))
        p.scenes.forEach((s) => (s.duration = v.duration));
      Object.assign(p, v);
      if (!models.video[p.model].first) p.match_frame = false;
      if (!models.video[p.model].reference) p.reference = false;
      render();
    },
  );
  $("#capabilities").onchange = (e) => {
    if (e.target.checked) {
      const other = modal.querySelector(
        e.target.name === "reference"
          ? "[name=match_frame]"
          : "[name=reference]",
      );
      if (other) other.checked = false;
    }
  };
  modal.querySelector("[name=model]").onchange = (e) =>
    ($("#capabilities").innerHTML = fields(e.target.value));
}
function voiceMenu(label, key, current) {
  const choices = { ...options.voices };
  if (!Object.hasOwn(choices, current)) choices[current] = "เสียงที่บันทึกไว้เดิม";
  return menu(label, key, choices, current);
}
function voice(p) {
  popup(
    "เสียงพากย์ ElevenLabs",
    `${check("สร้างเสียงพากย์จากพรอมป์ต์ของแต่ละซีน", "voice", p.voice)}
 ${voiceMenu("ชื่อผู้พากย์", "voice_id", p.voice_id)}
 <p class="muted">Eleven v3 ใช้คีย์และเครดิต OpenRouter ร่วมกับการสร้างวิดีโอ</p>
 ${!data.openrouter ? field("OpenRouter API key", "OPENROUTER_API_KEY", "", 'autocomplete="off"', "password") : ""}`,
    "บันทึก",
    async (v) => {
      if (v.OPENROUTER_API_KEY) {
        await api("settings", { OPENROUTER_API_KEY: v.OPENROUTER_API_KEY });
        await sync();
      }
      p.voice = v.voice;
      p.voice_id = v.voice_id;
      render();
    },
  );
}
function publication(p) {
  const d = new Date((p.publish_at || Date.now() / 1000 + 3600) * 1000);
  const local = new Date(d - d.getTimezoneOffset() * 60000).toISOString();
  popup(
    "การเผยแพร่",
    `${menu("การมองเห็น", "privacy", { ...immediatePrivacy, scheduled: "ตั้งเวลาเผยแพร่สาธารณะ" }, p.privacy)}
 <div id="schedule" class="space-y-3">
 <div class="fields">${field("วันที่เผยแพร่", "date", local.slice(0, 10), "", "date")}${field("เวลา", "time", local.slice(11, 16), "", "time")}</div>
 <p class="note">${esc(Intl.DateTimeFormat().resolvedOptions().timeZone)} · Studio เริ่มอัปโหลดแบบสาธารณะเมื่อถึงเวลา กรุณาเปิดโปรแกรมไว้ เวลาแสดงบนช่องขึ้นกับการประมวลผลของ YouTube</p></div>
 <div id="manual" class="muted">ในหน้าแก้ไข เลือกสร้างอย่างเดียวเพื่อตรวจคลิปก่อน หรือสร้างและอัปโหลดทันที</div>
 ${menu("ผู้ชม", "audience", { default: "ตามการตั้งค่าช่อง", yes: "สร้างมาเพื่อเด็ก", no: "ไม่ได้สร้างมาเพื่อเด็ก" }, p.audience)}`,
    "บันทึก",
    (v) => {
      let time = null;
      if (v.privacy === "scheduled") {
        time = Date.parse(v.date + "T" + v.time) / 1000;
        if (!time || time <= Date.now() / 1000)
          throw Error("เลือกวันและเวลาในอนาคต");
      }
      Object.assign(p, {
        publish_at: time,
        privacy: v.privacy,
        audience: v.audience,
      });
      render();
    },
  );
  const select = modal.querySelector("[name=privacy]");
  select.onchange = () => {
    $("#schedule").hidden = select.value !== "scheduled";
    $("#manual").hidden = select.value === "scheduled";
  };
  select.onchange();
}
function settings() {
  popup(
    "ตั้งค่า Studio",
    `<p class="muted">บันทึกในไฟล์ .env ของ Studio ช่องคีย์ที่เว้นว่างจะใช้ค่าเดิม</p>
 ${[
   ["OPENROUTER_API_KEY", "OpenRouter", data.openrouter],
   ["YOUTUBE_API_KEY", "YouTube Data API", data.api_key],
 ]
   .map(([k, n, ok]) =>
     field(
       n + " key",
       k,
       "",
       `placeholder="${ok ? "ตั้งค่าแล้ว" : "ยังไม่มีคีย์"}" autocomplete="off"`,
       "password",
     ),
   )
   .join("")}
 ${field("โมเดลเขียนพรอมป์ต์เริ่มต้น", "OPENROUTER_MODEL", options.defaults.text_model)}
 ${voiceMenu("ผู้พากย์เริ่มต้น · Eleven v3 ผ่าน OpenRouter", "ELEVENLABS_VOICE_ID", options.defaults.voice_id)}
 ${field("Channel ID สำหรับดูข้อมูลสาธารณะด้วย API key", "YOUTUBE_CHANNEL_ID", data.channel_id)}
 ${button("connect", data.connected ? "เปลี่ยนช่อง YouTube" : "เชื่อมต่อ YouTube", "youtube")}`,
    "บันทึก",
    async (v) => {
      await api("settings", v);
      options = await api("options");
      await sync();
      draft.text_model = options.defaults.text_model;
      draft.voice_id = options.defaults.voice_id;
      toast("บันทึกการตั้งค่าแล้ว");
      if (page === "channel") loadChannel();
    },
  );
}
function sceneEditor(s, i) {
  const m = options.models.video[edit.model];
  return `<div class="card scene-edit" data-index="${i}">
 <div><div class="row between mb-3"><b>ซีน ${i + 1}</b>${tiny("remove", "ลบซีน", "trash-2")}</div>
 ${s.file ? `<button class="art w-full" data-action="scene"><img src="${esc(s.thumb)}" alt=""><span class="play">${icon("play")}</span></button>` : `<div class="art">${icon("film")}</div>`}
 <div class="row mt-2">${tiny("up", "เลื่อนขึ้น", "arrow-up")}${tiny("down", "เลื่อนลง", "arrow-down")}</div></div>
 <div class="space-y-3 min-w-0">
 <div class="fields">${field("ชื่อซีน", "title", s.title)}${m.duration.length ? menu("วินาที", "duration", m.duration, s.duration) : field("วินาที", "duration", s.duration, 'min="1" max="120"', "number")}</div>
 ${area("พรอมป์ต์ภาพ", "prompt", s.prompt, 5)}
 ${edit.voice ? area("บทพากย์ · เว้นว่างเพื่อให้ AI เขียนจากพรอมป์ต์", "narration", s.narration, 2) : ""}
 ${s.file ? check("สร้างภาพซีนนี้ใหม่เมื่อกด Generate", "regenerate", s.regenerate) : ""}
 </div></div>`;
}
function editor() {
  const p = edit;
  const original = data.projects.find((x) => x.id === p.id);
  const changed =
    !p.final ||
    [
      "model",
      "ratio",
      "resolution",
      "seed",
      "bible",
      "match_frame",
      "voice",
      "reference",
    ].some((k) => (original[k] ?? false) !== (p[k] ?? false)) ||
    (p.voice && original.voice_id !== p.voice_id) ||
    original.scenes.length !== p.scenes.length ||
    p.scenes.some(
      (s, i) =>
        s.regenerate ||
        ["id", "prompt", "duration", ...(p.voice ? ["narration"] : [])].some(
          (k) => original.scenes[i]?.[k] !== s[k],
        ),
    );
  const scheduled = p.privacy === "scheduled";
  const label = changed
    ? "Generate · เข้าคิวสร้าง"
    : scheduled
      ? "ยืนยันตั้งเวลา"
      : "อัปโหลด " + privacy[p.privacy];
  main.innerHTML = `<div class="row between mb-5"><div class="row">${tiny("back", "กลับหน้าสตูดิโอ", "arrow-left")}<h2>แก้ไขโปรเจกต์</h2>${badge(p.state)}</div>
 ${p.final ? button("preview", "ดูวิดีโอ", "circle-play") : ""}</div>
 ${p.state === "scheduled" ? '<p class="note mb-4">กำหนดเดิมยังทำงานอยู่ กดบันทึกแบบร่างเพื่อพักกำหนดเดิม หรือยืนยันเวลาใหม่</p>' : ""}
 <div class="editor-grid"><div>
 <div class="card space-y-3" id="details">
 ${field("ชื่อวิดีโอบน YouTube", "title", p.title, 'maxlength="100"')}
 ${area("คำอธิบาย", "description", p.description)}
 <details><summary class="cursor-pointer font-semibold">ไอเดียและรายละเอียดตัวละคร</summary>
 <div class="space-y-3 mt-3">${area("ไอเดีย", "idea", p.idea)}${area("รายละเอียดตัวละครร่วมทุกซีน", "bible", p.bible, 5)}
 ${button("replan", "สร้างพรอมป์ต์เป็นโปรเจกต์ใหม่", "wand-sparkles")}</div></details>
 </div>
 <div class="row between mb-4"><h3>สตอรีบอร์ด · ${p.scenes.length} ซีน</h3>${button("add", "เพิ่มซีน", "plus")}</div>
 ${p.scenes.map(sceneEditor).join("")}</div>
 <aside><div class="card space-y-4">
 <h3>ตั้งค่าวิดีโอ</h3><p class="break-words">${esc(p.model)}</p>
 <div class="muted">${esc(p.ratio)} · ${esc(p.resolution)} · ${p.scenes.reduce((n, s) => n + s.duration, 0)} วินาที</div>
 ${button("advanced", "โมเดลและตัวละคร", "sliders-horizontal", "btn w-full")}
 ${button("voice", p.voice ? "พากย์ด้วย ElevenLabs" : "ไม่ใส่เสียงพากย์", p.voice ? "mic" : "mic-off", "btn w-full")}
 ${button("privacy", privacy[p.privacy], scheduled ? "calendar-clock" : "eye", "btn w-full")}
 ${scheduled ? `<div class="note">${when(p.publish_at)} · เปิด Studio ไว้จนถึงเวลา</div>` : ""}
 <p class="muted">ซีนที่เปลี่ยนพรอมป์ต์หรือความยาวจะสร้างใหม่อัตโนมัติ การสร้างวิดีโอและเสียงใช้เครดิตของผู้ให้บริการ</p>
 ${p.note ? `<div class="note">${esc(p.note)}</div>` : ""}
 </div></aside></div>
 <div class="row footer-actions justify-end">${button("save", p.state === "scheduled" ? "บันทึกและพักกำหนดเดิม" : "บันทึก", "save")}
 ${button(changed ? "generate" : "publish", label, changed ? "sparkles" : "send", changed && !scheduled ? "btn soft" : "primary", 'id="submitProject"')}
 ${!scheduled ? `<div id="autoUpload" ${changed ? "" : "hidden"}>${button("generate_upload", "สร้างแล้วอัปโหลดทันที · " + privacy[p.privacy], "send", "primary")}</div>` : ""}</div>`;
  main.oninput = (e) => {
    if (page !== "edit" || !e.target.name) return;
    const target = e.target,
      scene = target.closest("[data-index]");
    const obj = scene ? p.scenes[Number(scene.dataset.index)] : p;
    obj[target.name] =
      target.type === "checkbox"
        ? target.checked
        : target.name === "duration"
          ? Number(target.value)
          : target.value;
    if (
      ["bible", "prompt", "duration", "regenerate", "narration"].includes(
        target.name,
      )
    ) {
      const btn = $("#submitProject");
      btn.dataset.action = "generate";
      btn.innerHTML = icon("sparkles") + "Generate · เข้าคิวสร้าง";
      if ($("#autoUpload")) {
        $("#autoUpload").hidden = false;
        btn.className = "btn soft";
      }
      paint();
    }
  };
  paint();
}
function channel() {
  const stats = channelInfo?.stats;
  const fmt = (n) => Number(n || 0).toLocaleString();
  main.innerHTML = `<div class="row between mb-5"><h2>${esc(channelInfo?.channel || "แดชบอร์ดช่อง YouTube")}</h2>${button("refresh", "รีเฟรช", "refresh-cw", "btn", channelBusy ? "disabled" : "")}</div>
 ${
   stats
     ? `<div class="grid grid-cols-3 gap-3">
 ${[
   ["จำนวนวิดีโอ", stats.videoCount],
   ["ยอดดู", stats.viewCount],
   ["ผู้ติดตาม", stats.subscriberCount],
 ]
   .map(
     ([name, n]) =>
       `<div class="card"><div class="muted">${name}</div><div class="stat">${n == null ? "—" : fmt(n)}</div></div>`,
   )
   .join("")}</div>
 <div class="card"><div class="row between"><h3>วิดีโอในช่อง · ${channelRows.length}</h3><span class="muted">${channelInfo.own ? "รวมวิดีโอที่เจ้าของช่องเข้าถึงได้" : "เฉพาะวิดีโอสาธารณะ"}</span></div>
 ${channelRows
   .map(
     (
       v,
     ) => `<a target="_blank" rel="noopener" href="https://www.youtube.com/watch?v=${encodeURIComponent(v.id)}" class="channel-row">
 <img src="${esc(v.image)}" alt=""><div><b>${esc(v.title)}</b><p class="muted">${when(Date.parse(v.date) / 1000)} · ${fmt(v.views)} ครั้ง · ${esc(v.status)}</p></div>
 <span class="badge">${esc(v.scheduled ? "ตั้งเวลาแล้ว" : privacy[v.privacy])}</span></a>`,
   )
   .join("")}
 ${nextPage ? button("more", "โหลดเพิ่ม", "arrow-down", "btn mt-4", channelBusy ? "disabled" : "") : ""}</div>`
     : `<div class="empty">${icon("youtube")}<p id="channelNote">${channelBusy ? "กำลังดึงข้อมูลช่อง…" : "เชื่อมต่อ YouTube เพื่อดูคลิปทั้งหมด รวมถึงคลิปส่วนตัว"}</p>
 ${!channelBusy ? button("connect", "เชื่อมต่อช่อง", "youtube", "primary") + button("settings", "ตั้งค่า Channel ID", "settings") : ""}</div>`
 }`;
  paint();
}
async function loadChannel(append = false) {
  if (channelBusy) return;
  channelBusy = true;
  if (!append) {
    channelRows = [];
    channelInfo = null;
    nextPage = null;
  }
  if (page === "channel") channel();
  let failure;
  try {
    channelInfo = await api(
      "channel" + (append ? "?page=" + encodeURIComponent(nextPage) : ""),
    );
    channelRows.push(...channelInfo.videos);
    nextPage = channelInfo.next;
  } catch (err) {
    failure = err.message;
  } finally {
    channelBusy = false;
    if (page === "channel") {
      channel();
      if (failure) {
        if ($("#channelNote")) $("#channelNote").textContent = failure;
        else toast(failure);
      }
    }
  }
}
async function sync() {
  const old = data;
  data = await api("state");
  const summary = JSON.stringify(data.projects.map((p) => [p.id, p.revision]));
  if (old?.auth.pending && !data.auth.pending) {
    toast(data.auth.error || "เชื่อมต่อช่องเรียบร้อย");
    if (page === "channel" && !data.auth.error) loadChannel();
  }
  if (
    !old ||
    old.connected !== data.connected ||
    old.auth.pending !== data.auth.pending
  )
    nav();
  if (lastState !== summary && $("#list")) {
    list();
    if (
      page === "queue" &&
      old?.projects.some(
        (p) =>
          ["rendering", "queued"].includes(p.state) &&
          data.projects.some(
            (v) =>
              v.id === p.id &&
              [
                "ready",
                "scheduled",
                "upload_queue",
                "uploading",
                "uploaded",
              ].includes(v.state),
          ),
      )
    ) {
      const uploaded = old.projects.some(
        (p) =>
          p.auto_upload &&
          data.projects.some((v) => v.id === p.id && v.state === "uploaded"),
      );
      toast(
        uploaded
          ? "สร้างและอัปโหลดขึ้น YouTube แล้ว"
          : "สร้างเสร็จแล้ว ดูสถานะที่หน้ารอเผยแพร่",
      );
      if (!data.projects.some((p) => ["queued", "rendering"].includes(p.state)))
        location.hash = uploaded ? "studio" : "publish";
    }
    if (
      page === "publish" &&
      old?.projects.some(
        (p) =>
          ["upload_queue", "uploading", "scheduled"].includes(p.state) &&
          data.projects.some((v) => v.id === p.id && v.state === "uploaded"),
      )
    ) {
      toast("อัปโหลดขึ้น YouTube เรียบร้อยแล้ว");
    }
  }
  lastState = summary;
}
function route() {
  const [dest, id] = location.hash.slice(1).split("/");
  page = Object.hasOwn(pages, dest) ? dest : "studio";
  if (dest === "edit") {
    const p = data.projects.find((p) => p.id === id);
    if (
      p &&
      !active.includes(p.state) &&
      !["uploaded", "unknown"].includes(p.state)
    ) {
      edit = structuredClone(p);
      page = "edit";
    }
  }
  main.oninput = null;
  filter = "";
  search = "";
  render();
  window.scrollTo(0, 0);
  if (page === "channel" && (data.connected || data.channel_id)) loadChannel();
}
async function createPlan(p) {
  if (!p.idea.trim()) {
    $("#idea")?.focus();
    throw Error("กรอกไอเดียก่อนสร้างพรอมป์ต์");
  }
  if (busy) return;
  busy = true;
  const btn = $('[data-action="plan"]') || $('[data-action="replan"]');
  btn.disabled = true;
  btn.innerHTML = "กำลังเขียนพรอมป์ต์…";
  try {
    const plan = await api("plan", {
      ...p,
      count: p.scenes.length || p.count,
      scenes: [],
    });
    await sync();
    draft = structuredClone(options.defaults);
    draft.seed = crypto.getRandomValues(new Uint32Array(1))[0] >>> 1;
    location.hash = "edit/" + plan.id;
  } finally {
    busy = false;
    btn.disabled = false;
    btn.textContent = "สร้างพรอมป์ต์";
  }
}
async function handle(btn) {
  const action = btn.dataset.action;
  const p = page === "edit" ? edit : draft;
  const index = Number(btn.closest("[data-index]")?.dataset.index);
  const item =
    page === "edit"
      ? edit
      : data.projects.find(
          (x) => x.id === btn.closest("[data-id]")?.dataset.id,
        );
  switch (action) {
    case "settings":
      settings();
      break;
    case "close":
      modal.close();
      break;
    case "connect":
      if (modal.open) modal.close();
      if (data.connected && page !== "channel" && btn.id === "connect") {
        location.hash = "channel";
        break;
      }
      await api("connect", {});
      await sync();
      toast("เลือกช่องและอนุญาตสิทธิ์ในหน้าต่าง Google");
      break;
    case "models":
      options = await api("options", {});
      advanced(p);
      break;
    case "advanced":
      advanced(p);
      break;
    case "privacy":
      publication(p);
      break;
    case "voice":
      voice(p);
      break;
    case "plan":
    case "replan":
      await createPlan(p);
      break;
    case "preview":
    case "scene": {
      const scene = action === "scene" ? item.scenes[index] : null;
      const url = scene ? scene.file : item.final;
      if (!url) {
        if (!active.includes(item.state)) location.hash = "edit/" + item.id;
        else toast("ซีนนี้กำลังรอสร้าง");
        return;
      }
      popup(
        scene ? scene.title : item.title,
        `<video controls autoplay playsinline src="${esc(url)}"></video>
 <a class="btn row" download="${esc(scene?.title || item.title)}.mp4" href="${esc(url)}">${icon("download")} ดาวน์โหลด MP4</a>`,
      );
      break;
    }
    case "all-scenes":
      popup(
        item.title,
        item.scenes
          .map((s, i) =>
            button(
              "scene",
              i + 1 + " · " + s.title,
              "circle-play",
              "btn w-full",
              `data-index="${i}" data-id="${item.id}"`,
            ),
          )
          .join(""),
      );
      break;
    case "open":
      location.hash = "edit/" + item.id;
      break;
    case "upload-now":
      popup(
        "อัปโหลดตอนนี้",
        `<p>${esc(item.title)}</p>
        ${item.state === "scheduled" ? `<p class="note">การอัปโหลดทันทีจะแทนที่กำหนดเผยแพร่เดิม ${when(item.publish_at)}</p>` : ""}
        ${menu("การมองเห็น", "privacy", immediatePrivacy, item.privacy === "scheduled" ? "public" : item.privacy)}`,
        "อัปโหลดตอนนี้",
        async (v) => {
          await api("project/" + item.id, {
            ...item,
            action: "publish",
            privacy: v.privacy,
            publish_at: null,
          });
          await sync();
          location.hash = "publish";
          toast("เข้าคิวอัปโหลดแล้ว");
        },
      );
      break;
    case "copy": {
      const copy = await api("project/" + item.id, { action });
      await sync();
      location.hash = "edit/" + copy.id;
      break;
    }
    case "cancel":
      popup(
        "ยกเลิกงานนี้?",
        `<p>${esc(item.title)}</p><p class="muted">${item.state === "uploading" ? "ระบบจะหยุดก่อนส่งส่วนถัดไป หากส่งส่วนสุดท้ายอยู่ YouTube อาจรับคลิปสำเร็จแล้ว" : "ระบบจะเก็บซีนที่เสร็จแล้วและหยุดคิวใน Studio งานที่ส่งให้ผู้ให้บริการแล้วอาจยังใช้เครดิต"}</p>`,
        "ยืนยันยกเลิก",
        async () => {
          await api("project/" + item.id, { action });
          await sync();
        },
      );
      break;
    case "back":
      location.hash = "studio";
      break;
    case "add":
      if (edit.scenes.length >= 30) throw Error("สร้างได้สูงสุด 30 ซีน");
      edit.scenes.push({
        title: "ซีน " + (edit.scenes.length + 1),
        duration: edit.duration,
        prompt: "",
        narration: "",
      });
      editor();
      main.querySelector(".scene-edit:last-child textarea").focus();
      break;
    case "remove":
      if (edit.scenes.length === 1) throw Error("ต้องเหลืออย่างน้อยหนึ่งซีน");
      edit.scenes.splice(index, 1);
      editor();
      break;
    case "up":
    case "down": {
      const to = index + (action === "up" ? -1 : 1);
      if (to >= 0 && to < edit.scenes.length) {
        edit.scenes.splice(to, 0, edit.scenes.splice(index, 1)[0]);
        editor();
      }
      break;
    }
    case "save":
    case "generate":
    case "generate_upload":
    case "publish": {
      const result = await api("project/" + edit.id, { ...edit, action });
      await sync();
      location.hash =
        action === "save"
          ? "studio"
          : result.state === "queued"
            ? "queue"
            : "publish";
      toast(action === "save" ? "บันทึกแล้ว" : states[result.state][0]);
      break;
    }
    case "refresh":
      await loadChannel();
      break;
    case "more":
      await loadChannel(true);
      break;
  }
}
document.addEventListener("click", async (event) => {
  const btn = event.target.closest("[data-action]");
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  try {
    await handle(btn);
  } catch (err) {
    toast(err.message);
  } finally {
    btn.disabled = false;
  }
});
async function init() {
  options = await api("options");
  draft = structuredClone(options.defaults);
  await sync();
  route();
  window.addEventListener("hashchange", route);
  setInterval(async () => {
    try {
      await sync();
    } catch {
      toast("เชื่อมต่อ Studio ไม่ได้ ตรวจสอบว่าโปรแกรมยังเปิดอยู่");
    }
  }, 3500);
}
init().catch((err) => {
  main.textContent = err.message;
});

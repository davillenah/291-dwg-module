const D = JSON.parse(document.getElementById("data").textContent);
const T = D.language === "es"
  ? {save: "Guardar respuestas", saved: "Descargado answers.json: guárdelo en la carpeta del cuestionario", open: "Abierta",
     applied: "Aplicada", why: "Por qué se pregunta", proposed: "Propuesta del consejo", expert: "Experto", load: "Cargar answers.json",
     done: "respondidas", list: "Números separados por coma", progress: "Progreso", bad: "Valor no válido"}
  : {save: "Save answers", saved: "answers.json downloaded: save it in the questionnaire folder", open: "Open",
     applied: "Applied", why: "Why it is asked", proposed: "Council proposal", expert: "Expert", load: "Load answers.json",
     done: "answered", list: "Numbers separated by commas", progress: "Progress", bad: "Invalid value"};
const KEY = "drawingharness-questionnaire-" + D.project;
const answers = Object.assign({}, D.answers, JSON.parse(localStorage.getItem(KEY) || "{}"));
const root = document.getElementById("questions");

function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) e[k] = v;
  kids.forEach(k => e.append(k));
  return e;
}
function read(q, box) {
  if (q.type === "number") return box.value === "" ? null : Number(box.value);
  if (q.type === "list") return box.value.trim() === "" ? null : box.value.split(",").map(s => Number(s.trim()));
  return box.value === "" ? null : box.value;
}
function field(q) {
  let box;
  if (q.type === "choice") {
    box = el("select", {}, el("option", {value: "", textContent: "—"}),
      ...q.options.map(o => el("option", {value: o.value, textContent: o.label})));
  } else if (q.type === "note") {
    box = el("textarea", {rows: 3});
  } else {
    box = el("input", {type: q.type === "number" ? "number" : "text", step: "any"});
    if (q.type === "list") box.placeholder = T.list;
    if (q.min !== undefined) box.min = q.min;
    if (q.max !== undefined) box.max = q.max;
  }
  const stored = answers[q.id];
  if (stored !== undefined && stored !== null) box.value = Array.isArray(stored) ? stored.join(", ") : stored;
  box.addEventListener("input", () => {
    const v = read(q, box);
    const wrong = Array.isArray(v) ? v.some(Number.isNaN) : (typeof v === "number" && Number.isNaN(v));
    box.classList.toggle("wrong", wrong);
    if (v === null) delete answers[q.id]; else answers[q.id] = v;
    localStorage.setItem(KEY, JSON.stringify(answers));
    count();
  });
  return box;
}
function card(q) {
  const lines = [el("h3", {textContent: q.label}),
    el("p", {className: "meta", textContent: `${T.expert}: ${q.expert} · ${q.path || ""} · ${q.status === "applied" ? T.applied : T.open}`})];
  if (q.help) lines.push(el("p", {textContent: q.help}));
  if (q.why) lines.push(el("p", {className: "why", textContent: `${T.why}: ${q.why}`}));
  if (q.proposed !== undefined) lines.push(el("p", {className: "why", textContent: `${T.proposed}: ${JSON.stringify(q.proposed)}`}));
  const row = el("div", {className: "row"}, field(q));
  if (q.unit) row.append(el("span", {textContent: q.unit}));
  return el("section", {className: "card"}, ...lines, row);
}
function count() {
  const n = D.questions.filter(q => answers[q.id] !== undefined).length;
  document.getElementById("progress").textContent = `${T.progress}: ${n} / ${D.questions.length} ${T.done}`;
}
function download() {
  const blob = new Blob([JSON.stringify(answers, null, 1)], {type: "application/json"});
  const a = el("a", {href: URL.createObjectURL(blob), download: "answers.json"});
  a.click();
  alert(T.saved);
}
document.getElementById("save").textContent = T.save;
document.getElementById("save").addEventListener("click", download);
document.getElementById("load").addEventListener("change", ev => {
  ev.target.files[0].text().then(t => { Object.assign(answers, JSON.parse(t)); localStorage.setItem(KEY, JSON.stringify(answers)); location.reload(); });
});
D.questions.forEach(q => root.append(card(q)));
document.getElementById("title").textContent += " · " + D.project;
count();

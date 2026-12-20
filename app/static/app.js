const $ = (id) => document.getElementById(id);
const fa = (n) => Math.round(n).toLocaleString("fa-IR");
const TITLES = { overview: "نمای کلی", items: "اقلام فروش", targets: "هدف‌گذاری", upload: "بارگذاری اکسل" };
let data = null, charts = {}, uploaded = null, target = null;

/* splash */
const splash = $("splash");
const enter = () => { splash.classList.add("out"); setTimeout(() => splash.remove(), 700); };
splash.addEventListener("click", enter);
setTimeout(enter, 2800);

/* navigation */
function go(p) {
  document.querySelectorAll("section").forEach((s) => (s.hidden = s.id !== "p-" + p));
  document.querySelectorAll("[data-p]").forEach((b) => b.classList.toggle("on", b.dataset.p === p));
  $("title").textContent = TITLES[p];
}
document.querySelectorAll("[data-p]").forEach((b) => b.addEventListener("click", () => go(b.dataset.p)));
document.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => go(b.dataset.go)));

/* data */
async function load() {
  let r;
  if (uploaded) {
    const fd = new FormData(); fd.append("file", uploaded);
    if (target) fd.append("target", target);
    r = await fetch("/api/analyze", { method: "POST", body: fd });
  } else {
    r = await fetch("/api/demo" + (target ? "?target=" + target : ""));
  }
  const d = await r.json();
  if (!r.ok) { $("msg").textContent = d.error || d.detail || "خطا"; return false; }
  data = d; render(); return true;
}
$("setT").addEventListener("click", () => { target = $("target").value.replace(/[,٬\s]/g, "") || null; load(); });
$("form").addEventListener("submit", async (e) => {
  e.preventDefault(); uploaded = $("file").files[0]; $("msg").textContent = "در حال تحلیل…";
  if (await load()) { $("msg").textContent = ""; $("badge").textContent = "داده واقعی"; $("badge").className = "badge real"; go("overview"); }
  else uploaded = null;
});
$("backDemo").addEventListener("click", () => { uploaded = null; $("badge").textContent = "داده نمایشی"; $("badge").className = "badge"; load(); go("overview"); });
$("q").addEventListener("input", renderRows); $("sort").addEventListener("change", renderRows);

/* render */
function render() {
  const k = data.kpi;
  $("kpis").innerHTML = [["جمع فروش", fa(k.total_amount)], ["تعداد کل", fa(k.total_qty)], ["تعداد سفارش", fa(k.orders)],
    ["میانگین هر سفارش", fa(k.avg_order)], ["تعداد اقلام", fa(k.items_count)]]
    .map(([a, b]) => `<div class="kpi"><small>${a}</small><b>${b}</b></div>`).join("");
  const p = data.progress;
  $("ring").style.setProperty("--p", p ? Math.min(p.percent, 100) : 0);
  $("rp").textContent = p ? p.percent.toLocaleString("fa-IR") + "٪" : "—";
  $("rtext").textContent = p ? "باقی‌مانده: " + fa(p.remaining) : "هدف را ثبت کنید";
  chart("topChart", "bar", data.items.slice(0, 10).map((x) => x.item), data.items.slice(0, 10).map((x) => x.amount));
  chart("monthChart", "line", data.monthly.map((x) => x.month), data.monthly.map((x) => x.amount));
  renderRows();
}
function renderRows() {
  const q = $("q").value.trim(), s = $("sort").value;
  const list = data.items.filter((x) => x.item.includes(q)).sort((a, b) => b[s] - a[s]);
  const tb = $("rows"); tb.replaceChildren();
  list.forEach((x, i) => {
    const tr = document.createElement("tr");
    [(i + 1).toLocaleString("fa-IR"), x.item, fa(x.amount), fa(x.qty), fa(x.orders)].forEach((t) => {
      const td = document.createElement("td"); td.textContent = t; tr.appendChild(td);
    });
    const td = document.createElement("td"); td.innerHTML = '<div class="sbar"><i></i></div>';
    td.firstChild.firstChild.style.width = Math.min(x.share * 3, 100) + "%";
    td.title = x.share.toLocaleString("fa-IR") + "٪"; tr.appendChild(td); tb.appendChild(tr);
  });
}
function chart(id, type, labels, vals) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), { type, data: { labels, datasets: [{ data: vals, backgroundColor: "#4f7cffcc", borderColor: "#4f7cff", borderRadius: 6, tension: .35, fill: type === "line" }] },
    options: { plugins: { legend: { display: false } } } });
}
load();

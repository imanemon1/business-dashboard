const $ = (id) => document.getElementById(id);
const fa = (n) => Math.round(n).toLocaleString("fa-IR");
const TITLES = { overview: "نمای کلی", items: "اقلام فروش", targets: "هدف‌گذاری", settings: "تنظیمات" };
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
let base = null;
async function load() {
  if (!base) base = await (await fetch("demo.json")).json();
  data = JSON.parse(JSON.stringify(base));
  if (target) {
    const t = Number(target);
    if (t > 0) data.progress = { target: t, achieved: data.kpi.total_amount,
      percent: Math.round(data.kpi.total_amount / t * 1000) / 10, remaining: Math.max(t - data.kpi.total_amount, 0) };
  }
  render(); return true;
}
$("setT").addEventListener("click", () => { target = $("target").value.replace(/[۰-۹]/g, d => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).replace(/[,٬\s]/g, "") || null; load(); });
$("form").addEventListener("submit", (e) => e.preventDefault());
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

/* PWA: نصب به‌عنوان برنامه */
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
let deferredInstall = null;
const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
if (standalone) { $("installState").textContent = "برنامه نصب شده و در حال اجراست ✅"; document.querySelector(".steps").hidden = true; }
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredInstall = e; $("installBtn").hidden = false; });
$("installBtn").addEventListener("click", async () => {
  if (!deferredInstall) return;
  deferredInstall.prompt(); await deferredInstall.userChoice; deferredInstall = null; $("installBtn").hidden = true;
});
window.addEventListener("appinstalled", () => { $("installState").textContent = "برنامه نصب شد ✅"; $("installBtn").hidden = true; });

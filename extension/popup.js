const DEFAULT_API = "https://phishing-url-detector-ymk9.onrender.com";
const COL = {Safe: "#16a34a", Suspicious: "#d97706", Phishing: "#dc2626"};
const out = document.getElementById("out");
const el = (t, x, c) => { const e = document.createElement(t); if (x !== undefined) e.textContent = x; if (c) e.className = c; return e; };

async function apiBase() {
  const s = await chrome.storage.sync.get("api");
  return (s.api || DEFAULT_API).replace(/\/+$/, "");
}

async function run() {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  const url = tab && tab.url ? tab.url : "";
  document.getElementById("url").textContent = url;
  if (!/^https?:\/\//i.test(url)) { out.textContent = "Open a normal web page (http/https) to check it."; return; }
  const base = await apiBase();
  const slow = setTimeout(() => { out.textContent = "Waking the server (free hosting sleeps when idle, up to a minute)..."; }, 3000);
  try {
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 70000);
    const r = await fetch(base + "/predict", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({url}), signal: ctl.signal});
    const j = await r.json();
    clearTimeout(slow);
    if (!r.ok) { out.textContent = "Could not analyse: " + (typeof j.detail === "string" ? j.detail : "invalid URL"); return; }
    out.textContent = "";
    out.append(el("span", j.category, "badge " + j.category));
    const m = el("div", "", "meter"), i = document.createElement("i");
    i.style.width = (j.phishing_probability * 100) + "%"; i.style.background = COL[j.category]; m.appendChild(i); out.appendChild(m);
    out.appendChild(el("div", "Phishing risk: " + (j.phishing_probability * 100).toFixed(1) + "%", "mut"));
    out.appendChild(el("p", j.summary));
    const why = el("div", "", "why");
    j.shap_explanation.slice(0, 4).forEach(r => { const d = el("div"); d.append(el("span", r.feature + " = " + r.value), el("span", (r.impact > 0 ? "+" : "") + r.impact.toFixed(2), r.impact > 0 ? "pos" : "neg")); why.appendChild(d); });
    out.appendChild(why);
    const a = el("a", "Open full report"); a.href = base + "/?url=" + encodeURIComponent(url); a.target = "_blank"; out.appendChild(a);
  } catch (e) {
    clearTimeout(slow);
    out.textContent = "Could not reach the server (" + base + "). Check your connection or server settings.";
  }
}

document.getElementById("opt").onclick = async () => {
  const cur = await apiBase();
  const v = prompt("PhishGuard server address:", cur);
  if (v) { await chrome.storage.sync.set({api: v.trim()}); location.reload(); }
};
run();

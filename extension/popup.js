const API_BASE = "http://127.0.0.1:8000";

// Show the current tab URL straight away
chrome.tabs.query({ active: true, currentWindow: true }, ([tab]) => {
  document.getElementById("url-text").textContent = tab?.url || "—";
});

document.getElementById("btn").addEventListener("click", async () => {
  const out = document.getElementById("out");
  const btn = document.getElementById("btn");

  out.style.display = "none";
  btn.disabled      = true;
  btn.textContent   = "Checking...";

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  try {
    const res = await fetch(`${API_BASE}/check`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ url: tab.url }),
    });

    if (!res.ok) throw new Error(`Server returned ${res.status}`);
    const d = await res.json();

    out.className = d.verdict;

    const reasons = (d.reasons || []).slice(0, 3).map(r =>
      `<li>${r.feature} = ${r.value} &nbsp; impact: ${r.impact > 0 ? "+" : ""}${r.impact.toFixed(3)}</li>`
    ).join("");

    out.innerHTML = `
      <div class="vl">${d.verdict}</div>
      <div class="sc">Phishing probability: ${Math.round(d.score * 100)}%</div>
      ${reasons ? `<ul class="rl">${reasons}</ul>` : ""}
    `;
    out.style.display = "block";

  } catch (e) {
    out.innerHTML = `<div class="err-msg">
      ⚠️ ${e.message}<br>
      Make sure the API is running on port 8000.
    </div>`;
    out.className     = "";
    out.style.display = "block";
  } finally {
    btn.disabled    = false;
    btn.textContent = "Check This Page";
  }
});

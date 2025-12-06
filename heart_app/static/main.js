// static/main.js

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btn-refresh").addEventListener("click", loadLatest);
  document.getElementById("btn-graph-all").addEventListener("click", openAllFeaturesGraph);
  document.getElementById("close-modal").addEventListener("click", closeModal);

  const predictSwitch = document.getElementById("predict-switch");
  const toggleDot = document.getElementById("toggle-dot");
  const predictToggle = document.getElementById("predict-toggle");

  predictToggle.addEventListener("click", async () => {
    predictSwitch.checked = !predictSwitch.checked;
    updateToggleUI();

    if (predictSwitch.checked) {
      await runPrediction();
    } else {
      document.getElementById("prediction-text").innerText = "—";
    }
  });

  loadLatest();
});

async function apiGet(path) {
  const res = await fetch("/heart" + path);
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch("/heart" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {})
  });
  return res.json();
}

// 🔥 NEW: Vertical Table Rendering
async function loadLatest() {
  const resp = await apiGet("/api/latest");
  const latest = resp.latest || null;

  const tableBody = document.querySelector("tbody");
  const tableHead = document.querySelector("thead");

  // RESET TABLE
  tableHead.innerHTML = `
    <tr>
      <th class="px-3 py-2 text-left bg-gray-100">Feature</th>
      <th class="px-3 py-2 text-left bg-gray-100">Value</th>
    </tr>
  `;
  tableBody.innerHTML = "";

  if (!resp.ok || !latest || Object.keys(latest).length === 0) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="px-3 py-2 text-center text-gray-500" colspan="2">
        ${resp.error ? "No data (" + resp.error + ")" : "No numeric fields in latest record."}
      </td>
    `;
    tableBody.appendChild(tr);
    return;
  }

  // Extract feature keys in order feature_01..feature_18
  let keys = [];
  for (let i = 1; i <= 18; i++) {
    const k = `feature_${String(i).padStart(2, "0")}`;
    if (k in latest) keys.push(k);
  }

  if (keys.length === 0) {
    keys = Object.keys(latest).filter(k => !k.startsWith("_"));
  }

  for (const k of keys) {
    const tr = document.createElement("tr");

    tr.innerHTML = `
      <td class="px-3 py-2 border">${k}</td>
      <td class="px-3 py-2 border">${latest[k]}</td>
    `;

    tableBody.appendChild(tr);
  }
}

function updateToggleUI() {
  const checked = document.getElementById("predict-switch").checked;
  const dot = document.getElementById("toggle-dot");
  const toggle = document.getElementById("predict-toggle");

  if (checked) {
    dot.style.transform = "translateX(32px)";
    toggle.style.backgroundColor = "#10B981";
  } else {
    dot.style.transform = "translateX(0)";
    toggle.style.backgroundColor = "#E5E7EB";
  }
}

async function runPrediction() {
  const textEl = document.getElementById("prediction-text");
  textEl.innerText = "Predicting...";

  try {
    const res = await apiPost("/api/predict", {});
    if (res && res.ok) {
      const label = res.prediction_label || res.prediction_raw;
      textEl.innerText = label;

      if (String(label).toLowerCase().includes("normal") || 
          String(label).toLowerCase().includes("no")) {
        textEl.style.color = "#059669";
      } else {
        textEl.style.color = "#DC2626";
      }
    } else {
      textEl.innerText = `Error: ${res.error || "unknown"}`;
      textEl.style.color = "#B91C1C";
    }
  } catch (e) {
    textEl.innerText = "Prediction failed";
    textEl.style.color = "#B91C1C";
  }
}

// GRAPH
let allChart = null;

async function openAllFeaturesGraph() {
  const modal = document.getElementById("graph-modal");
  modal.classList.remove("hidden");
  modal.classList.add("flex");

  const res = await apiGet("/api/stats_all");
  const ctx = document.getElementById("allFeaturesChart").getContext("2d");

  if (!res.ok) {
    if (allChart) allChart.destroy();
    allChart = new Chart(ctx, { type: "bar", data: { labels: ["No data"], datasets: [{ label: "No data", data: [0] }] } });
    return;
  }

  if (allChart) allChart.destroy();
  allChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: res.labels || [],
      datasets: [{
        label: "Feature values (latest beat)",
        data: res.values || [],
        borderColor: "#4F46E5",
        backgroundColor: "rgba(79,70,229,0.12)",
        fill: true,
        tension: 0.25,
        pointRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { x: { ticks: { autoSkip: false } } },
      plugins: { tooltip: { mode: 'index', intersect: false }, legend: { display: false } }
    }
  });
}

function closeModal() {
  const modal = document.getElementById("graph-modal");
  modal.classList.add("hidden");
  modal.classList.remove("flex");
}

const snapshotStatus = document.getElementById("snapshot-status");
const snapshotError = document.getElementById("snapshot-error");
const snapshotEmpty = document.getElementById("snapshot-empty");
const snapshotGrid = document.getElementById("snapshot-grid");
const runBtn = document.getElementById("run-btn");
const resetBtn = document.getElementById("reset-btn");
const runError = document.getElementById("run-error");
const runEmpty = document.getElementById("run-empty");
const runResults = document.getElementById("run-results");
const metricsGrid = document.getElementById("metrics-grid");
const compareBlock = document.getElementById("compare-block");
const allocBody = document.getElementById("alloc-body");
const allocEmpty = document.getElementById("alloc-empty");

function show(el, on) {
  el.hidden = !on;
}

function setBanner(el, message) {
  if (!message) {
    el.hidden = true;
    el.textContent = "";
    return;
  }
  el.hidden = false;
  el.textContent = message;
}

function statCard(label, value) {
  return `<div class="stat"><span class="label">${label}</span><span class="value">${value}</span></div>`;
}

function formatNumber(value) {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "—";
  }
  return Number.isInteger(value) ? String(value) : value.toFixed(2);
}

async function readJson(response) {
  const text = await response.text();
  if (!text) {
    return {};
  }
  try {
    return JSON.parse(text);
  } catch {
    return { detail: text };
  }
}

function errorMessage(payload, fallback) {
  if (!payload) {
    return fallback;
  }
  if (typeof payload.detail === "string") {
    return payload.detail;
  }
  if (Array.isArray(payload.detail) && payload.detail[0] && payload.detail[0].msg) {
    return payload.detail[0].msg;
  }
  return fallback;
}

async function loadSnapshot() {
  snapshotStatus.textContent = "Loading station data…";
  setBanner(snapshotError, "");
  show(snapshotEmpty, false);
  show(snapshotGrid, false);

  try {
    const response = await fetch("/station/snapshot");
    const payload = await readJson(response);
    if (!response.ok) {
      throw new Error(errorMessage(payload, "Station data could not be loaded."));
    }
    if (!payload.total_batteries && !payload.total_requests) {
      snapshotStatus.textContent = "No rows found.";
      show(snapshotEmpty, true);
      return;
    }

    const categories = payload.by_category || {};
    const priorities = payload.by_priority || {};
    snapshotGrid.innerHTML = [
      statCard("Packs", formatNumber(payload.total_batteries)),
      statCard("Station available", formatNumber(payload.available_batteries)),
      statCard("Swap requests", formatNumber(payload.total_requests)),
      statCard("Critical requests", formatNumber(priorities.Critical || 0)),
      statCard("Safe and available", formatNumber(categories["Safe and Available"] || 0)),
      statCard("Degraded but usable", formatNumber(categories["Degraded but Usable"] || 0)),
      statCard("Unsafe / quarantine", formatNumber(categories["Unsafe / Quarantine"] || 0)),
      statCard("High priority", formatNumber(priorities.High || 0)),
    ].join("");
    snapshotStatus.textContent = "Sample station loaded.";
    show(snapshotGrid, true);
  } catch (error) {
    snapshotStatus.textContent = "Station data unavailable.";
    setBanner(
      snapshotError,
      error instanceof Error
        ? error.message
        : "Station data could not be loaded. Refresh the page and try again.",
    );
  }
}

function metricValue(metrics, key) {
  return metrics && key in metrics ? formatNumber(metrics[key]) : "—";
}

function compareCard(title, metrics) {
  return `<article>
    <h3>${title}</h3>
    <dl>
      <dt>Vehicles served</dt><dd>${metricValue(metrics, "vehicles_served")}</dd>
      <dt>Vehicles unserved</dt><dd>${metricValue(metrics, "vehicles_unserved")}</dd>
      <dt>High and critical served</dt><dd>${metricValue(metrics, "high_critical_served_pct")}%</dd>
      <dt>Unsafe allocations</dt><dd>${metricValue(metrics, "unsafe_allocations")}</dd>
      <dt>Average SoH allocated</dt><dd>${metricValue(metrics, "avg_soh_allocated")}</dd>
      <dt>Average suitability</dt><dd>${metricValue(metrics, "avg_suitability_score")}</dd>
    </dl>
  </article>`;
}

function renderAllocations(rows) {
  allocBody.innerHTML = "";
  if (!rows.length) {
    show(allocEmpty, true);
    return;
  }
  show(allocEmpty, false);
  const fragment = document.createDocumentFragment();
  for (const row of rows) {
    const tr = document.createElement("tr");
    const status = row.served ? "Served" : "Unserved";
    const statusClass = row.served ? "served" : "unserved";
    tr.innerHTML = `<td data-label="Request"></td><td data-label="Battery"></td><td data-label="Status" class="${statusClass}"></td><td data-label="Reason"></td>`;
    tr.children[0].textContent = row.request_id || "—";
    tr.children[1].textContent = row.battery_id || "—";
    tr.children[2].textContent = status;
    tr.children[3].textContent = row.reason || "—";
    fragment.appendChild(tr);
  }
  allocBody.appendChild(fragment);
}

function clearResults() {
  show(runResults, false);
  show(runEmpty, true);
  show(resetBtn, false);
  setBanner(runError, "");
  metricsGrid.innerHTML = "";
  compareBlock.innerHTML = "";
  allocBody.innerHTML = "";
}

async function runAllocation() {
  runBtn.disabled = true;
  runBtn.textContent = "Running allocation…";
  setBanner(runError, "");

  try {
    const response = await fetch("/pipeline/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ skip_visualizations: true }),
    });
    const payload = await readJson(response);
    if (!response.ok) {
      throw new Error(
        errorMessage(payload, "The allocation run failed. Try again, or open the API docs."),
      );
    }

    const proposed = payload.proposed_metrics || {};
    metricsGrid.innerHTML = [
      statCard("Vehicles served", metricValue(proposed, "vehicles_served")),
      statCard("Vehicles unserved", metricValue(proposed, "vehicles_unserved")),
      statCard("High and critical served", `${metricValue(proposed, "high_critical_served_pct")}%`),
      statCard("Unsafe allocations", metricValue(proposed, "unsafe_allocations")),
    ].join("");
    compareBlock.innerHTML =
      compareCard("Priority and suitability", payload.proposed_metrics) +
      compareCard("Highest state of charge first", payload.baseline_metrics);
    renderAllocations(payload.proposed_allocations || []);
    show(runEmpty, false);
    show(runResults, true);
    show(resetBtn, true);
  } catch (error) {
    setBanner(
      runError,
      error instanceof Error
        ? error.message
        : "The allocation run failed. Try again, or open the API docs.",
    );
  } finally {
    runBtn.disabled = false;
    runBtn.textContent = "Run sample allocation";
  }
}

runBtn.addEventListener("click", runAllocation);
resetBtn.addEventListener("click", clearResults);
loadSnapshot();

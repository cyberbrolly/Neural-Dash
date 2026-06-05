// ===== STATE =====
const state = {
  selectedPlatforms: [],
  activePlatform: null,
  charts: {},
  metrics: {},
  socket: null,
};

const platformData = {}; // cache fetched data

// ===== THEME =====
const themeToggle = document.getElementById("themeToggle");
const themeIcon = document.getElementById("themeIcon");

function getSystemTheme() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  themeIcon.textContent = theme === "dark" ? "☀️" : "🌙";
  localStorage.setItem("nd_theme", theme);
  updateChartsTheme();
}

function initTheme() {
  const saved = localStorage.getItem("nd_theme");
  applyTheme(saved || getSystemTheme());
}

themeToggle.addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme");
  applyTheme(current === "dark" ? "light" : "dark");
});

window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => {
  if (!localStorage.getItem("nd_theme")) {
    applyTheme(e.matches ? "dark" : "light");
  }
});

// ===== PLATFORM BUTTONS =====
document.querySelectorAll(".platform-btn").forEach((btn) => {
  btn.style.setProperty("--p-color", btn.dataset.color);
  btn.addEventListener("click", () => togglePlatform(btn.dataset.key));
});

function togglePlatform(key) {
  const btn = document.querySelector(`.platform-btn[data-key="${key}"]`);
  if (state.selectedPlatforms.includes(key)) {
    state.selectedPlatforms = state.selectedPlatforms.filter((k) => k !== key);
    btn.classList.remove("active");
  } else {
    state.selectedPlatforms.push(key);
    btn.classList.add("active");
    fetchPlatformData(key);
  }
  renderTabs();
  if (state.selectedPlatforms.length > 0) {
    if (!state.selectedPlatforms.includes(state.activePlatform)) {
      setActivePlatform(state.selectedPlatforms[0]);
    }
  } else {
    showEmptyState();
  }
}

// ===== TABS =====
function renderTabs() {
  const tabs = document.getElementById("platformTabs");
  if (state.selectedPlatforms.length === 0) {
    tabs.innerHTML = `<span class="tabs-empty">← Select platforms from the sidebar</span>`;
    return;
  }
  tabs.innerHTML = state.selectedPlatforms
    .map((key) => {
      const btn = document.querySelector(`.platform-btn[data-key="${key}"]`);
      const icon = btn.querySelector(".p-icon").textContent;
      const name = btn.querySelector(".p-name").textContent;
      const active = key === state.activePlatform ? "active" : "";
      return `<button class="tab-btn ${active}" data-key="${key}">${icon} ${name}</button>`;
    })
    .join("");

  tabs.querySelectorAll(".tab-btn").forEach((t) => {
    t.addEventListener("click", () => setActivePlatform(t.dataset.key));
  });
}

// ===== ACTIVE PLATFORM =====
function setActivePlatform(key) {
  state.activePlatform = key;
  renderTabs();
  if (platformData[key]) {
    renderDashboard(key, platformData[key]);
  } else {
    fetchPlatformData(key).then(() => renderDashboard(key, platformData[key]));
  }
}

// ===== FETCH DATA =====
async function fetchPlatformData(key) {
  const res = await fetch(`/api/metrics/${key}`);
  const data = await res.json();
  platformData[key] = data;
  state.metrics[key] = data.metrics;
  return data;
}

// ===== RENDER DASHBOARD =====
function renderDashboard(key, data) {
  const view = document.getElementById("platformView");
  const btn = document.querySelector(`.platform-btn[data-key="${key}"]`);
  const icon = btn.querySelector(".p-icon").textContent;
  const name = btn.querySelector(".p-name").textContent;
  const color = btn.dataset.color;

  const metrics = data.metrics;
  const history = data.history;
  const feed = data.feed;

  // destroy old charts
  Object.values(state.charts).forEach((c) => c.destroy());
  state.charts = {};

  // metric cards
  const metricKeys = Object.keys(metrics);
  const metricCardsHtml = metricKeys
    .map((m) => {
      const val = metrics[m];
      return `
      <div class="metric-card" id="metric-${key}-${m}">
        <div class="metric-label">${formatLabel(m)}</div>
        <div class="metric-value" id="val-${key}-${m}">${formatNum(val)}</div>
        <div class="metric-delta">↑ Live</div>
      </div>`;
    })
    .join("");

  // chart sections (first 2 metrics that have history)
  const historyKeys = Object.keys(history);
  const chartsHtml = historyKeys
    .map((m, i) => {
      const wide = i === 0 ? "wide" : "";
      return `
      <div class="chart-card ${wide}">
        <div class="chart-title">${formatLabel(m)} over time</div>
        <div class="chart-wrap"><canvas id="chart-${key}-${m}"></canvas></div>
      </div>`;
    })
    .join("");

  // activity feed
  const feedHtml = feed
    .map(
      (item) => `
    <div class="feed-item">
      <div class="feed-dot"></div>
      <span class="feed-text">${item.text}</span>
      <span class="feed-time">${item.time}</span>
    </div>`
    )
    .join("");

  view.innerHTML = `
    <div class="platform-header">
      <div class="platform-big-icon" style="background:${color}22;">${icon}</div>
      <div class="platform-header-info">
        <h2>${name}</h2>
        <p>Real-time metrics • Auto-refreshing every 4s</p>
      </div>
    </div>
    <div class="dashboard-grid">
      <div class="metrics-section">${metricCardsHtml}</div>
      ${chartsHtml}
      <div class="feed-card">
        <div class="feed-title">📋 Recent Activity</div>
        <div class="feed-list" id="feedList-${key}">${feedHtml}</div>
      </div>
    </div>
  `;

  // init charts
  historyKeys.forEach((m) => {
    initChart(key, m, history[m], color);
  });
}

// ===== CHARTS =====
function chartColors() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    grid: isDark ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.05)",
    text: isDark ? "#8888a0" : "#a0a0b0",
  };
}

function initChart(key, metric, historyData, color) {
  const canvas = document.getElementById(`chart-${key}-${metric}`);
  if (!canvas) return;
  const { grid, text } = chartColors();
  const chart = new Chart(canvas, {
    type: "line",
    data: {
      labels: historyData.map((d) => d.time),
      datasets: [
        {
          data: historyData.map((d) => d.value),
          borderColor: color,
          backgroundColor: color + "18",
          borderWidth: 2,
          pointRadius: 0,
          fill: true,
          tension: 0.4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          ticks: { color: text, font: { size: 10 }, maxTicksLimit: 6 },
          grid: { color: grid },
          border: { display: false },
        },
        y: {
          ticks: { color: text, font: { size: 10 }, callback: (v) => formatNum(v) },
          grid: { color: grid },
          border: { display: false },
        },
      },
    },
  });
  state.charts[`${key}-${metric}`] = chart;
}

function updateChartsTheme() {
  const { grid, text } = chartColors();
  Object.values(state.charts).forEach((chart) => {
    ["x", "y"].forEach((axis) => {
      if (chart.options.scales[axis]) {
        chart.options.scales[axis].ticks.color = text;
        chart.options.scales[axis].grid.color = grid;
      }
    });
    chart.update();
  });
}

// ===== REAL-TIME SOCKET =====
function initSocket() {
  state.socket = io();
  state.socket.on("connect", () => console.log("Socket connected"));
  state.socket.on("metrics_update", ({ platform, metrics }) => {
    if (!state.selectedPlatforms.includes(platform)) return;
    // update cached metrics
    if (platformData[platform]) platformData[platform].metrics = metrics;
    state.metrics[platform] = metrics;
    // if this is the active platform, update metric cards
    if (platform === state.activePlatform) {
      Object.entries(metrics).forEach(([m, val]) => {
        const el = document.getElementById(`val-${platform}-${m}`);
        if (el) {
          el.textContent = formatNum(val);
          el.classList.add("updated");
          setTimeout(() => el.classList.remove("updated"), 800);
        }
      });
    }
    // update last updated
    document.getElementById("lastUpdated").textContent =
      "Updated " + new Date().toLocaleTimeString();
  });
}

function subscribeSocket() {
  if (state.socket && state.selectedPlatforms.length > 0) {
    state.socket.emit("subscribe", { platforms: state.selectedPlatforms });
  }
}

// ===== EMPTY STATE =====
function showEmptyState() {
  state.activePlatform = null;
  document.getElementById("platformView").innerHTML = `
    <div class="empty-state">
      <div class="empty-icon">📡</div>
      <h2>No platforms selected</h2>
      <p>Pick one or more platforms from the sidebar to start monitoring.</p>
    </div>
  `;
}

// ===== HELPERS =====
function formatNum(n) {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + "M";
  if (n >= 1_000) return (n / 1_000).toFixed(1) + "K";
  return n.toString();
}

function formatLabel(key) {
  return key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

// ===== INIT =====
initTheme();
initSocket();
// auto-subscribe whenever platforms change
setInterval(() => {
  if (state.selectedPlatforms.length > 0) subscribeSocket();
}, 5000);
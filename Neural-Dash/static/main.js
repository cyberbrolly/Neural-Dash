const socket = io();

let cards = {};
let requirements = {};
let totalReqs = 0;

const cardsGrid = document.getElementById("cardsGrid");
const errorBanner = document.getElementById("errorBanner");
const updateLabel = document.getElementById("updateLabel");
const themeToggle = document.getElementById("themeToggle");
const liveDot = document.querySelector(".live-dot");

// Theme
themeToggle.addEventListener("click", () => {
  document.body.classList.toggle("light");
  themeToggle.textContent = document.body.classList.contains("light") ? "🌙" : "☀️";
});

socket.on("connect", () => {
  liveDot?.classList.remove("disconnected");
  if (updateLabel) updateLabel.textContent = "Live";
});

socket.on("disconnect", () => {
  liveDot?.classList.add("disconnected");
  if (updateLabel) updateLabel.textContent = "Offline";
});

// ── Landing → Dashboard ────────────────────────────────────────

function startScreening() {
  const skills = document.getElementById("req-skills").value.trim();
  const repos = document.getElementById("req-repos").value.trim();
  const stars = document.getElementById("req-stars").value.trim();
  const followers = document.getElementById("req-followers").value.trim();
  const keywords = document.getElementById("req-keywords").value.trim();

  if (!skills && !repos && !stars && !followers && !keywords) {
    alert("Please fill in at least one requirement.");
    return;
  }

  requirements = { skills, min_repos: repos || null, min_stars: stars || null, min_followers: followers || null, keywords };

  // Count total requirements for the X/N score
  totalReqs = 0;
  const skillList = skills.split(",").map(s => s.trim()).filter(Boolean);
  totalReqs += skillList.length;
  if (repos) totalReqs++;
  if (stars) totalReqs++;
  if (followers) totalReqs++;
  const kwList = keywords.split(",").map(k => k.trim()).filter(Boolean);
  totalReqs += kwList.length;

  // Build requirements banner
  const banner = document.getElementById("reqBanner");
  const pills = [];
  skillList.forEach(s => pills.push(s));
  if (repos) pills.push(`min ${repos} repos`);
  if (stars) pills.push(`min ${stars} stars`);
  if (followers) pills.push(`min ${followers} followers`);
  kwList.forEach(k => pills.push(k));

  banner.innerHTML = `
    <span class="req-banner-label">Requirements (${totalReqs})</span>
    <div class="req-banner-tags">
      ${pills.map(p => `<span class="req-pill">${p}</span>`).join("")}
    </div>
  `;

  document.getElementById("landingPage").classList.add("hidden");
  document.getElementById("dashboardPage").classList.remove("hidden");

  const urlInput = document.getElementById("urlInput");
  const lookupBtn = document.getElementById("lookupBtn");
  lookupBtn.addEventListener("click", doLookup);
  urlInput.addEventListener("keydown", (e) => { if (e.key === "Enter") doLookup(); });
}

function goBackToLanding() {
  document.getElementById("dashboardPage").classList.add("hidden");
  document.getElementById("landingPage").classList.remove("hidden");
}

// ── Lookup ─────────────────────────────────────────────────────

function showError(msg) {
  errorBanner.textContent = msg;
  errorBanner.classList.remove("hidden");
  setTimeout(() => errorBanner.classList.add("hidden"), 4000);
}

function formatNumber(n) {
  if (n >= 1000000) return (n / 1000000).toFixed(1) + "M";
  if (n >= 1000) return (n / 1000).toFixed(1) + "K";
  return n?.toString() ?? "—";
}

async function doLookup() {
  const urlInput = document.getElementById("urlInput");
  const lookupBtn = document.getElementById("lookupBtn");
  const url = urlInput.value.trim();
  if (!url) return showError("Please paste a profile URL.");

  lookupBtn.disabled = true;
  lookupBtn.textContent = "Loading...";
  errorBanner.classList.add("hidden");

  try {
    const res = await fetch("/lookup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });

    const json = await res.json();

    if (!res.ok || json.error) {
      showError(json.error || "Could not fetch profile.");
    } else {
      const d = json.data;
      const cardId = `${d.platform_key}-${d.username}`;

      if (cards[cardId]) {
        showError(`${d.platform} profile for @${d.username} is already loaded.`);
      } else {
        cards[cardId] = d;
        const compareRes = await fetch("/compare", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ profile: d, requirements })
        });
        const compareJson = await compareRes.json();
        renderCard(d, cardId, compareJson.success ? compareJson : null);
        highlightSidebar(d.platform_key);
        updateTally();
        document.getElementById("updateLabelTop").textContent = "Updated";
      }
    }
  } catch (err) {
    showError("Network error. Is Flask running?");
  }

  lookupBtn.disabled = false;
  lookupBtn.textContent = "Lookup";
  urlInput.value = "";
}

function highlightSidebar(platformKey) {
  document.querySelectorAll(".platform-item").forEach(el => {
    if (el.dataset.platform === platformKey) el.classList.add("active");
  });
}

// ── Tally ──────────────────────────────────────────────────────

function updateTally() {
  const badge = document.getElementById("tallyBadge");
  const allCards = Object.values(cards);
  if (allCards.length === 0) { badge.style.display = "none"; return; }

  const fullFit = allCards.filter(c => c._fitScore !== undefined && c._fitScore === totalReqs).length;
  badge.style.display = "inline-flex";
  badge.textContent = `${fullFit} / ${allCards.length} full match`;
  badge.className = "tally-badge " + (fullFit === allCards.length ? "all-fit" : fullFit > 0 ? "some-fit" : "none-fit");
}

// ── Render Card ────────────────────────────────────────────────

function renderCard(d, cardId, fitData) {
  const existingEmptyState = document.getElementById("emptyState");
  if (existingEmptyState) existingEmptyState.remove();

  const card = document.createElement("div");
  card.className = "profile-card";
  card.id = `card-${cardId}`;

  const stats = getStats(d);
  const tags = getTags(d);

  let fitClass = "";
  let fitHTML = "";

  if (fitData) {
    const matched = fitData.matched;
    const total = fitData.total;
    d._fitScore = matched;

    const color = matched === total ? "var(--success)" : matched >= total / 2 ? "var(--accent)" : "var(--danger)";
    fitClass = matched === total ? "fit-strong" : matched >= total / 2 ? "fit-partial" : "fit-low";
    const pct = Math.round((matched / total) * 100);

    fitHTML = `
      <div class="fit-score-bar" style="border-top: 1px solid var(--card-border);">
        <div class="fit-score-row">
          <span class="fit-score-num" style="color:${color};">${matched} / ${total} requirements</span>
          <span class="fit-score-label" style="color:${color};">${fitData.verdict}</span>
        </div>
        <div class="fit-bar-track">
          <div class="fit-bar-fill" style="width:${pct}%;background:${color};"></div>
        </div>
      </div>
    `;
  }

  card.classList.add(fitClass);

  card.innerHTML = `
    <div class="card-header">
      <div class="card-header-left">
        <div class="card-platform">${d.icon} ${d.platform}</div>
        <div class="card-username">@${d.username}</div>
        <div class="card-bio">${d.bio}</div>
      </div>
      <button class="remove-btn" onclick="removeCard('${cardId}')">✕</button>
    </div>
    <div class="card-meta" style="padding: 0 20px 12px;">
      ${d.live
        ? `<span class="card-badge" style="color:var(--success);border-color:rgba(0,200,150,0.3)">🟢 Live data</span>`
        : `<span class="card-badge" style="color:var(--accent);border-color:rgba(245,197,24,0.3)">⚠ Limited data</span>`
      }
      ${d.location ? `<span class="card-badge">📍 ${d.location}</span>` : ""}
      ${d.verified ? `<span class="card-badge verified">✔ Verified</span>` : ""}
      ${d.open_to_work ? `<span class="card-badge" style="color:var(--success);border-color:rgba(0,200,150,0.3)">🟢 Open to work</span>` : ""}
    </div>
    <div class="card-stats">
      ${stats.map(s => `
        <div class="stat-item">
          <div class="stat-value">${s.value}</div>
          <div class="stat-label">${s.label}</div>
        </div>
      `).join("")}
    </div>
    ${d.summary ? `<div class="card-summary">${d.summary}</div>` : ""}
    ${tags.length ? `<div class="card-tags">${tags.map(t => `<span class="tag">${t}</span>`).join("")}</div>` : ""}
    ${fitHTML}
    <div class="card-footer">
      <span class="card-joined">Joined ${d.joined}</span>
      ${d.location ? `<span class="card-location">${d.location}</span>` : ""}
    </div>
  `;

  cardsGrid.appendChild(card);
}

// ── Stats / Tags ───────────────────────────────────────────────

function getStats(d) {
  const p = d.platform_key;
  if (p === "github") return [{ label: "Repos", value: formatNumber(d.repos) }, { label: "Stars", value: formatNumber(d.stars) }, { label: "Followers", value: formatNumber(d.followers) }];
  if (p === "twitter") return [{ label: "Followers", value: formatNumber(d.followers) }, { label: "Tweets", value: formatNumber(d.tweets) }, { label: "Likes", value: formatNumber(d.likes) }];
  if (p === "devto") return [{ label: "Posts", value: d.posts }, { label: "Followers", value: formatNumber(d.followers) }, { label: "Reactions", value: formatNumber(d.reactions) }];
  if (p === "linkedin") return [{ label: "Connections", value: d.connections }, { label: "Followers", value: formatNumber(d.followers) }, { label: "Posts", value: d.posts }];
  if (p === "youtube") return [{ label: "Subscribers", value: formatNumber(d.subscribers) }, { label: "Videos", value: d.videos }, { label: "Total Views", value: formatNumber(d.total_views) }];
  if (p === "reddit") return [{ label: "Karma", value: formatNumber(d.karma) }, { label: "Post Karma", value: formatNumber(d.post_karma) }, { label: "Awards", value: d.awards }];
  if (p === "hashnode") return [{ label: "Articles", value: d.articles }, { label: "Followers", value: formatNumber(d.followers) }, { label: "Reactions", value: formatNumber(d.reactions) }];
  if (p === "stackoverflow") return [{ label: "Reputation", value: formatNumber(d.reputation) }, { label: "Answers", value: d.answers }, { label: "Questions", value: d.questions }];
  if (p === "producthunt") return [{ label: "Products", value: d.products }, { label: "Upvotes", value: formatNumber(d.upvotes_received) }, { label: "Followers", value: formatNumber(d.followers) }];
  if (p === "dailydev") return [{ label: "Reputation", value: formatNumber(d.reputation) }, { label: "Articles Read", value: formatNumber(d.articles_read) }, { label: "Streak Days", value: d.streak_days }];
  return [];
}

function getTags(d) {
  if (d.top_languages) return d.top_languages;
  if (d.top_tags) return d.top_tags;
  if (d.active_subs) return d.active_subs;
  if (d.top_tag) return [d.top_tag];
  return [];
}

// ── Remove Card ────────────────────────────────────────────────

function removeCard(cardId) {
  const card = document.getElementById(`card-${cardId}`);
  if (card) {
    card.style.opacity = "0";
    card.style.transform = "scale(0.95)";
    card.style.transition = "all 0.2s";
    setTimeout(() => {
      card.remove();
      delete cards[cardId];
      const platform = cardId.split("-")[0];
      const stillActive = Object.keys(cards).some(k => k.startsWith(platform + "-"));
      if (!stillActive) {
        document.querySelectorAll(`.platform-item[data-platform="${platform}"]`).forEach(el => el.classList.remove("active"));
      }
      if (Object.keys(cards).length === 0) {
        const empty = document.createElement("div");
        empty.className = "empty-state";
        empty.id = "emptyState";
        empty.innerHTML = `<div class="empty-icon">📡</div><h3>No profiles loaded</h3><p>Paste a developer profile URL above to get started</p>`;
        cardsGrid.appendChild(empty);
      }
      updateTally();
    }, 200);
  }
}

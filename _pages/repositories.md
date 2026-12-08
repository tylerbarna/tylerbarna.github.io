---
layout: page
permalink: /repositories/
title: software
description: Research code I have written or contribute to.
nav: true
nav_order: 3
---

{% assign prof = site.data.repositories.profile %}
{% assign lang_colors = "TypeScript:#3178c6,Python:#3572a5,Jupyter Notebook:#da5b0b,Rust:#dea584,JavaScript:#f1e05a" | split: "," %}

{% if prof.contributions_12m %}
<section class="sw-dashboard" aria-label="GitHub activity summary">
  <div class="sw-header">
    <dl class="sw-stats">
      {% if prof.merged_prs %}
      <div>
        <dt>merged PRs</dt>
        <dd class="sw-stat-val">{{ prof.merged_prs }}</dd>
      </div>
      {% endif %}
      <div>
        <dt>contributions (12m)</dt>
        <dd class="sw-stat-val">{{ prof.contributions_12m }}</dd>
      </div>
      {% if prof.reviews_12m %}
      <div>
        <dt>reviews (12m)</dt>
        <dd class="sw-stat-val">{{ prof.reviews_12m }}</dd>
      </div>
      {% endif %}
      {% if prof.public_repos %}
      <div>
        <dt>public repos</dt>
        <dd class="sw-stat-val">{{ prof.public_repos }}</dd>
      </div>
      {% endif %}
    </dl>

    <div class="sw-tabs" role="tablist" aria-label="Activity views">
      <button type="button" id="sw-tab-histogram" class="sw-tab" role="tab" aria-selected="true" tabindex="0">Histogram</button>
      <button type="button" id="sw-tab-heatmap" class="sw-tab" role="tab" aria-selected="false" tabindex="-1">Heatmap</button>
    </div>
  </div>

  <div class="sw-visual">
    <div id="sw-panel-histogram" role="tabpanel" aria-labelledby="sw-tab-histogram">
      <div class="sw-panel-bar">
        <div class="sw-gran" role="radiogroup" aria-label="Histogram time granularity">
          <button type="button" class="sw-gran-btn" data-gran="year" role="radio" aria-checked="true" tabindex="0">Year</button>
          <button type="button" class="sw-gran-btn" data-gran="month" role="radio" aria-checked="false" tabindex="-1">Month</button>
          <button type="button" class="sw-gran-btn" data-gran="week" role="radio" aria-checked="false" tabindex="-1">Week</button>
          <button type="button" class="sw-gran-btn" data-gran="day" role="radio" aria-checked="false" tabindex="-1" aria-label="Day of week" title="Day of week">Day</button>
        </div>
        <span id="sw-hist-readout" class="sw-readout"></span>
      </div>
      <svg id="sw-hist-chart" class="sw-hist-svg" viewBox="0 0 560 94" role="img" aria-label="Contributions histogram"></svg>
    </div>

    <div id="sw-panel-heatmap" role="tabpanel" aria-labelledby="sw-tab-heatmap" hidden>
      <div class="sw-panel-bar">
        <span id="sw-hm-readout" class="sw-readout">Hover any day to inspect</span>
        <div class="sw-legend" aria-hidden="true">
          <span>Less</span>
          <span class="sw-swatch sw-swatch-0"></span>
          <span class="sw-swatch sw-swatch-1"></span>
          <span class="sw-swatch sw-swatch-2"></span>
          <span class="sw-swatch sw-swatch-3"></span>
          <span class="sw-swatch sw-swatch-4"></span>
          <span>More</span>
        </div>
      </div>
      <div class="sw-hm-scroll">
        <svg id="sw-hm-svg" class="sw-hm-svg" role="img" aria-label="53-week GitHub contribution calendar"></svg>
      </div>
    </div>
  </div>
</section>
{% endif %}

<div class="sw-grid">
  {% for project in site.data.repositories.projects %}
    {% assign color = "" %}
    {% for pair in lang_colors %}
      {% assign kv = pair | split: ":" %}
      {% if kv[0] == project.language %}{% assign color = kv[1] %}{% endif %}
    {% endfor %}
    <article class="sw-card">
      <div>
        <div class="sw-card-head">
          <h3><a href="https://github.com/{{ project.repo }}">{{ project.name }}</a></h3>
          <span class="sw-role">{{ project.role }}</span>
        </div>
        <p class="sw-card-desc">{{ project.description }}</p>
      </div>
      <div class="sw-card-meta">
        {% if project.merged_prs and project.merged_prs > 0 %}
          <span class="sw-highlight">{{ project.merged_prs }} merged PR{% if project.merged_prs != 1 %}s{% endif %}</span>
        {% elsif project.commits_12m and project.commits_12m > 0 %}
          <span class="sw-highlight">{{ project.commits_12m }} commit{% if project.commits_12m != 1 %}s{% endif %} (12m)</span>
        {% endif %}
        {% if project.pypi and project.pypi_downloads_30d and project.pypi_downloads_30d > 0 %}
          <a href="https://pypi.org/project/{{ project.pypi }}/">{{ project.pypi_downloads_30d }} PyPI/mo</a>
        {% endif %}
        {% if project.language %}
          <span class="repo-lang" style="--lang-color: {{ color }}">{{ project.language }}</span>
        {% endif %}
        {% if project.stars and project.stars > 0 %}
          <span><i class="fa-regular fa-star" aria-hidden="true"></i> {{ project.stars }}<span class="sr-only"> stars</span></span>
        {% endif %}
        {% if project.forks and project.forks > 0 %}
          <span><i class="fa-solid fa-code-fork" aria-hidden="true"></i> {{ project.forks }}<span class="sr-only"> forks</span></span>
        {% endif %}
        {% if project.website %}<a href="{{ project.website }}">site</a>{% endif %}
        {% if project.paper %}<a href="{{ project.paper }}">paper</a>{% endif %}
        {% if project.updated %}<span class="sw-updated">{{ project.updated | date: "%b %Y" }}</span>{% endif %}
      </div>
    </article>
  {% endfor %}
</div>

<p class="sw-more">More repositories on <a href="{{ prof.url }}">GitHub</a>.</p>

{% if prof.contributions_12m %}
<script id="sw-activity-data" type="application/json">
{
  "byYear": {{ prof.contributions_by_year | jsonify }},
  "calendar": {{ prof.calendar | jsonify }}
}
</script>
<script>
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".sw-stat-val").forEach((el) => {
      const n = Number(el.textContent.trim());
      if (Number.isFinite(n)) el.textContent = n.toLocaleString();
    });

    const dataEl = document.getElementById("sw-activity-data");
    if (!dataEl) return;
    let payload;
    try {
      payload = JSON.parse(dataEl.textContent);
    } catch {
      return;
    }

    const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
    const DAY_FULL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
    const NS = "http://www.w3.org/2000/svg";

    // Parse compact calendar strings from _data/repositories.yml
    const cal = payload.calendar || {};
    const levelsGrid = (cal.levels || "").split(";").filter(Boolean).map((w) => w.split("").map(Number));
    const countsGrid = (cal.counts || "").split(";").filter(Boolean).map((w) => w.split(",").map(Number));
    const [sy, sm, sd] = (cal.start || "2025-12-07").split("-").map(Number);
    const startMs = Date.UTC(sy, (sm || 1) - 1, sd || 1);

    // Build Year, Month (rolling 12 months), Week, and Day-of-week series
    const byYear = payload.byYear || {};
    const yearSeries = Object.keys(byYear)
      .sort((a, b) => Number(a) - Number(b))
      .map((y) => ({ label: y, full: y, count: Number(byYear[y]) || 0 }));

    const monthMap = new Map();
    const weekSeries = [];
    const dayTotals = Array(7).fill(0);

    let dayOffset = 0;
    countsGrid.forEach((week) => {
      const weekStart = new Date(startMs + dayOffset * 86400000);
      const wLabel = `${MONTH_NAMES[weekStart.getUTCMonth()]} ${weekStart.getUTCDate()}`;
      let wSum = 0;
      week.forEach((c, di) => {
        const dt = new Date(startMs + dayOffset * 86400000);
        const ym = `${dt.getUTCFullYear()}-${String(dt.getUTCMonth() + 1).padStart(2, "0")}`;
        monthMap.set(ym, (monthMap.get(ym) || 0) + c);
        dayTotals[di] += c;
        wSum += c;
        dayOffset += 1;
      });
      weekSeries.push({
        label: wLabel,
        full: `Week of ${wLabel}`,
        count: wSum,
        month: weekStart.getUTCMonth(),
        year: weekStart.getUTCFullYear(),
      });
    });

    const monthKeys = Array.from(monthMap.keys()).sort().slice(-12);
    const monthSeries = monthKeys.map((ym) => {
      const [yy, mm] = ym.split("-").map(Number);
      const mName = MONTH_NAMES[mm - 1];
      return { label: mName, full: `${mName} ${yy}`, count: monthMap.get(ym) || 0 };
    });

    const daySeries = DAY_NAMES.map((d, i) => ({
      label: d,
      full: DAY_FULL[i],
      count: dayTotals[i],
    }));

    // Accessible Histogram <-> Heatmap tab switcher
    const tabHist = document.getElementById("sw-tab-histogram");
    const tabHeat = document.getElementById("sw-tab-heatmap");
    const panelHist = document.getElementById("sw-panel-histogram");
    const panelHeat = document.getElementById("sw-panel-heatmap");
    const tabs = [
      { btn: tabHist, panel: panelHist },
      { btn: tabHeat, panel: panelHeat },
    ];

    function activateTab(idx, moveFocus) {
      tabs.forEach((item, i) => {
        const active = i === idx;
        item.btn.setAttribute("aria-selected", String(active));
        item.btn.tabIndex = active ? 0 : -1;
        item.panel.hidden = !active;
        if (active && moveFocus) item.btn.focus();
      });
    }

    tabs.forEach((item, idx) => {
      item.btn.addEventListener("click", () => activateTab(idx, false));
      item.btn.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          e.preventDefault();
          activateTab((idx + 1) % tabs.length, true);
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          activateTab((idx - 1 + tabs.length) % tabs.length, true);
        } else if (e.key === "Home") {
          e.preventDefault();
          activateTab(0, true);
        } else if (e.key === "End") {
          e.preventDefault();
          activateTab(tabs.length - 1, true);
        }
      });
    });

    // Histogram rendering & granularity radiogroup
    const histSvg = document.getElementById("sw-hist-chart");
    const histReadout = document.getElementById("sw-hist-readout");
    const granButtons = Array.from(document.querySelectorAll(".sw-gran-btn"));

    function fmtCount(item) {
      const unit = item.count === 1 ? "contribution" : "contributions";
      return `${item.full} · ${item.count.toLocaleString()} ${unit}`;
    }

    function renderHistogram(gran) {
      const series =
        gran === "year" ? yearSeries :
        gran === "month" ? monthSeries :
        gran === "week" ? weekSeries :
        daySeries;

      histSvg.replaceChildren();
      if (!series.length) return;

      const isWeek = gran === "week";
      const maxVal = Math.max(...series.map((d) => d.count), 1);
      let peakIdx = 0;
      series.forEach((d, i) => {
        if (d.count > series[peakIdx].count) peakIdx = i;
      });
      const defaultText = fmtCount(series[peakIdx]);
      histReadout.textContent = defaultText;

      const topPad = isWeek ? 8 : 16;
      const baseLineY = 74;
      const chartH = baseLineY - topPad;
      const colW = 560 / series.length;
      const barW = isWeek ? Math.max(4, Math.floor(colW * 0.72)) : Math.min(48, Math.floor(colW * 0.62));

      const axis = document.createElementNS(NS, "line");
      axis.setAttribute("x1", "6");
      axis.setAttribute("x2", "554");
      axis.setAttribute("y1", String(baseLineY));
      axis.setAttribute("y2", String(baseLineY));
      axis.setAttribute("stroke", "var(--global-divider-color)");
      axis.setAttribute("stroke-width", "1");
      histSvg.appendChild(axis);

      let monthTickCount = 0;
      let lastTickMonth = -1;

      series.forEach((d, idx) => {
        const h = d.count === 0 ? 2 : Math.max(3, Math.round((d.count / maxVal) * chartH));
        const x = Math.round(idx * colW + (colW - barW) / 2);
        const y = baseLineY - h;
        const isPeak = idx === peakIdx;

        const g = document.createElementNS(NS, "g");
        g.setAttribute("tabindex", "0");
        g.setAttribute("role", "button");
        g.setAttribute("aria-label", fmtCount(d));

        const rect = document.createElementNS(NS, "rect");
        rect.setAttribute("x", String(x));
        rect.setAttribute("y", String(y));
        rect.setAttribute("width", String(barW));
        rect.setAttribute("height", String(h));
        rect.setAttribute("rx", isWeek ? "1.5" : "3");
        rect.setAttribute("fill", "var(--global-theme-color)");
        rect.setAttribute("opacity", isPeak ? "1" : "0.62");
        rect.classList.add("sw-bar");
        g.appendChild(rect);

        if (!isWeek) {
          const valLabel = document.createElementNS(NS, "text");
          valLabel.setAttribute("x", String(x + barW / 2));
          valLabel.setAttribute("y", String(y - 4));
          valLabel.setAttribute("text-anchor", "middle");
          valLabel.setAttribute("font-size", "12");
          valLabel.setAttribute("fill", "var(--global-text-color-light)");
          valLabel.style.fontVariantNumeric = "tabular-nums";
          valLabel.textContent = d.count.toLocaleString();
          g.appendChild(valLabel);

          const xLabel = document.createElementNS(NS, "text");
          xLabel.setAttribute("x", String(x + barW / 2));
          xLabel.setAttribute("y", "91");
          xLabel.setAttribute("text-anchor", "middle");
          xLabel.setAttribute("font-size", "12");
          xLabel.setAttribute("fill", "var(--global-text-color-light)");
          xLabel.textContent = d.label;
          g.appendChild(xLabel);
        } else if (d.month !== lastTickMonth && idx > 0 && idx < series.length - 2) {
          lastTickMonth = d.month;
          monthTickCount += 1;
          if (monthTickCount % 2 === 1) {
            const xLabel = document.createElementNS(NS, "text");
            xLabel.setAttribute("x", String(x));
            xLabel.setAttribute("y", "91");
            xLabel.setAttribute("text-anchor", "start");
            xLabel.setAttribute("font-size", "12");
            xLabel.setAttribute("fill", "var(--global-text-color-light)");
            xLabel.textContent = MONTH_NAMES[d.month];
            g.appendChild(xLabel);
          }
        } else if (idx === 0) {
          lastTickMonth = d.month;
        }

        const show = () => {
          histReadout.textContent = fmtCount(d);
          histSvg.querySelectorAll(".sw-bar").forEach((r) => r.setAttribute("opacity", "0.28"));
          rect.setAttribute("opacity", "1");
        };
        const reset = () => {
          histReadout.textContent = defaultText;
          histSvg.querySelectorAll(".sw-bar").forEach((r, i) => {
            r.setAttribute("opacity", i === peakIdx ? "1" : "0.62");
          });
        };

        g.addEventListener("mouseenter", show);
        g.addEventListener("focus", show);
        g.addEventListener("mouseleave", reset);
        g.addEventListener("blur", reset);

        histSvg.appendChild(g);
      });
    }

    function activateGran(idx, moveFocus) {
      granButtons.forEach((b, i) => {
        const active = i === idx;
        b.setAttribute("aria-checked", String(active));
        b.tabIndex = active ? 0 : -1;
        if (active && moveFocus) b.focus();
      });
      renderHistogram(granButtons[idx].dataset.gran);
    }

    granButtons.forEach((btn, idx) => {
      btn.addEventListener("click", () => activateGran(idx, false));
      btn.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          e.preventDefault();
          activateGran((idx + 1) % granButtons.length, true);
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          activateGran((idx - 1 + granButtons.length) % granButtons.length, true);
        } else if (e.key === "Home") {
          e.preventDefault();
          activateGran(0, true);
        } else if (e.key === "End") {
          e.preventDefault();
          activateGran(granButtons.length - 1, true);
        }
      });
    });

    renderHistogram("year");

    // 53-week GitHub Contribution Heatmap
    (function renderHeatmap() {
      const svg = document.getElementById("sw-hm-svg");
      const readout = document.getElementById("sw-hm-readout");
      if (!svg || !levelsGrid.length) return;

      const cell = 9;
      const gap = 2;
      const step = cell + gap;
      const topPad = 16;
      const w = levelsGrid.length * step - gap;
      const h = topPad + 7 * step - gap;
      svg.setAttribute("viewBox", `0 0 ${w} ${h}`);

      const supportsMix = typeof CSS !== "undefined" && CSS.supports && CSS.supports("color", "color-mix(in oklab, red, blue)");
      const levelFills = supportsMix
        ? [
            "var(--global-card-bg-color)",
            "color-mix(in oklab, var(--global-theme-color) 28%, transparent)",
            "color-mix(in oklab, var(--global-theme-color) 52%, transparent)",
            "color-mix(in oklab, var(--global-theme-color) 76%, transparent)",
            "var(--global-theme-color)",
          ]
        : [
            "var(--global-card-bg-color)",
            "var(--global-theme-color)",
            "var(--global-theme-color)",
            "var(--global-theme-color)",
            "var(--global-theme-color)",
          ];
      const levelOpacities = ["1", "0.28", "0.52", "0.76", "1"];

      let offset = 0;
      let lastMonth = -1;

      levelsGrid.forEach((week, wi) => {
        const weekStart = new Date(startMs + offset * 86400000);
        const m = weekStart.getUTCMonth();
        if (m !== lastMonth && wi > 0 && wi < levelsGrid.length - 1) {
          const mLabel = document.createElementNS(NS, "text");
          mLabel.setAttribute("x", String(wi * step));
          mLabel.setAttribute("y", "11");
          mLabel.setAttribute("font-size", "12");
          mLabel.setAttribute("fill", "var(--global-text-color-light)");
          mLabel.textContent = MONTH_NAMES[m];
          svg.appendChild(mLabel);
          lastMonth = m;
        } else if (wi === 0) {
          lastMonth = m;
        }

        week.forEach((lvl, di) => {
          const count = (countsGrid[wi] && countsGrid[wi][di]) || 0;
          const dt = new Date(startMs + offset * 86400000);
          const iso = dt.toISOString().slice(0, 10);
          offset += 1;

          const rect = document.createElementNS(NS, "rect");
          rect.setAttribute("x", String(wi * step));
          rect.setAttribute("y", String(topPad + di * step));
          rect.setAttribute("width", String(cell));
          rect.setAttribute("height", String(cell));
          rect.setAttribute("rx", "2");
          rect.setAttribute("fill", levelFills[lvl] || levelFills[0]);
          if (!supportsMix && lvl > 0 && lvl < 4) {
            rect.setAttribute("fill-opacity", levelOpacities[lvl]);
          }
          if (lvl === 0) {
            rect.setAttribute("stroke", "var(--global-divider-color)");
            rect.setAttribute("stroke-width", "0.6");
          }
          rect.setAttribute("tabindex", "0");
          rect.setAttribute("aria-label", `${iso}: ${count} contributions`);
          rect.classList.add("sw-hm-cell");

          const unit = count === 1 ? "contribution" : "contributions";
          const show = () => {
            readout.textContent = `${iso} · ${count} ${unit}`;
          };
          rect.addEventListener("mouseenter", show);
          rect.addEventListener("focus", show);

          svg.appendChild(rect);
        });
      });
    })();
  });
</script>
{% endif %}

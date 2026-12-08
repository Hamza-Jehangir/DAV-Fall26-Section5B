/**
 * CityLight Public Citizen Explorer (Stage 3)
 * ===========================================
 * Implements a keyed Data-Join controller (CREATE / UPDATE / REMOVE)
 * for SVG feeder nodes, linked 12-month history bars, and DOM feeder cards.
 */

(function () {
  const DATA = window.CITYLIGHT_DATA;
  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = {
    mode: "current",      // "current" | "expected"
    eff: "mid",           // "low" | "mid" | "high"
    region: "ALL",        // "ALL" | "Central" | "Industrial" | "Suburban" | "Rural"
    status: "ALL",        // "ALL" | "SELECTED" | "NOT_SELECTED"
    search: "",
    sortBy: "priority",
    selectedFeederId: "F35" // Start on Brick Kiln Feeder (Rural) or user-clicked feeder
  };

  // Helper: get metric values for a feeder under current vs expected + low/mid/high
  function getFeederView(f) {
    if (state.mode === "current") {
      return {
        ...f,
        vLoss: f.unbilled_loss_pct,
        vColl: f.collection_efficiency_pct,
        vOut: f.outage_hours,
        vOver: f.overload_outage_hours
      };
    }
    const suf = "_" + state.eff;
    const hrsCut = f["exp_hrs_cut_" + state.eff] || 0;
    return {
      ...f,
      vLoss: f["expected_loss_pct" + suf],
      vColl: f["expected_collection_pct" + suf],
      vOut: f["expected_outage_hours" + suf],
      vOver: Math.max(0, f.overload_outage_hours - hrsCut)
    };
  }

  function getFilteredFeeders() {
    const q = state.search.trim().toLowerCase();
    const list = DATA.feeders
      .map(getFeederView)
      .filter(f => (state.region === "ALL" ? true : f.region === state.region))
      .filter(f => {
        if (state.status === "SELECTED") return f.selected;
        if (state.status === "NOT_SELECTED") return !f.selected;
        return true;
      })
      .filter(f => (q ? f.feeder_name.toLowerCase().includes(q) || f.feeder_id.toLowerCase().includes(q) || f.region.toLowerCase().includes(q) : true));

    list.sort((a, b) => {
      if (state.sortBy === "loss") return b.vLoss - a.vLoss;
      if (state.sortBy === "collection") return a.vColl - b.vColl;
      if (state.sortBy === "outages") return b.vOut - a.vOut;
      if (state.sortBy === "consumers") return b.consumer_count - a.consumer_count;
      return b.composite_priority_score - a.composite_priority_score;
    });
    return list;
  }

  // -------------------------------------------------------------------------
  // Explicit Keyed Data-Join Engine: CREATE / UPDATE / REMOVE
  // -------------------------------------------------------------------------
  function reconcileKeyedElements({ container, items, keyFn, createEl, updateEl, exitEl }) {
    const existingMap = new Map();
    Array.from(container.children).forEach(el => {
      const k = el.getAttribute("data-key");
      if (k && !el.classList.contains("exiting")) existingMap.set(k, el);
    });

    const nextKeys = new Set(items.map(keyFn));
    let created = 0, updated = 0, removed = 0;

    // 1. REMOVE (Exit elements no longer in filtered dataset)
    existingMap.forEach((el, k) => {
      if (!nextKeys.has(k)) {
        removed++;
        exitEl(el);
      }
    });

    // 2. CREATE (Enter) & UPDATE (Existing)
    items.forEach(item => {
      const k = keyFn(item);
      let el = existingMap.get(k);
      if (!el) {
        created++;
        el = createEl(item);
        el.setAttribute("data-key", k);
        container.appendChild(el);
        // Trigger transition on next animation frame
        requestAnimationFrame(() => updateEl(el, item, true));
      } else {
        updated++;
        updateEl(el, item, false);
      }
    });

    return { created, updated, removed };
  }

  // -------------------------------------------------------------------------
  // Chart 1: All-40 Feeders Multi-Metric Comparison SVG (Bubble Scatter)
  // -------------------------------------------------------------------------
  const chartCfg = { w: 700, h: 430, padL: 58, padR: 24, padT: 22, padB: 48 };
  let chartScaffoldReady = false;

  function ensureChartScaffold() {
    if (chartScaffoldReady) return;
    const svg = document.getElementById("bubbleChart");
    const { w, h, padL, padR, padT, padB } = chartCfg;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const xScale = v => padL + (v / 40) * plotW;         // 0% to 40% unbilled loss
    const yScale = v => padT + (1 - (v - 60) / 40) * plotH; // 60% to 100% payment recovery

    const grid = document.createElementNS(SVG_NS, "g");
    grid.setAttribute("class", "grid-layer");

    // X gridlines (0..40%)
    [0, 10, 20, 30, 40].forEach(val => {
      const x = xScale(val);
      const line = document.createElementNS(SVG_NS, "line");
      line.setAttribute("x1", x); line.setAttribute("x2", x);
      line.setAttribute("y1", padT); line.setAttribute("y2", h - padB);
      line.setAttribute("stroke", "#e2e8f0");
      grid.appendChild(line);

      const txt = document.createElementNS(SVG_NS, "text");
      txt.setAttribute("x", x); txt.setAttribute("y", h - padB + 16);
      txt.setAttribute("text-anchor", "middle");
      txt.setAttribute("fill", "#64748b"); txt.setAttribute("font-size", "11");
      txt.textContent = val + "%";
      grid.appendChild(txt);
    });

    // Y gridlines (60..100%)
    [60, 70, 80, 90, 100].forEach(val => {
      const y = yScale(val);
      const line = document.createElementNS(SVG_NS, "line");
      line.setAttribute("x1", padL); line.setAttribute("x2", w - padR);
      line.setAttribute("y1", y); line.setAttribute("y2", y);
      line.setAttribute("stroke", "#e2e8f0");
      grid.appendChild(line);

      const txt = document.createElementNS(SVG_NS, "text");
      txt.setAttribute("x", padL - 8); txt.setAttribute("y", y + 4);
      txt.setAttribute("text-anchor", "end");
      txt.setAttribute("fill", "#64748b"); txt.setAttribute("font-size", "11");
      txt.textContent = val + "%";
      grid.appendChild(txt);
    });

    // Axis titles
    const xLbl = document.createElementNS(SVG_NS, "text");
    xLbl.setAttribute("x", padL + plotW / 2); xLbl.setAttribute("y", h - 10);
    xLbl.setAttribute("text-anchor", "middle"); xLbl.setAttribute("fill", "#334155");
    xLbl.setAttribute("font-size", "12"); xLbl.setAttribute("font-weight", "700");
    xLbl.textContent = "Unbilled Energy Losses (%)  →  Worse to the Right";
    grid.appendChild(xLbl);

    const yLbl = document.createElementNS(SVG_NS, "text");
    yLbl.setAttribute("transform", `translate(16, ${padT + plotH / 2}) rotate(-90)`);
    yLbl.setAttribute("text-anchor", "middle"); yLbl.setAttribute("fill", "#334155");
    yLbl.setAttribute("font-size", "12"); yLbl.setAttribute("font-weight", "700");
    yLbl.textContent = "Bill Payment Recovery (%)  ↑  Better Upward";
    grid.appendChild(yLbl);

    // Quadrant callout
    const qNote = document.createElementNS(SVG_NS, "text");
    qNote.setAttribute("x", w - padR - 6); qNote.setAttribute("y", h - padB - 8);
    qNote.setAttribute("text-anchor", "end"); qNote.setAttribute("fill", "#94a3b8");
    qNote.setAttribute("font-size", "10");
    qNote.textContent = "Bottom-Right = High Losses & Low Payment Recovery";
    grid.appendChild(qNote);

    const nodeLayer = document.createElementNS(SVG_NS, "g");
    nodeLayer.setAttribute("id", "feederNodesLayer");

    svg.appendChild(grid);
    svg.appendChild(nodeLayer);
    chartScaffoldReady = true;
  }

  function renderBubbleChart(visibleFeeders) {
    ensureChartScaffold();
    const layer = document.getElementById("feederNodesLayer");
    const { w, h, padL, padR, padT, padB } = chartCfg;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const xScale = v => padL + (Math.min(40, Math.max(0, v)) / 40) * plotW;
    const yScale = v => padT + (1 - (Math.min(100, Math.max(60, v)) - 60) / 40) * plotH;
    const rScale = c => 6 + ((c - 400) / (2725 - 400)) * 13; // 6px..19px proportional to consumer count
    const colorForOutage = hrs => (hrs > 95 ? "#dc2626" : hrs >= 60 ? "#d97706" : "#16a34a");

    const stats = reconcileKeyedElements({
      container: layer,
      items: visibleFeeders,
      keyFn: f => f.feeder_id,
      createEl: f => {
        const g = document.createElementNS(SVG_NS, "g");
        g.setAttribute("class", "feeder-node");
        g.style.opacity = "0";

        const ring = document.createElementNS(SVG_NS, "circle");
        ring.setAttribute("class", "sel-ring");
        ring.setAttribute("fill", "none");
        ring.setAttribute("cx", xScale(f.vLoss));
        ring.setAttribute("cy", yScale(f.vColl));
        ring.setAttribute("r", "0");

        const c = document.createElementNS(SVG_NS, "circle");
        c.setAttribute("class", "main-circle");
        c.setAttribute("cx", xScale(f.vLoss));
        c.setAttribute("cy", yScale(f.vColl));
        c.setAttribute("r", "0");

        const lbl = document.createElementNS(SVG_NS, "text");
        lbl.setAttribute("class", "node-lbl");
        lbl.setAttribute("font-size", "9.5");
        lbl.setAttribute("font-weight", "700");
        lbl.setAttribute("fill", "#0f172a");

        const title = document.createElementNS(SVG_NS, "title");
        g.appendChild(ring);
        g.appendChild(c);
        g.appendChild(lbl);
        g.appendChild(title);

        g.addEventListener("click", () => {
          state.selectedFeederId = f.feeder_id;
          renderAll();
        });
        return g;
      },
      updateEl: (g, f) => {
        const cx = xScale(f.vLoss);
        const cy = yScale(f.vColl);
        const r = rScale(f.consumer_count);
        const isActive = f.feeder_id === state.selectedFeederId;

        g.style.opacity = "1";
        const c = g.querySelector(".main-circle");
        c.setAttribute("cx", cx);
        c.setAttribute("cy", cy);
        c.setAttribute("r", r);
        c.setAttribute("fill", colorForOutage(f.vOut));
        c.setAttribute("fill-opacity", isActive ? "0.95" : "0.78");
        c.setAttribute("stroke", isActive ? "#0f172a" : "#ffffff");
        c.setAttribute("stroke-width", isActive ? "2.5" : "1.2");

        const ring = g.querySelector(".sel-ring");
        ring.setAttribute("cx", cx);
        ring.setAttribute("cy", cy);
        ring.setAttribute("r", r + 4);
        ring.setAttribute("stroke", f.selected ? "#1e3a8a" : "transparent");
        ring.setAttribute("stroke-width", f.selected ? "2.4" : "0");
        ring.setAttribute("stroke-dasharray", f.selected ? "none" : "0");

        const lbl = g.querySelector(".node-lbl");
        lbl.setAttribute("x", cx + r + 4);
        lbl.setAttribute("y", cy + 3);
        lbl.textContent = (f.selected || isActive) ? f.feeder_name.replace(" Feeder", "") : "";
        lbl.style.opacity = (f.selected || isActive) ? "1" : "0";

        g.querySelector("title").textContent =
          `${f.feeder_name} (${f.region})\n` +
          `Consumers: ${f.consumer_count.toLocaleString()}\n` +
          `Losses: ${f.vLoss.toFixed(1)}% | Payment Recovery: ${f.vColl.toFixed(1)}%\n` +
          `Outages: ${f.vOut.toFixed(1)}h (Overload: ${f.vOver.toFixed(1)}h)\n` +
          `2026 Plan: ${f.selected ? f.options + " (Rs " + f.invest_cost_rs_m + "M)" : "Not selected in Rs 70M cap"}`;
      },
      exitEl: g => {
        g.classList.add("exiting");
        g.style.opacity = "0";
        const c = g.querySelector(".main-circle");
        const ring = g.querySelector(".sel-ring");
        if (c) c.setAttribute("r", "0");
        if (ring) ring.setAttribute("r", "0");
        setTimeout(() => { if (g.parentNode) g.remove(); }, 460);
      }
    });

    document.getElementById("joinTelemetry").textContent =
      `DOM/SVG Element Lifecycle (${state.mode.toUpperCase()}): ${stats.created} created · ${stats.updated} updated · ${stats.removed} removed · ${visibleFeeders.length} active`;
  }

  // -------------------------------------------------------------------------
  // Chart 2: Summary KPI Strip (Animated Numbers)
  // -------------------------------------------------------------------------
  function renderSummaryStrip(visibleFeeders) {
    const totCons = visibleFeeders.reduce((a, b) => a + b.consumer_count, 0);
    const avgLoss = visibleFeeders.length ? visibleFeeders.reduce((a, b) => a + b.vLoss, 0) / visibleFeeders.length : 0;
    const avgColl = visibleFeeders.length ? visibleFeeders.reduce((a, b) => a + b.vColl, 0) / visibleFeeders.length : 0;
    const totOut = visibleFeeders.reduce((a, b) => a + b.vOut, 0);
    const selCnt = visibleFeeders.filter(f => f.selected).length;
    const invM = visibleFeeders.reduce((a, b) => a + b.invest_cost_rs_m, 0);

    const cards = [
      { k: "Feeders Shown", v: `${visibleFeeders.length} / 40`, s: `${selCnt} selected (Rs ${invM.toFixed(0)}M)` },
      { k: "Households & Businesses", v: totCons.toLocaleString(), s: "Consumers in current view" },
      { k: state.mode === "current" ? "Avg Unbilled Loss" : "Expected Unbilled Loss", v: avgLoss.toFixed(1) + "%", s: state.mode === "current" ? "2025 cleaned baseline" : `With ${state.eff} effectiveness` },
      { k: state.mode === "current" ? "Avg Payment Recovery" : "Expected Payment Recovery", v: avgColl.toFixed(1) + "%", s: "Share of billed rupees paid" },
      { k: state.mode === "current" ? "Total Outage Hours" : "Expected Outage Hours", v: totOut.toFixed(0) + " hrs", s: state.mode === "current" ? "Across shown feeders" : "After transformer upgrades" }
    ];
    document.getElementById("summaryStrip").innerHTML = cards.map(c =>
      `<div class="sum-card"><div class="k">${c.k}</div><div class="v">${c.v}</div><div class="s">${c.s}</div></div>`
    ).join("");
  }

  // -------------------------------------------------------------------------
  // Chart 3: Linked Feeder Story & 12-Month History SVGs
  // -------------------------------------------------------------------------
  function renderLinkedDetail() {
    const rawF = DATA.feeders.find(f => f.feeder_id === state.selectedFeederId) || DATA.feeders[0];
    const f = getFeederView(rawF);

    let badgeCls = "not", badgeTxt = "Phase 2 / Monitoring";
    if (f.selected) { badgeCls = "sel"; badgeTxt = `Selected for 2026 Plan · ${f.options} (Rs ${f.invest_cost_rs_m}M)`; }
    else if (f.pre_memo_selected) { badgeCls = "deferred"; badgeTxt = "Deferred After Rs 30M Budget Cut & Rural Meter Fix"; }

    document.getElementById("feederStoryBox").innerHTML = `
      <span class="story-badge ${badgeCls}">${badgeTxt}</span>
      <h2 style="margin:2px 0 4px;">${f.feeder_name} (${f.feeder_id} · ${f.region})</h2>
      <p class="hint" style="margin-bottom:8px;">Serves <strong>${f.consumer_count.toLocaleString()}</strong> ${f.consumer_types} consumers · Transformer capacity: ${f.effective_capacity_kw} kW</p>
      <p style="font-size:0.88rem;margin:0 0 8px;">${f.citizen_explanation}</p>
      <div class="story-metrics">
        <div class="sm-box">Unbilled Energy Loss<strong>${f.vLoss.toFixed(1)}%</strong>${state.mode === "expected" && f.selected ? `<span class="hint">was ${f.unbilled_loss_pct.toFixed(1)}%</span>` : ""}</div>
        <div class="sm-box">Bill Payment Recovery<strong>${f.vColl.toFixed(1)}%</strong>${state.mode === "expected" && f.selected ? `<span class="hint">was ${f.collection_efficiency_pct.toFixed(1)}%</span>` : ""}</div>
        <div class="sm-box">Annual Outage Hours<strong>${f.vOut.toFixed(1)} hrs</strong>${state.mode === "expected" && f.selected ? `<span class="hint">was ${f.outage_hours.toFixed(1)} hrs</span>` : ""}</div>
        <div class="sm-box">Peak Summer Load<strong>${f.peak_loading_pct.toFixed(1)}%</strong><span class="hint">${f.months_over_95_load} mos ≥95% load</span></div>
      </div>
      ${f.field_note_status ? `<div class="hint" style="color:#92400e;background:#fffbeb;padding:6px 9px;border-radius:6px;border:1px solid #fde68a;">Note: ${f.field_note_status}</div>` : ""}
    `;

    // Linked 12-month Energy & Outage history using keyed join on month
    const mRows = DATA.monthly.filter(m => m.feeder_id === f.feeder_id).sort((a, b) => a.month.localeCompare(b.month));
    renderHistoryBars("historyEnergySvg", mRows, "energy", f);
    renderHistoryBars("historyOutageSvg", mRows, "outage", f);
  }

  function renderHistoryBars(svgId, mRows, kind, feederView) {
    const svg = document.getElementById(svgId);
    let layer = svg.querySelector(".hist-layer");
    if (!layer) {
      svg.innerHTML = "";
      layer = document.createElementNS(SVG_NS, "g");
      layer.setAttribute("class", "hist-layer");
      const base = document.createElementNS(SVG_NS, "line");
      base.setAttribute("x1", "42"); base.setAttribute("x2", "505");
      base.setAttribute("y1", kind === "energy" ? "150" : "140");
      base.setAttribute("y2", kind === "energy" ? "150" : "140");
      base.setAttribute("stroke", "#cbd5e1");
      const title = document.createElementNS(SVG_NS, "text");
      title.setAttribute("class", "hist-title");
      title.setAttribute("x", "42"); title.setAttribute("y", "14");
      title.setAttribute("font-size", "10.5"); title.setAttribute("fill", "#475569"); title.setAttribute("font-weight", "600");
      svg.appendChild(base);
      svg.appendChild(title);
      svg.appendChild(layer);
    }

    const baseY = kind === "energy" ? 150 : 140;
    const plotH = kind === "energy" ? 122 : 112;
    const bw = (505 - 42) / 12;

    const maxVal = kind === "energy"
      ? Math.max(100, ...mRows.map(m => m.supplied_kwh / 1000)) * 1.1
      : Math.max(8, ...mRows.map(m => m.outage_hours)) * 1.15;

    svg.querySelector(".hist-title").textContent = kind === "energy"
      ? `Monthly Supplied (Blue) vs Billed (Teal) MWh — Max ${maxVal.toFixed(0)} MWh`
      : `Monthly Total Outage Hours (Slate) & Overload Hours (Amber) — Max ${maxVal.toFixed(1)} hrs`;

    // Adjust expected bars smoothly if in "expected" mode
    const lossMult = (state.mode === "expected" && feederView.unbilled_loss_pct > 0)
      ? (1 - feederView.vLoss / 100) / (1 - feederView.unbilled_loss_pct / 100)
      : 1;
    const ovCutFrac = (state.mode === "expected" && feederView.overload_outage_hours > 0)
      ? feederView.vOver / feederView.overload_outage_hours
      : 1;

    reconcileKeyedElements({
      container: layer,
      items: mRows.map((m, idx) => ({ ...m, idx })),
      keyFn: m => m.month,
      createEl: m => {
        const g = document.createElementNS(SVG_NS, "g");
        const r1 = document.createElementNS(SVG_NS, "rect");
        r1.setAttribute("class", "bar-1");
        r1.style.transition = "y 0.55s ease, height 0.55s ease";
        const r2 = document.createElementNS(SVG_NS, "rect");
        r2.setAttribute("class", "bar-2");
        r2.style.transition = "y 0.55s ease, height 0.55s ease";
        const lbl = document.createElementNS(SVG_NS, "text");
        lbl.setAttribute("class", "m-lbl");
        lbl.setAttribute("font-size", "9.5"); lbl.setAttribute("fill", "#64748b");
        lbl.setAttribute("text-anchor", "middle");
        const tt = document.createElementNS(SVG_NS, "title");
        g.appendChild(r1); g.appendChild(r2); g.appendChild(lbl); g.appendChild(tt);
        return g;
      },
      updateEl: (g, m) => {
        const x = 44 + m.idx * bw;
        const r1 = g.querySelector(".bar-1");
        const r2 = g.querySelector(".bar-2");
        const lbl = g.querySelector(".m-lbl");

        if (kind === "energy") {
          const sup = m.supplied_kwh / 1000;
          const bil = Math.min(sup, (m.billed_kwh / 1000) * lossMult);
          const h1 = (sup / maxVal) * plotH;
          const h2 = (bil / maxVal) * plotH;
          r1.setAttribute("x", x); r1.setAttribute("width", bw * 0.42);
          r1.setAttribute("y", baseY - h1); r1.setAttribute("height", h1); r1.setAttribute("fill", "#93c5fd"); r1.setAttribute("rx", "2");
          r2.setAttribute("x", x + bw * 0.44); r2.setAttribute("width", bw * 0.42);
          r2.setAttribute("y", baseY - h2); r2.setAttribute("height", h2); r2.setAttribute("fill", "#0d9488"); r2.setAttribute("rx", "2");
          g.querySelector("title").textContent = `${m.month}: Supplied ${sup.toFixed(1)} MWh, Billed ${bil.toFixed(1)} MWh, Loading ${m.loading_pct.toFixed(1)}%`;
        } else {
          const ov = m.overload_hours * ovCutFrac;
          const tot = Math.max(0, m.outage_hours - (m.overload_hours - ov));
          const h1 = (tot / maxVal) * plotH;
          const h2 = (ov / maxVal) * plotH;
          r1.setAttribute("x", x + 2); r1.setAttribute("width", bw * 0.72);
          r1.setAttribute("y", baseY - h1); r1.setAttribute("height", h1); r1.setAttribute("fill", "#94a3b8"); r1.setAttribute("rx", "2");
          r2.setAttribute("x", x + 2); r2.setAttribute("width", bw * 0.72);
          r2.setAttribute("y", baseY - h2); r2.setAttribute("height", h2); r2.setAttribute("fill", "#f59e0b"); r2.setAttribute("rx", "2");
          g.querySelector("title").textContent = `${m.month}: Total Outages ${tot.toFixed(1)}h (Overload ${ov.toFixed(1)}h)`;
        }
        lbl.setAttribute("x", x + bw * 0.42);
        lbl.setAttribute("y", baseY + 14);
        lbl.textContent = m.month.slice(5);
      },
      exitEl: g => g.remove()
    });
  }

  // -------------------------------------------------------------------------
  // Chart 4: Feeder Scorecards Grid (Controlled Create / Update / Remove)
  // -------------------------------------------------------------------------
  function renderFeederCards(visibleFeeders) {
    document.getElementById("visibleCount").textContent = visibleFeeders.length;
    const grid = document.getElementById("feederCards");

    reconcileKeyedElements({
      container: grid,
      items: visibleFeeders,
      keyFn: f => f.feeder_id,
      createEl: f => {
        const div = document.createElement("div");
        div.className = "f-card entering";
        div.innerHTML = `
          <div class="f-card-top">
            <span class="f-card-title"></span>
            <span class="story-badge"></span>
          </div>
          <div class="f-card-meta"></div>
          <div class="mini-bar-row"><span>Losses</span><div class="mini-track"><div class="mini-fill loss-fill"></div></div><strong class="loss-val"></strong></div>
          <div class="mini-bar-row"><span>Paid Bills</span><div class="mini-track"><div class="mini-fill coll-fill"></div></div><strong class="coll-val"></strong></div>
          <div class="mini-bar-row"><span>Outages</span><div class="mini-track"><div class="mini-fill out-fill"></div></div><strong class="out-val"></strong></div>
        `;
        div.addEventListener("click", () => {
          state.selectedFeederId = f.feeder_id;
          renderAll();
        });
        return div;
      },
      updateEl: (div, f) => {
        div.classList.remove("entering");
        div.classList.toggle("active", f.feeder_id === state.selectedFeederId);
        div.querySelector(".f-card-title").textContent = `${f.feeder_id} · ${f.feeder_name}`;

        const b = div.querySelector(".story-badge");
        b.className = "story-badge " + (f.selected ? "sel" : (f.pre_memo_selected ? "deferred" : "not"));
        b.textContent = f.selected ? "2026 Plan" : (f.pre_memo_selected ? "Deferred" : "Phase 2");

        div.querySelector(".f-card-meta").textContent = `${f.region} · ${f.consumer_count.toLocaleString()} consumers · Priority ${f.composite_priority_score.toFixed(0)}/100`;

        const lFill = div.querySelector(".loss-fill");
        lFill.style.width = Math.min(100, (f.vLoss / 40) * 100) + "%";
        lFill.style.backgroundColor = f.vLoss > 25 ? "#dc2626" : f.vLoss > 15 ? "#d97706" : "#16a34a";
        div.querySelector(".loss-val").textContent = f.vLoss.toFixed(1) + "%";

        const cFill = div.querySelector(".coll-fill");
        cFill.style.width = Math.min(100, f.vColl) + "%";
        cFill.style.backgroundColor = f.vColl < 80 ? "#dc2626" : f.vColl < 88 ? "#d97706" : "#16a34a";
        div.querySelector(".coll-val").textContent = f.vColl.toFixed(1) + "%";

        const oFill = div.querySelector(".out-fill");
        oFill.style.width = Math.min(100, (f.vOut / 160) * 100) + "%";
        oFill.style.backgroundColor = f.vOut > 95 ? "#dc2626" : f.vOut >= 60 ? "#d97706" : "#16a34a";
        div.querySelector(".out-val").textContent = f.vOut.toFixed(0) + "h";

        // Maintain sorted visual order
        grid.appendChild(div);
      },
      exitEl: div => {
        div.classList.add("exiting");
        setTimeout(() => { if (div.parentNode) div.remove(); }, 350);
      }
    });
  }

  function renderAll() {
    const visible = getFilteredFeeders();
    if (visible.length && !visible.some(f => f.feeder_id === state.selectedFeederId)) {
      state.selectedFeederId = visible[0].feeder_id;
    }
    renderSummaryStrip(visible);
    renderBubbleChart(visible);
    renderLinkedDetail();
    renderFeederCards(visible);
  }

  // Event bindings
  document.querySelectorAll(".pill-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      state.mode = btn.dataset.mode;
      document.querySelectorAll(".pill-btn").forEach(b => b.classList.toggle("active", b === btn));
      renderAll();
    });
  });

  document.querySelectorAll(".eff-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      state.eff = btn.dataset.eff;
      document.querySelectorAll(".eff-btn").forEach(b => b.classList.toggle("active", b === btn));
      if (state.mode === "current") {
        state.mode = "expected";
        document.getElementById("btnCurrent").classList.remove("active");
        document.getElementById("btnExpected").classList.add("active");
      }
      renderAll();
    });
  });

  document.getElementById("filterRegion").addEventListener("change", e => { state.region = e.target.value; renderAll(); });
  document.getElementById("filterStatus").addEventListener("change", e => { state.status = e.target.value; renderAll(); });
  document.getElementById("searchInput").addEventListener("input", e => { state.search = e.target.value; renderAll(); });
  document.getElementById("sortBy").addEventListener("change", e => { state.sortBy = e.target.value; renderAll(); });

  renderAll();
})();

(() => {
  "use strict";

  const DATA = window.REVIEW_DATA;
  if (!DATA || !Array.isArray(DATA.candidates)) {
    document.body.innerHTML = "<p style='padding:2rem'>review_data.js 未加载。</p>";
    return;
  }

  const STORAGE_KEY = "deep-evidence-sft-review/v1";
  const STATUS = {
    pending: "未审核",
    pass: "通过",
    needs_change: "需修改",
    exclude: "排除",
  };
  const STATUS_CLASS = {
    pending: "status-pending",
    pass: "status-pass",
    needs_change: "status-needs_change",
    exclude: "status-exclude",
  };
  const ASSET_LABELS = {
    trufor: "TruFor",
    pim: "PIM",
    probe: "PROBE",
  };

  let state = loadState();
  let saveTimer = null;
  let toastTimer = null;

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key === "html") node.innerHTML = value;
      else if (key.startsWith("on") && typeof value === "function") {
        node.addEventListener(key.slice(2), value);
      } else {
        node.setAttribute(key, value === true ? "" : String(value));
      }
    }
    for (const child of children.flat ? children.flat() : children) {
      if (child === null || child === undefined) continue;
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    }
    return node;
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw) || {};
    } catch (error) {
      console.warn("localStorage unavailable", error);
    }
    return {};
  }

  function persist(immediate = false) {
    const write = () => {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
        setSaveState("已保存到浏览器本地");
      } catch (error) {
        console.warn("localStorage write failed", error);
        setSaveState("本地存储不可用，请导出 JSON");
      }
    };
    if (immediate) {
      clearTimeout(saveTimer);
      write();
      return;
    }
    clearTimeout(saveTimer);
    saveTimer = setTimeout(write, 350);
  }

  function setSaveState(text) {
    const target = document.getElementById("saveState");
    if (target) target.textContent = text;
  }

  function getReview(sampleId) {
    const current = state[sampleId];
    return {
      status: current && STATUS[current.status] ? current.status : "pending",
      notes: current && typeof current.notes === "string" ? current.notes : "",
    };
  }

  function setReview(sampleId, patch) {
    const current = getReview(sampleId);
    state[sampleId] = { ...current, ...patch };
    persist();
  }

  function statusBadge(status) {
    return el("span", {
      class: `badge ${STATUS_CLASS[status] || "status-pending"}`,
      "data-role": "status-badge",
      text: STATUS[status] || STATUS.pending,
    });
  }

  function classBadge(candidate) {
    return el("span", {
      class: `badge ${candidate.class === "strong_edited" ? "strong" :
        candidate.class === "counter_evidence" ? "counter" : "ambiguous"}`,
      text: candidate.class_label || candidate.class || "",
    });
  }

  function chip(text, extra = "") {
    return el("span", { class: `badge ${extra}`.trim(), text });
  }

  function textNode(text, tag = "div", className = "") {
    return el(tag, { class: className, text: text || "" });
  }

  function pretty(value) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "string") return value;
    return JSON.stringify(value, null, 2);
  }

  function scoreOf(evidence) {
    const score = evidence && evidence.score;
    if (!score) return null;
    return score.value !== undefined ? score.value : score;
  }

  function thresholdOf(evidence) {
    const score = evidence && evidence.score;
    return score && score.threshold !== undefined ? score.threshold : null;
  }

  function evidenceSummary(candidate, tool) {
    return (candidate.evidence_summary || {})[tool] || {};
  }

  function imageOrMissing(src, alt, label) {
    if (!src) {
      return el("div", { class: "missing-box", text: `${label || "图"}缺失` });
    }
    return el("img", { src, alt: alt || label || "", loading: "lazy" });
  }

  function assetBox(src, label, missingLabel) {
    return el("div", { class: "asset" }, [
      imageOrMissing(src, label, missingLabel || label),
      textNode(label, "div", "asset-name"),
    ]);
  }

  function renderEvidence(turn, candidate, offline = false) {
    const evidence = turn.evidence || {};
    const tool = turn.tool || String(evidence.expert || "").split("_")[0];
    const label = ASSET_LABELS[tool] || tool || "专家";
    const evId = evidence.evidence_id || "—";
    const summary = evidenceSummary(candidate, tool);
    const box = el("div", { class: "message evidence" });
    box.appendChild(el("div", { class: "message-head" }, [
      chip(`${offline ? "OPTIONAL " : ""}${label}`, offline ? "ambiguous" : ""),
      textNode(`证据 / 区域 ID: ${evId}`, "span", "mono"),
      textNode(evidence.status || "", "span"),
    ]));
    const score = scoreOf(evidence);
    const threshold = thresholdOf(evidence);
    const summaryGrid = el("div", { class: "evidence-summary" });
    const addKV = (key, value) => {
      if (value === null || value === undefined || value === "") return;
      summaryGrid.appendChild(el("div", { class: "kv" }, [
        textNode(`${key}: `, "span"),
        el("b", { text: String(value) }),
      ]));
    };
    addKV("分数", score);
    addKV("阈值", threshold);
    if (summary.bbox) addKV("区域 bbox", `[${summary.bbox.join(", ")}]`);
    if (summary.mean_response !== null && summary.mean_response !== undefined) {
      addKV("mean response", summary.mean_response);
    }
    if (summary.reliability !== null && summary.reliability !== undefined) {
      addKV("reliability", summary.reliability);
    }
    if (summary.candidate_count !== null && summary.candidate_count !== undefined) {
      addKV("候选数", summary.candidate_count);
    }
    if (summary.high_response_fraction !== null &&
        summary.high_response_fraction !== undefined) {
      addKV("高响应面积", `${(summary.high_response_fraction * 100).toFixed(2)}%`);
    }
    if (summary.confidence_mean !== null && summary.confidence_mean !== undefined) {
      addKV("可靠性均值", summary.confidence_mean);
    }
    box.appendChild(summaryGrid);

    const layoutRegion = evidence.artifact_layout &&
      (evidence.artifact_layout.original_crop || {}).region_normalized_1000;
    if (layoutRegion) {
      box.appendChild(textNode(
        `投递裁剪框（仅投递区域，不是热区）: [${layoutRegion.join(", ")}]`,
        "div", "message-text mono"));
    }

    const toolAssets = ((candidate.assets || {}).tools || {})[tool] || {};
    const mapGrid = el("div", { class: "asset-grid" });
    if (tool === "trufor") {
      mapGrid.appendChild(assetBox(toolAssets.anomaly, "TruFor 异常图", "TruFor 异常图"));
      mapGrid.appendChild(assetBox(toolAssets.confidence, "TruFor 可靠性图", "TruFor 可靠性图"));
    } else if (tool === "pim") {
      mapGrid.appendChild(assetBox(toolAssets.anomaly, "PIM 异常图", "PIM 异常图"));
    } else if (tool === "probe" && toolAssets.region) {
      mapGrid.appendChild(assetBox(toolAssets.region, "PROBE 区域图", "PROBE 区域图"));
    }
    if (mapGrid.children.length) box.appendChild(mapGrid);

    const raw = el("details", { class: "raw" }, [
      el("summary", { text: "原始证据 JSON" }),
      el("pre", { class: "raw", text: pretty(evidence) }),
    ]);
    box.appendChild(raw);
    return box;
  }

  function renderMessage(turn, candidate, offline = false) {
    if (!turn) return null;
    if (turn.kind === "evidence") {
      return renderEvidence(turn, candidate, offline);
    }
    if (turn.kind === "image") {
      return el("div", { class: "message prompt" }, [
        el("div", { class: "message-head" }, [textNode("待检原图输入", "span")]),
        textNode(turn.text, "div", "message-text"),
      ]);
    }
    const klass = turn.kind === "system" ? "system" : "text";
    return el("div", { class: `message ${klass}` }, [
      el("div", { class: "message-head" }, [
        textNode(turn.from === "gpt" ? "ASSISTANT（目标轮之前）" :
          turn.kind === "system" ? "SYSTEM / 本地状态" : "USER / 证据提示", "span"),
      ]),
      textNode(turn.text, "div", "message-text"),
    ]);
  }

  function renderMessages(messages, candidate, offline = false) {
    if (!messages || !messages.length) {
      return el("div", { class: "muted", text: offline ? "源轨迹没有目标轮之后的补测。" : "无额外消息。" });
    }
    const box = el("div", { class: "messages" });
    for (const turn of messages) {
      const node = renderMessage(turn, candidate, offline);
      if (node) box.appendChild(node);
    }
    return box;
  }

  function targetVerdictBlock(candidate) {
    if (!candidate.target_verdict) {
      return el("div", { class: "muted",
        text: "该目标轮是补测动作（call PIM），尚无最终 verdict；补测后的证据在离线审核区。" });
    }
    const verdict = candidate.target_verdict;
    const block = el("div", { class: "target-card" });
    const grid = el("div", { class: "evidence-summary" });
    const add = (k, v) => {
      if (v === null || v === undefined || v === "") return;
      grid.appendChild(el("div", { class: "kv" }, [
        textNode(`${k}: `, "span"), el("b", { text: String(v) }),
      ]));
    };
    add("总体 verdict", verdict.verdict);
    add("局部", verdict.local_manipulation);
    add("certainty", verdict.certainty);
    if (verdict.suspicious_regions && verdict.suspicious_regions.length) {
      add("suspicious_regions", `${verdict.suspicious_regions.length} 个`);
    }
    block.appendChild(grid);
    for (const region of verdict.suspicious_regions || []) {
      block.appendChild(el("div", { class: "message" }, [
        el("div", { class: "message-head" }, [
          textNode(`区域 bbox: [${(region.bbox || []).join(", ")}]`, "span", "mono"),
        ]),
        textNode(region.reason || "", "div", "message-text"),
      ]));
    }
    block.appendChild(el("details", { class: "raw" }, [
      el("summary", { text: "目标 verdict JSON" }),
      el("pre", { class: "raw", text: pretty(verdict) }),
    ]));
    return block;
  }

  function reviewBox(candidate) {
    const sid = candidate.sample_id;
    const review = getReview(sid);
    const box = el("div", { class: "review-box" });
    const buttons = el("div", { class: "status-buttons", "data-role": "status-buttons" },
      Object.entries(STATUS).filter(([key]) => key !== "pending").map(([key, label]) =>
        el("button", {
          class: `status-button ${STATUS_CLASS[key]}${review.status === key ? " active" : ""}`,
          "data-status": key,
          type: "button",
          text: label,
          onclick: () => setStatus(sid, key),
        })));
    const clear = el("button", {
      class: "button ghost", type: "button", text: "清除状态",
      onclick: () => setStatus(sid, "pending"),
    });
    box.appendChild(el("div", { class: "review-actions" }, [
      el("div", { class: "review-hint", text: "状态与备注会自动保存在浏览器本地；导出后可在另一台机器导入。" }),
      buttons,
    ]));
    const textarea = el("textarea", {
      placeholder: "备注：针对证据、区域、目标答复或需要修改的具体点。",
      "data-role": "notes",
    });
    textarea.value = review.notes;
    textarea.addEventListener("input", () => {
      setReview(sid, { notes: textarea.value });
      setSaveState("保存中…");
    });
    box.appendChild(textarea);
    box.appendChild(el("div", { class: "review-actions" }, [
      clear,
      el("button", {
        class: "button primary", type: "button", text: "保存本条",
        onclick: () => {
          setReview(sid, { notes: textarea.value });
          persist(true);
          toast(`已保存 ${sid}`);
        },
      }),
    ]));
    return box;
  }

  function setStatus(sampleId, status) {
    if (!STATUS[status]) return;
    setReview(sampleId, { status });
    persist(true);
    const card = document.querySelector(`details.card[data-sid="${cssEscape(sampleId)}"]`);
    if (card) updateCardStatus(card, sampleId);
    renderProgress();
    applyFilters();
    toast(`${STATUS[status]}：${sampleId}`);
  }

  function updateCardStatus(card, sampleId) {
    const review = getReview(sampleId);
    const badge = card.querySelector('[data-role="status-badge"]');
    if (badge) {
      badge.className = `badge ${STATUS_CLASS[review.status] || "status-pending"}`;
      badge.textContent = STATUS[review.status] || STATUS.pending;
    }
    card.querySelectorAll(".status-button[data-status]").forEach((button) => {
      button.classList.toggle("active", button.dataset.status === review.status);
    });
  }

  function cssEscape(value) {
    if (window.CSS && CSS.escape) return CSS.escape(value);
    return String(value).replace(/["\\]/g, "\\$&");
  }

  function createCard(candidate, index) {
    const sid = candidate.sample_id;
    const review = getReview(sid);
    const details = el("details", { class: "card", "data-sid": sid, "data-status": review.status });
    const summary = el("summary", {}, [
      textNode(String(index).padStart(2, "0"), "div", "card-index"),
      el("div", { class: "card-title" }, [
        el("code", { text: sid }),
        textNode(`${candidate.dataset} · ${candidate.target_action} · ${candidate.target_provenance || ""}`,
          "div", "sub"),
      ]),
      el("div", { class: "card-badges" }, [
        classBadge(candidate),
        chip(candidate.dataset),
        candidate.target_action === "call_pim" ? chip("补测决策") : null,
        statusBadge(review.status),
      ]),
    ]);
    details.appendChild(summary);

    const body = el("div", { class: "card-body" });
    const missing = candidate.missing || [];
    const sourceNotes = candidate.source_asset_notes || [];
    if (missing.length || sourceNotes.length) {
      const missingBox = el("div", { class: "card-badges", style: "justify-content:flex-start" });
      for (const item of missing) missingBox.appendChild(chip(item, "missing"));
      for (const item of sourceNotes) missingBox.appendChild(chip(item, "ambiguous"));
      body.appendChild(missingBox);
    }

    const assets = candidate.assets || {};
    const assetGrid = el("div", { class: "asset-grid" });
    assetGrid.appendChild(assetBox(assets.original, "待检原图", "待检原图"));
    if (assets.mask) {
      assetGrid.appendChild(assetBox(assets.mask, "真值掩码（离线）", "真值掩码"));
    } else {
      assetGrid.appendChild(el("div", { class: "asset" }, [
        el("div", { class: "missing-box", text: assets.mask_status === "not_applicable" ?
          "无掩码（本样本不需要）" : "真值掩码缺失" }),
        textNode("真值掩码（离线）", "div", "asset-name"),
      ]));
    }
    body.appendChild(assetGrid);

    const columns = el("div", { class: "columns" });
    const timeline = el("section", { class: "section" }, [
      el("h3", { text: "目标轮之前 · 模型实际看到的对话与证据" }),
      el("div", { class: "muted", text: candidate.target_action === "call_pim" ?
        "这是补测决策轮：下面只展示作答前已收到的 TruFor 结果，PIM 补测结果在离线审核区。" :
        "按时间顺序展示；目标轮本身的回答在右侧。" }),
      renderMessages(candidate.before, candidate, false),
    ]);
    columns.appendChild(timeline);

    const target = el("section", { class: "section" }, [
      el("h3", { text: "拟用于训练的目标答复" }),
      el("div", { class: "target-card" }, [
        el("div", { class: "evidence-summary" }, [
          el("div", { class: "kv" }, [
            textNode("总体真值: ", "span"), el("b", { text: candidate.truth.overall }),
          ]),
          el("div", { class: "kv" }, [
            textNode("局部真值: ", "span"), el("b", { text: candidate.truth.local }),
          ]),
          el("div", { class: "kv" }, [
            textNode("来源: ", "span"), el("b", { text: candidate.truth.source_whole }),
          ]),
          el("div", { class: "kv" }, [
            textNode("控制器整图字段: ", "span"),
            el("b", { text: candidate.controller_whole || "—" }),
          ]),
        ]),
        el("pre", { class: "answer", text: candidate.target_text || "" }),
      ]),
      targetVerdictBlock(candidate),
    ]);
    columns.appendChild(target);
    body.appendChild(columns);

    const offline = el("section", { class: "offline section" }, [
      el("h3", { text: "离线审核区 · 真值、掩码与补测后的证据（不进入目标轮前输入）" }),
      el("div", { class: "evidence-summary" }, [
        el("div", { class: "kv" }, [
          textNode("总体 / 局部真值: ", "span"),
          el("b", { text: `${candidate.truth.overall} / ${candidate.truth.local}` }),
        ]),
        el("div", { class: "kv" }, [
          textNode("来源真值: ", "span"), el("b", { text: candidate.truth.source_whole || "—" }),
        ]),
        el("div", { class: "kv" }, [
          textNode("源轨迹: ", "span"),
          assets.trace ? el("a", { href: assets.trace, target: "_blank", text: "打开完整 trace" }) :
            el("b", { text: "缺失" }),
        ]),
      ]),
      el("div", { class: "muted", text: candidate.offline.note || "" }),
      assets.offline_trufor ? el("div", { class: "section" }, [
        el("h4", { text: "TruFor 复跑图 · 仅供离线审核（不进入目标轮前证据）" }),
        el("div", { class: "card-badges" }, [chip("复跑图", "ambiguous")]),
        el("div", { class: "evidence-summary" }, [
          el("div", { class: "kv" }, [
            textNode("原轨迹分数: ", "span"),
            el("b", { text: String(assets.offline_trufor.original_score ?? "—") }),
          ]),
          el("div", { class: "kv" }, [
            textNode("复跑分数: ", "span"),
            el("b", { text: String(assets.offline_trufor.rerun_score ?? "—") }),
          ]),
          el("div", { class: "kv" }, [
            textNode("差值: ", "span"),
            el("b", { text: String(assets.offline_trufor.score_delta ?? "—") }),
          ]),
        ]),
        el("div", { class: "asset-grid" }, [
          assetBox(assets.offline_trufor.anomaly, "TruFor 异常图（复跑）",
            "TruFor 异常图（复跑）"),
          assetBox(assets.offline_trufor.confidence, "TruFor 可靠性图（复跑）",
            "TruFor 可靠性图（复跑）"),
        ]),
        el("div", { class: "muted", text: assets.offline_trufor.note || "" }),
      ]) : null,
      renderMessages(candidate.offline.post_target, candidate, true),
      candidate.offline.final_verdict ? el("details", { class: "raw" }, [
        el("summary", { text: "源轨迹 final_verdict（旧/原始运行，仅供参考）" }),
        el("pre", { class: "raw", text: pretty(candidate.offline.final_verdict) }),
      ]) : null,
    ]);
    body.appendChild(offline);
    body.appendChild(reviewBox(candidate));
    details.appendChild(body);
    return details;
  }

  function renderProgress() {
    const counts = { pending: 0, pass: 0, needs_change: 0, exclude: 0 };
    for (const candidate of DATA.candidates) {
      counts[getReview(candidate.sample_id).status]++;
    }
    const total = DATA.candidates.length;
    const reviewed = total - counts.pending;
    const percent = total ? Math.round(reviewed / total * 100) : 0;
    const text = document.getElementById("progressText");
    if (text) text.textContent = `${reviewed} / ${total} 已审核（${percent}%）`;
    const bar = document.getElementById("progressBar");
    if (bar) bar.style.width = `${percent}%`;
    const target = document.getElementById("statusCounts");
    if (target) {
      target.innerHTML = "";
      const entries = [
        ["未审核", counts.pending, "status-pending"],
        ["通过", counts.pass, "status-pass"],
        ["需修改", counts.needs_change, "status-needs_change"],
        ["排除", counts.exclude, "status-exclude"],
      ];
      for (const [label, count, klass] of entries) {
        target.appendChild(el("span", { class: "kv" }, [
          el("b", { text: String(count) }), textNode(` ${label}`),
        ]));
      }
    }
  }

  function applyFilters() {
    const classValue = document.getElementById("classFilter")?.value || "all";
    const dataset = document.getElementById("datasetFilter")?.value || "all";
    const status = document.getElementById("statusFilter")?.value || "all";
    const query = (document.getElementById("searchInput")?.value || "").trim().toLowerCase();
    let visible = 0;
    const cards = document.querySelectorAll("#cards > details.card");
    cards.forEach((card) => {
      const candidate = card._candidate;
      if (!candidate) return;
      const current = getReview(candidate.sample_id);
      const inClass = classValue === "all" || candidate.class === classValue;
      const inDataset = dataset === "all" || candidate.dataset === dataset;
      const inStatus = status === "all" || current.status === status;
      const haystack = [candidate.sample_id, candidate.class_label, candidate.dataset,
        candidate.target_action, candidate.target_provenance || "", current.notes]
        .join(" ").toLowerCase();
      const inQuery = !query || haystack.includes(query);
      const show = inClass && inDataset && inStatus && inQuery;
      card.hidden = !show;
      if (show) visible++;
    });
    const visibleTarget = document.getElementById("visibleCount");
    if (visibleTarget) visibleTarget.textContent = `显示 ${visible} / ${DATA.candidates.length} 条`;
    const empty = document.getElementById("emptyState");
    if (visible === 0 && !empty) {
      const node = el("div", { class: "empty", id: "emptyState",
        text: "当前筛选下没有候选。调整筛选条件或重置。" });
      document.getElementById("cards").appendChild(node);
    } else if (visible > 0 && empty) {
      empty.remove();
    }
  }

  function renderCards() {
    const container = document.getElementById("cards");
    container.innerHTML = "";
    DATA.candidates.forEach((candidate, index) => {
      const card = createCard(candidate, index + 1);
      card._candidate = candidate;
      container.appendChild(card);
    });
    renderProgress();
    applyFilters();
  }

  function renderReferences() {
    const container = document.getElementById("references");
    if (!container) return;
    if (!DATA.references || !DATA.references.length) {
      container.appendChild(el("div", { class: "empty", text: "没有离线参照。" }));
      return;
    }
    DATA.references.forEach((reference, index) => {
      const card = el("details", { class: "card", open: true });
      card.appendChild(el("summary", {}, [
        textNode(String(index + 1).padStart(2, "0"), "div", "card-index"),
        el("div", { class: "card-title" }, [
          el("code", { text: reference.sample_id }),
          textNode(`${reference.dataset} · 评测侧参照`, "div", "sub"),
        ]),
        el("div", { class: "card-badges" }, [
          chip("不进入训练候选", "missing"), chip("只读"),
        ]),
      ]));
      const body = el("div", { class: "card-body" });
      const grid = el("div", { class: "asset-grid" });
      grid.appendChild(assetBox(reference.image, "参照原图", "参照原图"));
      if (reference.mask) grid.appendChild(assetBox(reference.mask, "真值掩码（离线）", "真值掩码"));
      body.appendChild(grid);
      body.appendChild(el("div", { class: "evidence-summary" }, [
        el("div", { class: "kv" }, [
          textNode("总体 / 局部真值: ", "span"),
          el("b", { text: `${reference.truth.overall} / ${reference.truth.local}` }),
        ]),
        el("div", { class: "kv" }, [
          textNode("新版输出: ", "span"),
          el("b", { text: `${reference.new.verdict} / ${reference.new.local}` }),
        ]),
        el("div", { class: "kv" }, [
          textNode("调用: ", "span"),
          el("b", { text: (reference.new.executed_order || []).join(" → ") || "—" }),
        ]),
        el("div", { class: "kv" }, [
          textNode("trace: ", "span"),
          reference.trace ? el("a", { href: reference.trace, target: "_blank", text: "打开" }) :
            el("b", { text: "缺失" }),
        ]),
      ]));
      body.appendChild(textNode(reference.note, "div", "muted"));
      body.appendChild(el("pre", { class: "answer", text: reference.new.report || "" }));
      card.appendChild(body);
      container.appendChild(card);
    });
  }

  function candidateSnapshot(candidate) {
    return {
      sample_id: candidate.sample_id,
      class: candidate.class,
      dataset: candidate.dataset,
      source_trace: candidate.source_trace,
      source_image: candidate.source_image,
      image_path: candidate.image_path,
      truth: candidate.truth,
      evidence_summary: candidate.evidence_summary,
      target_action: candidate.target_action,
      target_provenance: candidate.target_provenance,
      target_text: candidate.target_text,
      target_verdict: candidate.target_verdict,
      controller_whole_image_generation: candidate.controller_whole,
    };
  }

  function buildExport() {
    const entries = DATA.candidates.map((candidate) => {
      const review = getReview(candidate.sample_id);
      const snapshot = candidateSnapshot(candidate);
      return {
        sample_id: candidate.sample_id,
        status: review.status,
        notes: review.notes,
        class: candidate.class,
        dataset: candidate.dataset,
        target_action: candidate.target_action,
        target_text: candidate.target_text,
        target_verdict: candidate.target_verdict,
        candidate: snapshot,
        included_for_training: review.status === "pass",
      };
    });
    return {
      schema: "deep_evidence_sft_review_export/1",
      exported_at: new Date().toISOString(),
      platform_source_commit: DATA.source_commit,
      platform_generated_at: DATA.generated_at,
      total: entries.length,
      summary: entries.reduce((counts, entry) => {
        counts[entry.status] = (counts[entry.status] || 0) + 1;
        return counts;
      }, {}),
      reviews: entries,
      training_manifest: entries.map((entry) => ({
        sample_id: entry.sample_id,
        included: entry.included_for_training,
        status: entry.status,
        target_action: entry.target_action,
        target_text: entry.target_text,
        target_verdict: entry.target_verdict,
        source_trace: entry.candidate.source_trace,
      })),
      reference_only: (DATA.references || []).map((reference) => ({
        sample_id: reference.sample_id,
        reason: "60-image evaluation reference; not a training candidate",
        new_verdict: reference.new.verdict,
        new_local: reference.new.local,
      })),
    };
  }

  function downloadJson(payload) {
    const blob = new Blob([JSON.stringify(payload, null, 2) + "\n"],
      { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
    anchor.href = url;
    anchor.download = `deep_evidence_review_${stamp}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function importPayload(payload) {
    const reviews = Array.isArray(payload) ? payload :
      payload.reviews || payload.entries || null;
    if (!reviews) throw new Error("找不到 reviews / entries 数组");
    const known = new Set(DATA.candidates.map((candidate) => candidate.sample_id));
    let imported = 0;
    const items = Array.isArray(reviews) ? reviews :
      Object.entries(reviews).map(([sample_id, value]) => ({ sample_id, ...value }));
    for (const item of items) {
      const sampleId = item.sample_id || item.id;
      if (!known.has(sampleId)) continue;
      const status = STATUS[item.status] ? item.status : "pending";
      const notes = typeof item.notes === "string" ? item.notes : "";
      state[sampleId] = { status, notes };
      imported++;
    }
    persist(true);
    for (const card of document.querySelectorAll("#cards > details.card")) {
      if (card._candidate) updateCardStatus(card, card._candidate.sample_id);
      const sid = card.dataset.sid;
      const notes = card.querySelector('[data-role="notes"]');
      if (notes) notes.value = getReview(sid).notes;
    }
    renderProgress();
    applyFilters();
    toast(`已导入 ${imported} 条审核状态`);
  }

  function toast(message) {
    const node = document.getElementById("toast");
    if (!node) return;
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => node.classList.remove("show"), 2600);
  }

  function wireControls() {
    document.getElementById("exportButton")?.addEventListener("click", () => {
      downloadJson(buildExport());
      toast("已导出审核 JSON");
    });
    document.getElementById("importButton")?.addEventListener("click", () => {
      document.getElementById("importInput")?.click();
    });
    document.getElementById("importInput")?.addEventListener("change", (event) => {
      const file = event.target.files && event.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const payload = JSON.parse(String(reader.result));
          const reviewed = DATA.candidates.filter(
            (candidate) => getReview(candidate.sample_id).status !== "pending").length;
          if (reviewed && !window.confirm("导入会覆盖本地已有状态和备注，继续？")) return;
          importPayload(payload);
        } catch (error) {
          toast(`导入失败：${error.message}`);
        } finally {
          event.target.value = "";
        }
      };
      reader.readAsText(file);
    });
    document.getElementById("expandButton")?.addEventListener("click", () => {
      document.querySelectorAll("#cards > details.card").forEach((card) => { card.open = true; });
    });
    document.getElementById("collapseButton")?.addEventListener("click", () => {
      document.querySelectorAll("#cards > details.card").forEach((card) => { card.open = false; });
    });
    for (const id of ["classFilter", "datasetFilter", "statusFilter"]) {
      document.getElementById(id)?.addEventListener("change", applyFilters);
    }
    document.getElementById("searchInput")?.addEventListener("input", applyFilters);
    document.getElementById("resetFilters")?.addEventListener("click", () => {
      for (const id of ["classFilter", "datasetFilter", "statusFilter"]) {
        const node = document.getElementById(id);
        if (node) node.value = "all";
      }
      const search = document.getElementById("searchInput");
      if (search) search.value = "";
      applyFilters();
    });
  }

  wireControls();
  renderCards();
  renderReferences();
})();

/* zomboid-portal — small vanilla JS: actions, dialogs, toasts, live updates. */
(function () {
  "use strict";
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const S = JSON.parse(($("#i18n") || { textContent: "{}" }).textContent);
  const T = (k, p) => String(S[k] || k).replace(/\{(\w+)\}/g, (_, n) => (p && p[n] != null ? p[n] : ""));
  const CSRF = ($('meta[name="csrf"]') || {}).content || "";
  const page = document.body.dataset.page;

  // ---------------------------------------------------------------- basics
  async function api(url, body, method) {
    const opts = { method: method || (body === undefined ? "GET" : "POST"), headers: { "X-CSRF-Token": CSRF } };
    if (body !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
    let r;
    try { r = await fetch(url, opts); } catch (e) { toast(T("err_network"), true); throw e; }
    if (r.status === 401) { location.href = "/login"; throw new Error("auth"); }
    let j = {};
    try { j = await r.json(); } catch (e) { /* not json */ }
    if (!r.ok || j.ok === false) { toast(j.error || T("err_generic"), true); const err = new Error(j.error || "error"); err.shown = true; throw err; }
    return j;
  }
  function toast(msg, isErr) {
    const box = $("#toasts"); if (!box || !msg) return;
    const el = document.createElement("div");
    el.className = "toast" + (isErr ? " err" : "");
    const dot = document.createElement("span"); dot.className = "dot green";
    el.append(dot, document.createTextNode(msg));
    box.append(el);
    setTimeout(() => el.remove(), isErr ? 6000 : 3200);
  }
  // A dialog that asks for a confirmation, a typed word or a text. Resolves to the text, or null.
  function ask(o) {
    const d = $("#dlg"); if (!d) return Promise.resolve(window.confirm(o.text) ? "" : null);
    $("#dlg-title").textContent = o.title || "";
    $("#dlg-text").textContent = o.text || "";
    const ok = $("#dlg-ok"), input = $("#dlg-input"), cl = $("#dlg-confirm-l"), ci = $("#dlg-confirm");
    ok.textContent = o.ok || T("confirm");
    ok.className = "btn " + (o.danger ? "danger" : "primary");
    input.hidden = !o.input; input.value = ""; input.placeholder = o.placeholder || "";
    cl.hidden = !o.need; ci.value = ""; $("#dlg-confirm-tx").textContent = o.need ? T("type_to_confirm", { word: o.need }) : "";
    const check = () => { ok.disabled = !!o.need && ci.value.trim().toUpperCase() !== o.need; };
    ci.oninput = check; check();
    return new Promise((resolve) => {
      const done = (v) => { d.close(); resolve(v); };
      $("#dlg-cancel").onclick = () => done(null);
      d.oncancel = (e) => { e.preventDefault(); done(null); };
      $("#dlg-form").onsubmit = (e) => { e.preventDefault(); if (!ok.disabled) done(o.input ? input.value : ci.value || ""); };
      d.showModal();
      (o.input ? input : o.need ? ci : ok).focus();
    });
  }
  const reload = (ms) => setTimeout(() => location.reload(), ms || 600);

  // Every POST form gets the CSRF token.
  $$("form[method=post]").forEach((f) => {
    if (!f.querySelector('input[name="csrf"]')) { const i = document.createElement("input"); i.type = "hidden"; i.name = "csrf"; i.value = CSRF; f.append(i); }
  });

  // ---------------------------------------------------------------- background tasks banner
  let jobWas = null;
  async function pollJob() {
    let j;
    try { const r = await fetch("/api/job"); if (!r.ok) return setTimeout(pollJob, 15000); j = await r.json(); } catch (e) { return setTimeout(pollJob, 8000); }
    const box = $("#job"); if (!box) return;
    const id = (j.name || "") + (j.started || "");
    let seen = null; try { seen = localStorage.getItem("zp-job-seen"); } catch (e) { /* private mode */ }
    if (j.state === "idle" || (j.state !== "running" && seen === id && jobWas !== "running")) { box.hidden = true; }
    else {
      box.hidden = false;
      box.className = "card job" + (j.state === "error" ? " err" : "");
      $("#job-name").textContent = j.name || "";
      const st = $("#job-state");
      st.textContent = j.state === "running" ? T("job_running") : j.state === "done" ? T("job_finished") : T("job_failed");
      st.className = "tag " + (j.state === "error" ? "red" : j.state === "done" ? "green" : "amber");
      const log = $("#job-log"); log.textContent = (j.log || []).join("\n"); log.scrollTop = log.scrollHeight;
      $("#job-end").hidden = j.state === "running";
      $("#job-result").textContent = j.result || "";
      $("#job-close").onclick = () => { box.hidden = true; try { localStorage.setItem("zp-job-seen", id); } catch (e) { /* ignore */ } };
      if (jobWas === "running" && j.state !== "running") { try { localStorage.setItem("zp-job-seen", id); } catch (e) { /* ignore */ } reload(1800); }
    }
    jobWas = j.state;
    setTimeout(pollJob, j.state === "running" ? 1500 : 10000);
  }
  if ($("#job")) pollJob();

  // ---------------------------------------------------------------- server actions (any page)
  async function action(act, user) {
    const confirmations = {
      restart: { title: T("ask_restart"), text: T("ask_restart_text"), ok: T("btn_restart"), danger: true },
      stop: { title: T("ask_stop"), text: T("ask_stop_text"), ok: T("btn_stop"), danger: true },
      kick: { title: T("ask_kick", { name: user }), text: T("ask_kick_text"), ok: T("btn_kick"), danger: true },
      ban: { title: T("ask_ban", { name: user }), text: T("ask_ban_text"), ok: T("btn_ban"), danger: true },
    };
    let text;
    if (act === "message") {
      text = await ask({ title: T("btn_message_all"), text: T("ask_message_text"), input: true, placeholder: T("ask_message_ph"), ok: T("btn_send") });
      if (text === null) return;
      if (!text.trim()) return toast(T("err_empty_message"), true);
    } else if (confirmations[act]) {
      if ((await ask(confirmations[act])) === null) return;
    }
    try {
      const j = await api("/api/action", { act, user, text });
      if (j.msg) toast(j.msg);
      if (j.job) pollJobSoon();
      if (["kick", "ban", "unban", "role"].includes(act) || j.job) reload(900);
    } catch (e) { /* shown */ }
  }
  function pollJobSoon() { jobWas = "running"; setTimeout(pollJob, 300); }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act]");
    if (b && !b.disabled) { e.preventDefault(); action(b.dataset.act, b.dataset.user); }
  });

  // Pages refresh their numbers by themselves, unless you are typing or a dialog is open.
  function softRefresh(seconds) {
    setInterval(() => {
      const busy = ($("#dlg") && $("#dlg").open) || document.body.dataset.dirty === "1" || (document.activeElement && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName));
      if (!busy && !document.hidden) location.reload();
    }, seconds * 1000);
  }

  // ---------------------------------------------------------------- pages
  if (page === "dashboard") softRefresh(45);

  // ---------------------------------------------------------------- dashboard: CPU / RAM
  const use = $("#res-use");
  if (use) {
    const total = +use.dataset.total || 1;
    // The page reloads itself now and then: keep the last minutes of CPU history across reloads.
    let hist = [];
    try { hist = JSON.parse(sessionStorage.getItem("zp-cpu") || "[]").filter((v) => typeof v === "number").slice(-24); } catch (e) { hist = []; }
    const spark = $("#cpu-spark");
    const fmt = (n) => (Math.round(n * 10) / 10).toString();
    async function sample() {
      if (document.hidden) return;
      let j;
      try { const r = await fetch("/api/resources", { headers: { "X-CSRF-Token": CSRF } }); j = await r.json(); } catch (e) { return; }
      if (!j || j.ok === false) return;
      if (j.cpu == null && j.mem_mb == null) { $("#ram-sub").textContent = T("res_no_data"); return; }
      if (j.cpu != null) {
        $("#cpu-v").textContent = Math.round(j.cpu);
        hist.push(j.cpu); while (hist.length > 24) hist.shift();
        try { sessionStorage.setItem("zp-cpu", JSON.stringify(hist)); } catch (e) { /* private mode */ }
        spark.replaceChildren(...hist.map((v) => { const s = document.createElement("span"); s.style.height = Math.max(4, v) + "%"; if (v > 80) s.className = "hi"; return s; }));
      }
      $("#cpu-sub").textContent = j.cores_now ? T("res_cores_some", { n: j.cores_now, total }) : T("res_cores_all", { total });
      const maxGb = j.applied_mb ? j.applied_mb / 1024 : 0;
      if (maxGb) $("#ram-max").textContent = fmt(maxGb);
      if (j.mem_mb != null) {
        const gb = j.mem_mb / 1024;
        $("#ram-v").textContent = fmt(gb);
        const pct = maxGb ? Math.min(100, Math.round((gb / maxGb) * 100)) : 0;
        const m = $("#ram-meter"); m.setAttribute("aria-valuenow", pct); $("#ram-fill").style.width = pct + "%";
        m.className = "meter" + (pct > 90 ? " red" : pct > 75 ? " amber" : "");
      }
      if (j.host && j.host.ram_mb) $("#ram-sub").textContent = T("res_host", { total: Math.round(j.host.ram_mb / 1024), free: fmt(j.host.free_mb / 1024) });
      const pend = $("#res-pending");
      if (pend) { pend.hidden = !j.pending; pend.textContent = T("res_pending", { n: Math.round(j.ram_mb / 1024) }); }
    }
    sample(); setInterval(sample, 5000);
  }

  const rf = $("#res-form");
  if (rf) {
    const lo = +rf.dataset.min, hi = +rf.dataset.max, warn = +rf.dataset.warn;
    let saved = { ram: +rf.dataset.ram, cores: +rf.dataset.cores };
    let draft = { ...saved };
    const draw = () => {
      $("#ram-draft").textContent = draft.ram + " GB";
      $("#ram-warn").hidden = !(draft.ram > warn);
      $("#ram-down").disabled = draft.ram <= lo; $("#ram-up").disabled = draft.ram >= hi;
      $$("#cores button").forEach((b) => b.setAttribute("aria-checked", +b.dataset.n === draft.cores ? "true" : "false"));
      const clean = draft.ram === saved.ram && draft.cores === saved.cores;
      $("#res-save").disabled = clean; $("#res-discard").disabled = clean;
      document.body.dataset.dirty = clean ? "" : "1";
    };
    $("#ram-down").addEventListener("click", () => { draft.ram = Math.max(lo, draft.ram - 1); draw(); });
    $("#ram-up").addEventListener("click", () => { draft.ram = Math.min(hi, draft.ram + 1); draw(); });
    $("#cores").addEventListener("click", (e) => { const b = e.target.closest("button[data-n]"); if (b) { draft.cores = +b.dataset.n; draw(); } });
    $("#cores").addEventListener("keydown", (e) => {
      if (!["ArrowRight", "ArrowLeft"].includes(e.key)) return;
      e.preventDefault(); draft.cores = Math.max(0, Math.min(+rf.dataset.total, draft.cores + (e.key === "ArrowRight" ? 1 : -1))); draw();
      const b = $(`#cores button[data-n="${draft.cores}"]`); if (b) b.focus();
    });
    $("#res-discard").addEventListener("click", () => { draft = { ...saved }; draw(); });
    $("#res-save").addEventListener("click", async () => {
      const body = {};
      if (draft.ram !== saved.ram) body.ram_gb = draft.ram;
      if (draft.cores !== saved.cores) body.cores = draft.cores;
      let j;
      try { j = await api("/api/resources", body); } catch (e) { return; }
      saved = { ...draft }; draw();
      if (j.ram_changed) {
        const pend = $("#res-pending"); if (pend) { pend.hidden = false; pend.textContent = T("res_pending", { n: draft.ram }); }
        if ((await ask({ title: T("ask_res_restart", { n: draft.ram }), text: T("ask_res_restart_text"), ok: T("btn_restart_now"), danger: true })) === null) { toast(j.msg); return; }
        try { await api("/api/action", { act: "restart" }); pollJobSoon(); } catch (e) { /* shown */ }
      } else toast(j.msg);
    });
    draw();
  }

  // ---------------------------------------------------------------- dashboard: portal updates
  const pv = $("#portal-ver");
  if (pv) {
    const pill = $("#upd-pill"), act = $("#upd-act"), sub = $("#upd-sub"), btn = $("#upd-now");
    const show = (j) => {
      const nw = !!j.available;
      pill.hidden = !nw; act.hidden = !nw;
      pill.textContent = nw ? T("upd_new", { v: j.latest }) : "";
      sub.textContent = nw ? T("upd_available_sub", { v: j.latest }) : j.latest ? T("upd_uptodate") : j.error === "off" ? "" : T("upd_check_failed");
    };
    async function check() {
      try { const r = await fetch("/api/update", { headers: { "X-CSRF-Token": CSRF } }); const j = await r.json(); if (j && j.ok !== false) show(j); } catch (e) { /* offline */ }
    }
    check();
    if (btn) btn.addEventListener("click", async () => {
      if ((await ask({ title: T("ask_update_portal"), text: T("ask_update_portal_text"), ok: T("btn_update_now") })) === null) return;
      const before = pv.dataset.current;
      try { const j = await api("/api/update", {}); toast(j.msg); } catch (e) { return; }
      btn.disabled = true; sub.textContent = T("upd_working"); document.body.dataset.dirty = "1";
      const t0 = Date.now();
      const wait = async () => {
        try {
          const r = await fetch("/api/update", { headers: { "X-CSRF-Token": CSRF } });
          const j = r.ok ? await r.json() : null;
          if (j && j.current && j.current !== before) { location.reload(); return; }
        } catch (e) { /* restarting: expected */ }
        if (Date.now() - t0 > 240000) { document.body.dataset.dirty = ""; btn.disabled = false; sub.textContent = T("upd_still_old"); return; }
        setTimeout(wait, 4000);
      };
      setTimeout(wait, 6000);
    });
  }

  // ---------------------------------------------------------------- dashboard: game version
  const gf = $("#game-form");
  if (gf) {
    const PRESET = { stable: "public", b41: "b41multiplayer" };
    const RE = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$/;
    const modeOf = (b) => (b === PRESET.stable ? "stable" : b === PRESET.b41 ? "b41" : "other");
    let saved = { branch: gf.dataset.branch, auto: gf.dataset.auto === "1" };
    let mode = modeOf(saved.branch), name = mode === "other" ? saved.branch : "", auto = saved.auto;
    const crossing = () => (mode === "b41") !== (gf.dataset.appliedKind === "b41");
    const branch = () => (mode === "other" ? name.trim() : PRESET[mode]);
    const draw = () => {
      $$("#branches button").forEach((b) => b.setAttribute("aria-checked", modeOf(b.dataset.b) === mode ? "true" : "false"));
      $("#other-b").hidden = mode !== "other";
      $("#branch-warn").hidden = !crossing();
      const valid = RE.test(branch());
      const clean = branch() === saved.branch && auto === saved.auto;
      $("#game-save").disabled = clean || !valid; $("#game-discard").disabled = clean;
      document.body.dataset.dirty = clean ? "" : "1";
    };
    $("#branches").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-b]"); if (!b) return;
      mode = modeOf(b.dataset.b); draw(); if (mode === "other") $("#branch-name").focus();
    });
    $("#branch-name").addEventListener("input", (e) => { name = e.target.value; draw(); });
    $("#game-auto").addEventListener("change", (e) => { auto = e.target.checked; draw(); });
    $("#game-discard").addEventListener("click", () => {
      mode = modeOf(saved.branch); name = mode === "other" ? saved.branch : ""; auto = saved.auto;
      $("#branch-name").value = name; $("#game-auto").checked = auto; draw();
    });
    $("#game-save").addEventListener("click", async () => {
      const body = {}, b = branch();
      if (auto !== saved.auto) body.auto = auto;
      if (b !== saved.branch) {
        const ok = await ask({ title: T("ask_game_branch", { name: b }), text: crossing() ? T("ask_game_41_text") : T("ask_game_branch_text"), ok: T("btn_save_changes"), danger: crossing() });
        if (ok === null) return;
        body.branch = b;
      }
      let j;
      try { j = await api("/api/game", body); } catch (e) { return; }
      saved = { branch: b, auto }; document.body.dataset.dirty = ""; draw();
      if (j.job) pollJobSoon(); else toast(j.msg);
    });
    draw();
  }

  if (page === "players") {
    let tab = "online", sel = null;
    const rows = $$("#plist tbody tr");
    function render() {
      const q = ($("#q").value || "").trim().toLowerCase();
      let shown = 0;
      rows.forEach((r) => {
        const d = r.dataset;
        const inTab = tab === "online" ? d.online === "1" : tab === "banned" ? d.banned === "1" : tab === "staff" ? d.staff === "1" : d.banned === "0";
        const vis = inTab && (!q || d.name.includes(q));
        r.hidden = !vis; if (vis) shown++;
        r.classList.toggle("sel", d.pick === sel);
      });
      $("#noresults").hidden = shown > 0;
      if (!sel || !rows.some((r) => !r.hidden && r.dataset.pick === sel)) {
        const first = rows.find((r) => !r.hidden);
        if (first && first.dataset.pick !== sel) { sel = first.dataset.pick; return render(); }
      }
      $$("[data-detail]").forEach((d) => { d.hidden = d.dataset.detail !== sel; });
      $("#nodetail").hidden = !!sel && $$("[data-detail]").some((d) => d.dataset.detail === sel);
    }
    $$("#tabs button").forEach((b) => b.addEventListener("click", () => {
      tab = b.dataset.tab; $$("#tabs button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); }); render();
    }));
    $("#q").addEventListener("input", render);
    document.addEventListener("click", (e) => { const p = e.target.closest("button[data-pick]"); if (p) { sel = p.dataset.pick; render(); } });
    $$("select[data-role]").forEach((s) => s.addEventListener("change", async () => {
      try { const j = await api("/api/action", { act: "role", user: s.dataset.role, role: s.value }); toast(j.msg); reload(1200); } catch (e) { reload(1500); }
    }));
    if (!rows.some((r) => r.dataset.online === "1")) { tab = "all"; $$("#tabs button").forEach((x) => { x.classList.toggle("on", x.dataset.tab === "all"); x.setAttribute("aria-pressed", x.dataset.tab === "all"); }); }
    render();
    softRefresh(60);
  }

  if (page === "server" || page === "world") {
    const file = page;
    const banner = $("#pending");
    async function save(el) {
      const value = el.type === "checkbox" ? (el.checked ? "true" : "false") : el.value;
      try {
        const j = await api("/api/option", { file, key: el.dataset.key, value });
        const opt = el.closest(".opt"); const tag = opt && opt.querySelector(".changed"); if (tag) tag.hidden = false;
        if (banner) { banner.hidden = j.pending === 0; $("#pending-text").textContent = T("pending_changes", { n: j.pending }); }
        toast(T("saved"));
      } catch (e) { if (el.type === "checkbox") el.checked = !el.checked; }
    }
    $$("#cards [data-key]").forEach((el) => el.addEventListener("change", () => save(el)));
    let group = "all";
    function filter() {
      const q = ($("#q").value || "").trim().toLowerCase();
      let any = false;
      $$("[data-card]").forEach((c) => {
        let n = 0;
        $$(".opt", c).forEach((o) => { const v = !q || o.dataset.search.includes(q); o.hidden = !v; if (v) n++; });
        c.hidden = !(n && (group === "all" || group === c.dataset.card)); if (!c.hidden) any = true;
      });
      const nr = $("#noresults"); if (nr) nr.hidden = any;
    }
    if ($("#q")) $("#q").addEventListener("input", filter);
    $$("#groups button").forEach((b) => b.addEventListener("click", () => { group = b.dataset.group; $$("#groups button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); }); filter(); }));
    if ($("#undo")) $("#undo").addEventListener("click", async () => { try { const j = await api("/api/options/undo", { file }); toast(j.msg); reload(); } catch (e) { /* shown */ } });
    if ($("#apply-restart")) $("#apply-restart").addEventListener("click", async () => {
      if ((await ask({ title: T("ask_restart"), text: T("ask_restart_text"), ok: T("btn_restart"), danger: true })) === null) return;
      try { await api("/api/apply-restart", {}); pollJobSoon(); } catch (e) { /* shown */ }
    });
    if ($("#save-raw")) $("#save-raw").addEventListener("click", async () => {
      if ((await ask({ title: T("ask_save_file"), text: T("ask_save_file_text"), ok: T("btn_save_file") })) === null) return;
      try { const j = await api("/api/options/raw", { file, text: $("#raw").value }); toast(j.msg); reload(); } catch (e) { /* shown */ }
    });
  }

  if (page === "restarts") {
    const box = $("#rs");
    async function saveRestarts() {
      const v = (n) => box.querySelector(`[name="${n}"]`);
      try {
        const j = await api("/api/restarts/save", {
          enabled: v("enabled").checked, times: v("times").value, announce: v("announce").checked,
          backup_first: v("backup_first").checked, days: $$("[data-day]", box).filter((x) => x.checked).map((x) => Number(x.dataset.day)),
        });
        toast(T("restart_saved", { next: j.next }));
        $("#rs-next-s").textContent = j.next;
      } catch (e) { /* shown */ }
    }
    $$("input", box).forEach((i) => i.addEventListener("change", saveRestarts));
  }

  if (page === "problems") {
    const copy = $("#copy-report");
    if (copy) copy.addEventListener("click", async () => {
      const text = ($("#report") || {}).textContent || "";
      try { await navigator.clipboard.writeText(text); }
      catch (e) { const ta = document.createElement("textarea"); ta.value = text; document.body.append(ta); ta.select(); try { document.execCommand("copy"); } catch (e2) { /* ignore */ } ta.remove(); }
      toast(T("toast_report_copied"));
    });
    $$("[data-disable]").forEach((b) => b.addEventListener("click", async () => {
      try { await api("/api/mods/toggle", { wid: b.dataset.disable, enabled: false }); toast(T("toast_mod_disabled", { title: b.dataset.title })); b.disabled = true; } catch (e) { /* shown */ }
    }));
  }

  if (page === "mods") {
    let found = null;
    const pv = $("#mod-preview");
    $("#mod-search").addEventListener("submit", async (e) => {
      e.preventDefault();
      const url = $("#mod-url").value.trim();
      if (!url) return toast(T("mod_paste_first"), true);
      pv.hidden = true; $("#mod-searching").hidden = false;
      try {
        const j = await api("/api/mods/lookup", { url });
        found = j.mod;
        $("#pv-title").textContent = found.title;
        $("#pv-meta").textContent = [found.wid, (found.size / 1048576).toFixed(1) + " MB"].join(" · ");
        const th = $("#pv-thumb");
        if (found.preview && /^https:\/\//.test(found.preview)) { th.innerHTML = ""; const img = new Image(); img.alt = ""; img.referrerPolicy = "no-referrer"; img.src = found.preview; th.append(img); }
        const tags = $("#pv-tags"); tags.innerHTML = "";
        const tg = (txt, cls) => { const s = document.createElement("span"); s.className = "tag " + (cls || ""); s.textContent = txt; tags.append(s); };
        if (found.b42 === true) tg(T("compat_b42"), "green"); else if (found.b42 === false) tg(T("only_b41"), "amber"); else tg(T("compat_unknown"));
        tg(found.maps.length ? T("has_map", { name: found.maps.join(", ") }) : T("no_map"));
        if (found.installed) tg(T("already_installed"), "blue");
        const ids = $("#pv-ids"); ids.innerHTML = "";
        found.mod_ids.forEach((id) => {
          const l = document.createElement("label"); l.className = "row mono small"; l.style.cssText = "gap:8px;align-items:center;min-height:32px";
          const c = document.createElement("input"); c.type = "checkbox"; c.checked = true; c.value = id; c.style.cssText = "width:18px;height:18px;accent-color:#A3E635";
          l.append(c, document.createTextNode(id)); ids.append(l);
        });
        $("#pv-noids").hidden = found.mod_ids.length > 0;
        $("#pv-manual-l").hidden = found.mod_ids.length > 0;
        pv.hidden = false;
      } catch (err) { /* shown */ }
      $("#mod-searching").hidden = true;
    });
    $("#pv-cancel").addEventListener("click", () => { pv.hidden = true; found = null; });
    $("#pv-add").addEventListener("click", async () => {
      if (!found) return;
      let ids = $$("#pv-ids input:checked").map((c) => c.value);
      if (!found.mod_ids.length) ids = ($("#pv-manual").value || "").split(/[;,\s]+/).map((s) => s.replace(/^\\+/, "").trim()).filter(Boolean);
      if (!ids.length) return toast(T("mod_pick_id"), true);
      if (found.b42 === false && (await ask({ title: T("ask_b41_mod"), text: T("ask_b41_mod_text"), ok: T("btn_add_anyway"), danger: true })) === null) return;
      try { const j = await api("/api/mods/add", { wid: found.wid, mod_ids: ids }); toast(j.msg); reload(); } catch (e) { /* shown */ }
    });
    document.addEventListener("click", async (e) => {
      const mv = e.target.closest("[data-move]"), rm = e.target.closest("[data-remove]"), op = e.target.closest("[data-mods]");
      try {
        if (mv) { await api("/api/mods/move", { wid: mv.dataset.wid, dir: mv.dataset.move }); reload(100); }
        if (rm) {
          if ((await ask({ title: T("ask_remove_mod", { title: rm.dataset.title }), text: T("ask_remove_mod_text"), ok: T("remove"), danger: true })) === null) return;
          const j = await api("/api/mods/remove", { wid: rm.dataset.remove }); toast(j.msg); reload();
        }
        if (op && op.dataset.mods === "check") { toast(T("checking_updates")); const j = await api("/api/mods/check", {}); toast(j.msg); reload(1500); }
        if (op && op.dataset.mods === "apply") {
          if ((await ask({ title: T("ask_apply_mods"), text: T("ask_apply_mods_text"), ok: T("btn_apply_restart") })) === null) return;
          await api("/api/mods/apply", {}); pollJobSoon();
        }
      } catch (err) { /* shown */ }
    });
    $$("[data-toggle]").forEach((c) => c.addEventListener("change", async () => {
      if (c.checked && c.dataset.b41 === "1" && (await ask({ title: T("ask_b41_mod"), text: T("ask_b41_mod_text"), ok: T("btn_enable_anyway"), danger: true })) === null) { c.checked = false; return; }
      try { await api("/api/mods/toggle", { wid: c.dataset.toggle, enabled: c.checked }); reload(200); } catch (e) { c.checked = !c.checked; }
    }));
  }

  if (page === "console") {
    const out = $("#out");
    let first = true;
    $("#cmd-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const cmd = $("#cmd").value.trim(); if (!cmd) return toast(T("err_empty_command"), true);
      try {
        const j = await api("/api/command", { cmd });
        if (first) { out.innerHTML = ""; first = false; }
        const blk = document.createElement("div");
        const c = document.createElement("div"); c.innerHTML = '<span style="color:var(--acc)">&gt;</span> '; c.append(document.createTextNode(cmd));
        const r = document.createElement("div"); r.className = "res"; r.textContent = j.out;
        blk.append(c, r); out.append(blk); out.scrollTop = out.scrollHeight;
        $("#cmd").value = "";
      } catch (err) { /* shown */ }
    });
    $$("[data-cmd]").forEach((b) => b.addEventListener("click", () => { $("#cmd").value = b.dataset.cmd; $("#cmd").focus(); }));
    let filt = "all", lines = [];
    const LV = { info: "INFO", conn: T("lv_conn"), warn: T("lv_warn"), err: T("lv_err"), backup: "BACKUP", spam: "SPAM" };
    function draw() {
      const hide = $("#hide-spam").checked;
      const box = $("#logs");
      const show = lines.filter((l) => (!hide || l.type !== "spam") && (filt === "all" || l.type === filt)).slice(-400);
      const atEnd = box.scrollTop + box.clientHeight >= box.scrollHeight - 40;
      box.innerHTML = "";
      if (!show.length) { const s = document.createElement("span"); s.className = "mut"; s.textContent = T("no_log_lines"); box.append(s); }
      const frag = document.createDocumentFragment();
      show.forEach((l) => {
        const d = document.createElement("div"); d.className = "ln";
        const a = document.createElement("span"); a.className = "tm"; a.textContent = l.t;
        const b = document.createElement("span"); b.className = "lv " + l.type; b.textContent = LV[l.type] || l.type;
        const c = document.createElement("span"); c.className = "ms"; c.textContent = l.msg;
        d.append(a, b, c); frag.append(d);
      });
      box.append(frag);
      if (atEnd) box.scrollTop = box.scrollHeight;
      const spam = lines.filter((l) => l.type === "spam").length;
      $("#log-foot").textContent = T(show.length === 1 ? "log_foot1" : "log_foot", { n: show.length, spam: hide ? spam : 0 }) + ($("#live").checked ? " · " + T("live_on") : " · " + T("live_off"));
    }
    async function load() { try { const j = await api("/api/logs"); lines = j.lines; draw(); } catch (e) { /* shown */ } }
    $$("#lfilter button").forEach((b) => b.addEventListener("click", () => { filt = b.dataset.f; $$("#lfilter button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); }); draw(); }));
    $("#hide-spam").addEventListener("change", draw);
    $("#live").addEventListener("change", draw);
    setInterval(() => { if ($("#live").checked && !document.hidden) load(); }, 4000);
    load();
    $("#dl-log").addEventListener("click", (e) => {
      e.preventDefault();
      const blob = new Blob([lines.map((l) => l.msg).join("\n")], { type: "text/plain" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "server-console.txt"; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    });
  }

  if (page === "files") {
    const box = $("#files"), root = box.dataset.root, here = box.dataset.path;
    const bad = (v) => !v || v === "." || v === ".." || /[\/\\]/.test(v);
    $("#f-mkdir").addEventListener("click", async () => {
      const name = await ask({ title: T("ask_new_folder"), text: T("ask_new_folder_text"), input: true, placeholder: T("ask_new_folder_ph"), ok: T("btn_create") });
      if (name === null) return;
      if (bad(name.trim())) return toast(T("err_files_name"), true);
      try { const j = await api("/api/files/mkdir", { root, path: here, name: name.trim() }); toast(j.msg); reload(500); } catch (e) { /* shown */ }
    });
    const up = $("#f-upload");
    $("#f-upload-l").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); up.click(); } });
    up.addEventListener("change", async () => {
      if (!up.files.length) return;
      const fd = new FormData(); fd.append("root", root); fd.append("path", here);
      for (const f of up.files) fd.append("files", f, f.name);
      toast(T("uploading", { n: up.files.length }));
      try {
        const r = await fetch("/api/files/upload", { method: "POST", body: fd, headers: { "X-CSRF-Token": CSRF } });
        let j = {}; try { j = await r.json(); } catch (e) { /* not json */ }
        if (r.status === 413) toast(T("err_files_too_big"), true);
        else if (!r.ok || j.ok === false) toast(j.error || T("err_generic"), true);
        else { toast(j.msg); reload(700); }
      } catch (e) { toast(T("err_network"), true); }
      up.value = "";
    });
    box.addEventListener("click", async (e) => {
      const rn = e.target.closest("[data-frename]"), dl = e.target.closest("[data-fdelete]");
      if (rn) {
        const d = $("#dlg-input");
        const p = ask({ title: T("ask_rename"), text: T("ask_rename_text", { name: rn.dataset.name }), input: true, ok: T("btn_rename") });
        if (d) { d.value = rn.dataset.name; d.select(); }
        const name = await p;
        if (name === null || name.trim() === rn.dataset.name) return;
        if (bad(name.trim())) return toast(T("err_files_name"), true);
        try { const j = await api("/api/files/rename", { root, path: rn.dataset.frename, name: name.trim() }); toast(j.msg); reload(500); } catch (err) { /* shown */ }
      }
      if (dl) {
        const ok = await ask({ title: T("ask_delete_file", { name: dl.dataset.name }), text: T(dl.dataset.dir ? "ask_delete_dir_text" : "ask_delete_file_text"), ok: T("btn_delete"), danger: true });
        if (ok === null) return;
        try {
          const j = await api("/api/files/delete", { root, path: dl.dataset.fdelete }); toast(j.msg);
          const ed = $("#editor");
          setTimeout(() => { location.href = ed && ed.dataset.path === dl.dataset.fdelete ? `/files?root=${root}&path=${encodeURIComponent(here)}` : location.href.split("#")[0]; }, 500);
        } catch (err) { /* shown */ }
      }
    });
    const ta = $("#ed-text");
    if (ta) {
      const ed = $("#editor");
      let saved = ta.value;
      const mark = () => { const dirty = ta.value !== saved; $("#ed-dirty").hidden = !dirty; document.body.dataset.dirty = dirty ? "1" : ""; };
      ta.addEventListener("input", mark);
      ta.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); $("#ed-save").click(); }
      });
      $("#ed-save").addEventListener("click", async () => {
        try { const j = await api("/api/files/save", { root: ed.dataset.root, path: ed.dataset.path, text: ta.value }); saved = ta.value; mark(); toast(j.msg); } catch (e) { /* shown */ }
      });
      window.addEventListener("beforeunload", (e) => { if (ta.value !== saved) { e.preventDefault(); e.returnValue = T("ask_leave_unsaved"); } });
      if (location.hash === "#editor") ed.scrollIntoView({ block: "start" });
    }
  }

  if (page === "backups") {
    $("#create").addEventListener("click", async () => {
      const note = await ask({ title: T("btn_backup_now"), text: T("ask_backup_text"), input: true, placeholder: T("ask_backup_ph"), ok: T("btn_create_backup") });
      if (note === null) return;
      try { await api("/api/backups/create", { note }); pollJobSoon(); } catch (e) { /* shown */ }
    });
    document.addEventListener("click", async (e) => {
      const rs = e.target.closest("[data-restore]"), dl = e.target.closest("[data-delete]");
      if (rs) {
        const word = T("restore_word");
        const v = await ask({ title: T("ask_restore", { when: rs.dataset.when }), text: T("ask_restore_text"), need: word, ok: T("btn_restore"), danger: true });
        if (v === null) return;
        try { await api("/api/backups/restore", { name: rs.dataset.restore, confirm: v }); pollJobSoon(); } catch (err) { /* shown */ }
      }
      if (dl) {
        if ((await ask({ title: T("ask_delete_backup"), text: T("ask_delete_backup_text", { when: dl.dataset.when }), ok: T("btn_delete"), danger: true })) === null) return;
        try { const j = await api("/api/backups/delete", { name: dl.dataset.delete }); toast(j.msg); reload(); } catch (err) { /* shown */ }
      }
    });
    $$("#bfilter button").forEach((b) => b.addEventListener("click", () => {
      $$("#bfilter button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
      let n = 0; $$("#btable tbody tr").forEach((r) => { r.hidden = b.dataset.f !== "all" && r.dataset.kind !== b.dataset.f; if (!r.hidden) n++; });
      if ($("#bnone")) $("#bnone").hidden = n > 0;
    }));
    const sched = $("#sched");
    let mode = ($("#mode .on") || {}).dataset ? $("#mode .on").dataset.mode : "interval";
    async function saveSched() {
      const v = (n) => sched.querySelector(`[name="${n}"]`);
      try {
        const j = await api("/api/backups/schedule", {
          enabled: v("enabled").checked, mode, every_hours: v("every_hours").value, times: v("times").value,
          keep_auto: v("keep_auto").value, keep_manual: v("keep_manual").value, keep_safety: v("keep_safety").value, announce: v("announce").checked,
        });
        toast(T("sched_saved", { next: j.next }));
      } catch (e) { /* shown */ }
    }
    $$("input", sched).forEach((i) => i.addEventListener("change", saveSched));
    $$("#mode button").forEach((b) => b.addEventListener("click", () => {
      mode = b.dataset.mode; $$("#mode button").forEach((x) => x.classList.toggle("on", x === b));
      $$("[data-show]", sched).forEach((r) => { r.hidden = r.dataset.show !== mode; }); saveSched();
    }));
  }
})();

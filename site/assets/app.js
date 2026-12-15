/* Daily FSD — 화면 동작 */
(function () {
  "use strict";
  var D = window.__FSD__ || {};
  var doc = document.documentElement;
  doc.classList.remove("no-js");
  doc.classList.add("js");
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ── 한국 시간 기준 날짜 ── */
  function kstNow() { return new Date(Date.now() + 9 * 3600e3); }
  function kstDayUTC() { var k = kstNow(); return Date.UTC(k.getUTCFullYear(), k.getUTCMonth(), k.getUTCDate()); }
  function dayUTC(s) { var p = s.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
  function diffDays(s) { return Math.round((kstDayUTC() - dayUTC(s)) / 864e5); }

  $$("[data-since]").forEach(function (el) { el.textContent = "D+" + diffDays(el.getAttribute("data-since")); });
  $$("[data-until]").forEach(function (el) {
    var v = el.getAttribute("data-until"); if (!v) return;
    var d = -diffDays(v);
    el.textContent = d > 0 ? "D-" + d : d === 0 ? "D-DAY" : (el.classList.contains("h-dd") ? "종료" : "D+" + (-d));
  });

  /* ── 다음 자동 업데이트까지 ── */
  var nu = $("#nextUpdate");
  if (nu && D.times && D.times.length) {
    var slots = D.times.map(function (t) { var p = t.split(":"); return (+p[0]) * 60 + (+p[1]); }).sort(function (a, b) { return a - b; });
    var pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var tick = function () {
      var k = kstNow();
      var sec = k.getUTCHours() * 3600 + k.getUTCMinutes() * 60 + k.getUTCSeconds();
      var next = null;
      for (var i = 0; i < slots.length; i++) { if (slots[i] * 60 > sec) { next = slots[i] * 60; break; } }
      if (next === null) next = slots[0] * 60 + 86400;
      var r = next - sec;
      nu.textContent = pad(Math.floor(r / 3600)) + ":" + pad(Math.floor(r % 3600 / 60)) + ":" + pad(r % 60);
    };
    tick(); setInterval(tick, 1000);
  }

  /* ── 상단 메뉴 ── */
  var nav = $("#nav"), hero = $(".hero");
  var links = $$(".links a");
  var secs = links.map(function (a) { var h = a.getAttribute("href"); return h.charAt(0) === "#" ? $(h) : null; }).filter(Boolean);
  var onScroll = function () {
    var y = window.scrollY;
    nav.classList.toggle("solid", !hero || y > hero.offsetHeight - nav.offsetHeight - 10);
    var cur = null;
    secs.forEach(function (s) { if (s.getBoundingClientRect().top - nav.offsetHeight - 40 <= 0) cur = s.id; });
    links.forEach(function (a) { a.classList.toggle("on", a.getAttribute("href") === "#" + cur && !a.classList.contains("cta")); });
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ── 경로 탭 ── */
  var tiles = $$(".ptile");
  tiles.forEach(function (t) {
    t.addEventListener("click", function () {
      var id = t.getAttribute("data-path");
      tiles.forEach(function (x) { var on = x === t; x.classList.toggle("is-on", on); x.setAttribute("aria-selected", on ? "true" : "false"); });
      $$(".ppanel").forEach(function (p) { p.classList.toggle("is-on", p.id === "panel-" + id); });
    });
  });

  /* ── 쟁점 청/적 전환(모바일) ── */
  var fg = $("#fgrid");
  $$(".fswitch button").forEach(function (b) {
    b.addEventListener("click", function () {
      var f = b.getAttribute("data-f");
      $$(".fswitch button").forEach(function (x) { x.classList.toggle("is-on", x === b); });
      fg.classList.toggle("show-pos", f === "pos");
      fg.classList.toggle("show-neg", f === "neg");
    });
  });

  /* ── EU 표결 계산기 ── */
  var grid = $("#euGrid");
  if (grid && $("#euN")) {
    var chips = $$(".ec", grid);
    var total = chips.reduce(function (s, c) { return s + parseFloat(c.getAttribute("data-pop")); }, 0);
    var base = function (c) { var st = c.getAttribute("data-st"); return st === "approved" || st === "declared" || st === "support"; };
    var setYes = function (c, on) { c.classList.toggle("yes", on); c.setAttribute("aria-pressed", on ? "true" : "false"); };
    var calc = function () {
      var yes = chips.filter(function (c) { return c.classList.contains("yes"); });
      var n = yes.length;
      var pop = yes.reduce(function (s, c) { return s + parseFloat(c.getAttribute("data-pop")); }, 0) / total * 100;
      var against = 27 - n; // 기권 · 반대 합(봉쇄 소수 판정은 반대만 세므로 보수적으로 표시)
      $("#euN").textContent = n;
      $("#euP").textContent = pop.toFixed(1);
      $("#euNBar").style.width = (n / 27 * 100).toFixed(1) + "%";
      $("#euPBar").style.width = Math.min(100, pop).toFixed(1) + "%";
      var v = $("#euVerdict");
      var pass = n >= 15 && pop >= 65;
      v.setAttribute("data-pass", pass ? "y" : "n");
      if (pass) v.innerHTML = "가결 요건 충족";
      else {
        var parts = [];
        if (n < 15) parts.push("<b>" + (15 - n) + "개국</b>");
        if (pop < 65) parts.push("<b>" + (65 - pop).toFixed(1) + "%p</b>");
        v.innerHTML = "가결까지 " + parts.join(" · ") + " 부족";
      }
      return against;
    };
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        setYes(c, !c.classList.contains("yes"));
        $$(".eu-presets button").forEach(function (b) { b.classList.remove("is-on"); });
        calc();
      });
    });
    var presets = {
      now: function (c) { return base(c); },
      es: function (c) { return base(c) || c.getAttribute("data-c") === "ES"; },
      pl: function (c) { return base(c) || c.getAttribute("data-c") === "PL"; },
      none: function (c) { return base(c) && c.getAttribute("data-c") !== "DE"; }
    };
    $$(".eu-presets button").forEach(function (b) {
      b.addEventListener("click", function () {
        var f = presets[b.getAttribute("data-preset")];
        chips.forEach(function (c) { setYes(c, f(c)); });
        $$(".eu-presets button").forEach(function (x) { x.classList.toggle("is-on", x === b); });
        calc();
      });
    });
    calc();
  }

  /* ── 내 차 확인 ── */
  var ck = $("#checker");
  if (ck) {
    var sel = { origin: null, hw: null };
    var res = $("#ckResult");
    var pick = function (k, v) {
      sel[k] = v;
      $$('[data-k="' + k + '"]', ck).forEach(function (b) { b.setAttribute("aria-checked", b.getAttribute("data-v") === v ? "true" : "false"); });
      render();
    };
    var render = function () {
      var o = sel.origin, h = sel.hw, html;
      if (!o && !h) { html = '<span class="lab">결과</span><p class="ck-empty">생산지와 컴퓨터를 고르면 결과가 나옵니다.</p>'; }
      else if (!o || !h) { html = '<span class="lab">결과</span><p class="ck-empty">' + (!o ? "생산지를 골라 주세요." : "FSD 컴퓨터(HW4 · HW3)를 골라 주세요.") + "</p>"; }
      else if (o === "us" && h === "hw4") {
        html = '<span class="lab">미국산 · HW4</span><p class="ck-big">지금 쓸 수 있습니다</p><span class="ck-tag green">국내 배포 중</span>' +
          '<p class="ck-desc">미국 생산 차는 한 · 미 FTA에 따라 미국 기준을 충족하면 국내 기준을 충족한 것으로 봅니다. 감독형 FSD 구매 또는 구독이 필요합니다.</p>';
      } else if (o === "us" && h === "hw3") {
        html = '<span class="lab">미국산 · HW3</span><p class="ck-big">지금 쓸 수 있습니다<br><small style="font-size:.55em;opacity:.7">v14 Lite</small></p><span class="ck-tag green">2026년 7월부터 배포</span>' +
          '<p class="ck-desc">2026년 7월 10일부터 미국산 HW3 모델 3 · Y 가운데 FSD가 활성화된 차량에 v14 Lite가 순차 배포되고 있습니다.</p>';
      } else if (o === "cn" && h === "hw4") {
        html = '<span class="lab">중국산 · HW4</span><p class="ck-big">' + (D.head || "") + " 유력</p>" +
          '<span class="ck-tag red">국토부 특례 심사 중</span>' +
          '<p class="ck-desc">특례가 나면 가장 먼저 대상이 될 가능성이 큰 차입니다. 현재 추정으로 이 구간 확률은 ' + D.headp + "%, 2027년 안에 열릴 확률은 " + D.in2027 + "%입니다. 국내판은 도심 핸즈온 · 운전자 감시 강화 같은 조건이 붙을 수 있습니다. " +
          '<a href="#verdict" style="color:#fff">근거 보기 →</a></p>';
      } else {
        html = '<span class="lab">중국산 · HW3</span><p class="ck-big">HW4보다 늦거나<br>불확실합니다</p><span class="ck-tag">계획 공개 안 됨</span>' +
          '<p class="ck-desc">' + (D.hw3 || "") + "</p>";
      }
      res.innerHTML = html;
    };
    $$("[data-k]", ck).forEach(function (b) { b.addEventListener("click", function () { pick(b.getAttribute("data-k"), b.getAttribute("data-v")); }); });
    var vin = $("#vin");
    vin.addEventListener("input", function () {
      var v = vin.value.toUpperCase().replace(/[^A-Z0-9]/g, "");
      if (v.length < 3) return;
      var p = v.slice(0, 3);
      if (p === "LRW") pick("origin", "cn");
      else if (/^(5YJ|7SA|7G2)$/.test(p)) pick("origin", "us");
      else { sel.origin = null; $$('[data-k="origin"]', ck).forEach(function (b) { b.setAttribute("aria-checked", "false"); }); res.innerHTML = '<span class="lab">결과</span><p class="ck-empty">"' + p + '"로 시작하는 차대번호는 확인되지 않습니다. 등록증의 차대번호를 다시 확인해 주세요.</p>'; }
    });
  }

  /* ── 뉴스 ── */
  var list = $("#nlist");
  if (list) {
    var items = $$(".ni", list);
    var now = Date.now();
    items.forEach(function (li) {
      var at = Date.parse(li.getAttribute("data-at"));
      if (now - at < 24 * 3600e3) {
        var a = $("a", li);
        var m = document.createElement("b"); m.className = "newmark"; m.textContent = "NEW";
        a.insertBefore(m, a.firstChild);
      }
    });
    var filter = "all", expanded = false;
    var more = $("#nMore");
    var apply = function () {
      var shown = 0, matched = 0;
      items.forEach(function (li) {
        var r = li.getAttribute("data-r"), k = li.getAttribute("data-key") === "y";
        var ok = filter === "all" || (filter === "key" && k) || r === filter ||
          (filter === "CN" && (r === "CN" || r === "JP")) || (filter === "US" && (r === "US" || r === "GL"));
        li.classList.toggle("f-out", !ok);
        if (ok) { matched++; li.classList.toggle("hidden-more", !expanded && matched > 20); if (expanded || matched <= 20) shown++; }
      });
      more.style.display = matched > shown ? "" : "none";
      var empty = $(".n-empty", list);
      if (!matched && !empty) { var e = document.createElement("li"); e.className = "n-empty"; e.textContent = "해당 분류의 최근 기사가 없습니다."; list.appendChild(e); }
      if (matched && empty) empty.remove();
    };
    $$(".ntabs button").forEach(function (b) {
      b.addEventListener("click", function () {
        filter = b.getAttribute("data-r"); expanded = false;
        $$(".ntabs button").forEach(function (x) { x.classList.toggle("is-on", x === b); });
        apply();
      });
    });
    more.addEventListener("click", function () { expanded = true; apply(); });
    apply();
  }

  /* ── 예상 추이 차트 ── */
  var vt = $("#vtChart");
  if (vt && +($("#vTrend").getAttribute("data-n")) >= 3) {
    fetch("/data/fsd.json", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      var h = d.history || [];
      if (h.length < 3) return;
      var W = 1000, H = 220, L = 40, R = 16, T = 16, B = 30;
      var x = function (i) { return L + (W - L - R) * (h.length === 1 ? 0.5 : i / (h.length - 1)); };
      var y = function (v) { return T + (H - T - B) * (1 - v / 100); };
      var line = function (key) { return h.map(function (p, i) { return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p[key]).toFixed(1); }).join(" "); };
      var s = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="예상 추이">';
      [0, 25, 50, 75, 100].forEach(function (v) {
        s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#262a30" stroke-width="1"/>';
        s += '<text x="' + (L - 8) + '" y="' + (y(v) + 4) + '" fill="rgba(255,255,255,.4)" font-size="11" text-anchor="end">' + v + "%</text>";
      });
      var step = Math.max(1, Math.ceil(h.length / 8));
      h.forEach(function (p, i) {
        if (i % step === 0 || i === h.length - 1) {
          var dd = p.d.split("-");
          s += '<text x="' + x(i) + '" y="' + (H - 8) + '" fill="rgba(255,255,255,.4)" font-size="11" text-anchor="middle">' + (+dd[1]) + "." + (+dd[2]) + "</text>";
        }
      });
      s += '<path d="' + line("in2027") + '" fill="none" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>';
      s += '<path d="' + line("hp") + '" fill="none" stroke="#e31937" stroke-width="2.5" stroke-linejoin="round"/>';
      var last = h[h.length - 1];
      s += '<circle cx="' + x(h.length - 1) + '" cy="' + y(last.in2027) + '" r="4" fill="#fff"/>';
      s += '<circle cx="' + x(h.length - 1) + '" cy="' + y(last.hp) + '" r="4" fill="#e31937"/>';
      s += "</svg>";
      s += '<div style="display:flex;gap:16px;margin-top:8px;font-size:12.5px;color:rgba(255,255,255,.6)"><span><i style="display:inline-block;width:14px;height:3px;background:#fff;vertical-align:middle;margin-right:6px"></i>2027년 안 허용 확률</span><span><i style="display:inline-block;width:14px;height:3px;background:#e31937;vertical-align:middle;margin-right:6px"></i>최유력 구간 확률</span></div>';
      vt.innerHTML = s;
    }).catch(function () {});
  }

  /* ── 공유 ── */
  var toast = $("#toast"), tt;
  var say = function (m) { toast.textContent = m; toast.classList.add("on"); clearTimeout(tt); tt = setTimeout(function () { toast.classList.remove("on"); }, 1800); };
  var url = location.href.split("#")[0];
  var copy = function () {
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { say("링크를 복사했습니다"); }, function () { say(url); });
    else say(url);
  };
  var sb = $("#shareBtn"), cb = $("#copyBtn");
  var ogt = document.querySelector('meta[property="og:title"]');
  var sTitle = (sb && sb.getAttribute("data-title")) || (ogt && ogt.content) || document.title;
  if (sb && sb.getAttribute("data-url")) url = sb.getAttribute("data-url");
  if (sb) sb.addEventListener("click", function () {
    if (navigator.share) navigator.share({ title: sTitle, text: sTitle, url: url }).catch(function () {});
    else copy();
  });
  if (cb) cb.addEventListener("click", copy);

  /* ── 홈 화면 추가(앱 설치) ── */
  if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(function () {});
  var ab = $("#appBtn"), sheet = $("#appSheet");
  if (ab && sheet) {
    var ua = navigator.userAgent || "";
    var ios = /iPhone|iPad|iPod/i.test(ua) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(ua));
    var android = /Android/i.test(ua);
    var standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
    var kakao = /KAKAOTALK/i.test(ua);
    var inapp = kakao || /NAVER\(inapp|Instagram|FBAN|FBAV|Line\/|BAND\/|DaumApps|everytimeApp/i.test(ua);
    var deferred = null;
    if (!standalone && (ios || android)) ab.hidden = false;
    window.addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); deferred = e; if (!standalone) ab.hidden = false; });
    var closeSheet = function () { sheet.hidden = true; };
    window.addEventListener("appinstalled", function () { ab.hidden = true; deferred = null; closeSheet(); say("홈 화면에 추가했습니다"); });
    $$("[data-close]", sheet).forEach(function (el) { el.addEventListener("click", closeSheet); });
    var steps = function () {
      if (inapp) return ["화면의 <b>⋯ 또는 ⋮ 메뉴</b>를 누르세요", "<b>다른 브라우저로 열기</b>(기본 브라우저로 열기)를 누르세요", "열린 브라우저에서 <b>앱 설치</b>를 한 번 더 누르면 됩니다"];
      if (ios) return ["<b>공유 버튼(□↑)</b>을 누르세요 — 안 보이면 주소창 옆 <b>⋯</b> 메뉴 안에 있어요", "목록을 올려 <b>홈 화면에 추가</b>를 누르세요", "오른쪽 위 <b>추가</b>를 누르면 끝입니다"];
      return ["브라우저 오른쪽 위 <b>⋮ 메뉴</b>를 누르세요 (삼성 인터넷은 아래쪽 <b>≡</b>)", "<b>홈 화면에 추가</b> 또는 <b>앱 설치</b>를 누르세요", "<b>설치</b>(추가)를 누르면 끝입니다"];
    };
    ab.addEventListener("click", function () {
      if (deferred) {
        var p = deferred; deferred = null;
        p.prompt();
        if (p.userChoice) p.userChoice.then(function (r) { if (r && r.outcome === "accepted") ab.hidden = true; });
        return;
      }
      $("#asSteps").innerHTML = steps().map(function (t) { return "<li><span>" + t + "</span></li>"; }).join("");
      var ext = $("#asExt");
      ext.hidden = !kakao;
      if (kakao) ext.href = "kakaotalk://web/openExternal?url=" + encodeURIComponent(location.href);
      sheet.hidden = false;
    });
  }

  /* ── 스크롤 등장 ── */
  if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var targets = $$(".sec-head, .card, .fcard, .tl-i, .ptile, .v-box, .v-main, .faq details");
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    targets.forEach(function (t) {
      if (t.getBoundingClientRect().top < window.innerHeight) return;
      t.classList.add("rv"); io.observe(t);
    });
  }
})();

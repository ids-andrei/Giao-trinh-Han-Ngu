/* Tự học theo Giáo trình Hán Ngữ - chức năng chung
 * - Đọc tiếng Trung bằng Web Speech API (zh-CN)
 * - Chấm bài tập: trắc nghiệm, điền từ, sắp xếp câu
 * - Luyện viết chữ Hán (Hanzi Writer nếu có mạng, nếu không thì bảng vẽ tay)
 * - Lưu tiến độ học trong localStorage
 */
(function () {
  "use strict";

  /* ---------------- Speech ---------------- */
  var synth = window.speechSynthesis;
  var zhVoices = [];
  var LS_VOICE = "hanngu-voice", LS_RATE = "hanngu-rate";

  function loadVoices() {
    if (!synth) return;
    zhVoices = synth.getVoices().filter(function (v) {
      return /^zh(-|_)?(CN|cn|Hans)?/.test(v.lang) && !/HK|TW|yue/i.test(v.lang + v.name);
    });
    if (!zhVoices.length) {
      zhVoices = synth.getVoices().filter(function (v) { return /^zh/i.test(v.lang); });
    }
    var sel = document.getElementById("voiceSel");
    if (sel) {
      var saved = localStorage.getItem(LS_VOICE);
      sel.innerHTML = "";
      zhVoices.forEach(function (v, i) {
        var o = document.createElement("option");
        o.value = v.name; o.textContent = v.name.replace(/Microsoft |Google /, "").slice(0, 28);
        if (v.name === saved) o.selected = true;
        sel.appendChild(o);
      });
    }
    var warn = document.getElementById("warnVoice");
    if (warn) warn.style.display = (synth && zhVoices.length) ? "none" : "block";
  }
  function currentVoice() {
    var name = localStorage.getItem(LS_VOICE);
    for (var i = 0; i < zhVoices.length; i++) if (zhVoices[i].name === name) return zhVoices[i];
    // Ưu tiên giọng tự nhiên (Natural/Online) nếu có
    for (var j = 0; j < zhVoices.length; j++) if (/Natural|Online|Xiaoxiao|Yunxi/i.test(zhVoices[j].name)) return zhVoices[j];
    return zhVoices[0] || null;
  }
  function baseRate() { return parseFloat(localStorage.getItem(LS_RATE) || "0.85"); }

  function speak(text, opts) {
    opts = opts || {};
    if (!synth) { alert("Trình duyệt không hỗ trợ đọc. Hãy dùng Chrome hoặc Edge."); return; }
    if (!opts.queue) synth.cancel();
    var u = new SpeechSynthesisUtterance(text);
    u.lang = "zh-CN";
    var v = currentVoice(); if (v) u.voice = v;
    u.rate = opts.rate || baseRate();
    if (opts.onend) u.onend = opts.onend;
    synth.speak(u);
    return u;
  }
  window.hnSpeak = speak;

  if (synth) {
    loadVoices();
    if (typeof synth.onvoiceschanged !== "undefined") synth.onvoiceschanged = loadVoices;
    setTimeout(loadVoices, 800);
  }

  document.addEventListener("change", function (e) {
    if (e.target.id === "voiceSel") localStorage.setItem(LS_VOICE, e.target.value);
    if (e.target.id === "rateSel") localStorage.setItem(LS_RATE, e.target.value);
  });

  /* ---------------- Click handlers ---------------- */
  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-say]");
    if (t) {
      e.preventDefault();
      var rate = t.getAttribute("data-rate");
      speak(t.getAttribute("data-say"), { rate: rate ? parseFloat(rate) : null });
      return;
    }
    var b;
    if ((b = e.target.closest(".opt"))) return pickOpt(b);
    if ((b = e.target.closest(".chip"))) return moveChip(b);
    if ((b = e.target.closest("[data-check]"))) return checkExercise(b.closest(".exercise"));
    if ((b = e.target.closest("[data-toggle-ans]"))) {
      var ex = b.closest(".exercise");
      ex.classList.toggle("show-ans");
      b.textContent = ex.classList.contains("show-ans") ? "Ẩn đáp án" : "Xem đáp án";
      return;
    }
    if ((b = e.target.closest("[data-reset]"))) return resetExercise(b.closest(".exercise"));
    if ((b = e.target.closest("[data-toggle-class]"))) {
      var target = document.querySelector(b.getAttribute("data-target"));
      if (target) target.classList.toggle(b.getAttribute("data-toggle-class"));
      return;
    }
    if ((b = e.target.closest("[data-play-dialogue]"))) return playDialogue(b);
    if ((b = e.target.closest("[data-mark-done]"))) return toggleDone(b);
  });

  /* ---------------- Dialogue ---------------- */
  var playingToken = 0;
  function playDialogue(btn) {
    var box = document.getElementById(btn.getAttribute("data-play-dialogue"));
    if (!box) return;
    var lines = Array.prototype.slice.call(box.querySelectorAll(".line[data-text]"));
    var token = ++playingToken;
    synth && synth.cancel();
    var slow = btn.hasAttribute("data-slow");
    var i = 0;
    function next() {
      lines.forEach(function (l) { l.classList.remove("playing"); });
      if (token !== playingToken || i >= lines.length) return;
      var l = lines[i++];
      l.classList.add("playing");
      speak(l.getAttribute("data-text"), { rate: slow ? 0.6 : null, queue: true, onend: function () { setTimeout(next, 350); } });
    }
    next();
  }

  /* ---------------- Exercises ---------------- */
  function pickOpt(b) {
    var q = b.closest(".q");
    if (q.classList.contains("locked")) return;
    q.querySelectorAll(".opt").forEach(function (o) { o.classList.remove("chosen"); });
    b.classList.add("chosen");
  }

  function moveChip(c) {
    var q = c.closest(".q");
    if (q.classList.contains("locked")) return;
    var built = q.querySelector(".built");
    if (c.parentNode === built) {
      var src = q.querySelector('.chips .chip[data-id="' + c.getAttribute("data-id") + '"]');
      if (src) src.classList.remove("used");
      c.remove();
    } else {
      if (c.classList.contains("used")) return;
      c.classList.add("used");
      var clone = c.cloneNode(true);
      clone.classList.remove("used");
      built.appendChild(clone);
    }
  }

  // Chuẩn hoá để so sánh: bỏ khoảng trắng, dấu câu, viết thường
  function norm(s) {
    return (s || "").toLowerCase()
      .replace(/[\s\u3000，。？！、,.?!;；:："“”'‘’…·\-—()（）]/g, "")
      .replace(/ü/g, "v").replace(/u:/g, "v");
  }
  var TONE_MAP = { "ā":"a","á":"a","ǎ":"a","à":"a","ē":"e","é":"e","ě":"e","è":"e","ī":"i","í":"i","ǐ":"i","ì":"i",
    "ō":"o","ó":"o","ǒ":"o","ò":"o","ū":"u","ú":"u","ǔ":"u","ù":"u","ǖ":"v","ǘ":"v","ǚ":"v","ǜ":"v","ń":"n","ň":"n","ǹ":"n","ḿ":"m" };
  function stripTones(s) {
    return norm(s).replace(/[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜńňǹḿ]/g, function (c) { return TONE_MAP[c]; }).replace(/[0-5]/g, "");
  }

  function checkExercise(ex) {
    var qs = ex.querySelectorAll(".q[data-kind]");
    var total = 0, right = 0;
    qs.forEach(function (q) {
      var kind = q.getAttribute("data-kind");
      var ans = q.getAttribute("data-answer");
      if (kind === "mcq") {
        total++;
        var opts = q.querySelectorAll(".opt");
        var chosen = q.querySelector(".opt.chosen");
        opts.forEach(function (o) { o.classList.remove("right", "wrong"); });
        opts[parseInt(ans, 10)].classList.add("right");
        if (chosen) {
          if (chosen === opts[parseInt(ans, 10)]) right++;
          else chosen.classList.add("wrong");
        }
      } else if (kind === "text") {
        var inputs = q.querySelectorAll("input.ans");
        var list = JSON.parse(ans);
        // list: mảng các đáp án chấp nhận; nếu nhiều ô input thì list là mảng của mảng
        inputs.forEach(function (inp, idx) {
          total++;
          var accepted = Array.isArray(list[0]) ? list[idx] : list;
          var v = norm(inp.value);
          inp.classList.remove("right", "wrong");
          inp.title = "";
          if (!v) { inp.classList.add("wrong"); return; }
          var ok = accepted.some(function (a) { return norm(a) === v; });
          var near = !ok && accepted.some(function (a) { return stripTones(a) === stripTones(inp.value) && stripTones(a) !== ""; });
          if (ok) { inp.classList.add("right"); right++; }
          else if (near) { inp.classList.add("right"); inp.style.background = "#fff8e1"; inp.title = "Gần đúng: kiểm tra lại dấu thanh"; right += 0.5; }
          else inp.classList.add("wrong");
        });
      } else if (kind === "order") {
        total++;
        var built = q.querySelector(".built");
        var got = Array.prototype.map.call(built.querySelectorAll(".chip"), function (c) { return c.textContent; }).join("");
        var accepted2 = JSON.parse(ans);
        built.classList.remove("right", "wrong");
        if (accepted2.some(function (a) { return norm(a) === norm(got); })) { built.classList.add("right"); right++; }
        else built.classList.add("wrong");
      }
    });
    var sc = ex.querySelector(".score");
    if (sc && total) {
      sc.textContent = "Đúng " + (Math.round(right * 10) / 10) + "/" + total;
      sc.style.color = right / total >= 0.8 ? "var(--ok)" : (right / total >= 0.5 ? "#ef6c00" : "var(--bad)");
    }
  }

  function resetExercise(ex) {
    ex.querySelectorAll(".opt").forEach(function (o) { o.classList.remove("chosen", "right", "wrong"); });
    ex.querySelectorAll("input.ans").forEach(function (i) { i.value = ""; i.classList.remove("right", "wrong"); i.style.background = ""; });
    ex.querySelectorAll(".built").forEach(function (b) { b.innerHTML = ""; b.classList.remove("right", "wrong"); });
    ex.querySelectorAll(".chips .chip").forEach(function (c) { c.classList.remove("used"); });
    ex.classList.remove("show-ans");
    var t = ex.querySelector("[data-toggle-ans]"); if (t) t.textContent = "Xem đáp án";
    var sc = ex.querySelector(".score"); if (sc) sc.textContent = "";
  }

  /* ---------------- Writing practice ---------------- */
  function initWriting() {
    var cards = document.querySelectorAll(".wcard[data-char]");
    if (!cards.length) return;
    var hasHW = typeof window.HanziWriter !== "undefined";
    cards.forEach(function (card, idx) {
      var ch = card.getAttribute("data-char");
      var target = card.querySelector(".wtarget");
      var btns = card.querySelector(".wbtns");
      if (hasHW) {
        var w = null;
        var make = function () {
          if (w) return w;
          target.innerHTML = "";
          w = HanziWriter.create(target, ch, {
            width: 150, height: 150, padding: 6, showOutline: true,
            strokeAnimationSpeed: 1, delayBetweenStrokes: 250, strokeColor: "#1f7a4d",
            radicalColor: "#1e88e5", highlightOnComplete: true,
            charDataLoader: function (c, ok, err) {
              var d = window.HN_STROKES && window.HN_STROKES[c];
              if (d) ok(d); else err(new Error("no stroke data"));
            },
            onLoadCharDataError: function () { fallbackPad(card, ch); }
          });
          return w;
        };
        // Tạo lười (lazy) để không tải quá nhiều dữ liệu một lúc
        var io = ("IntersectionObserver" in window) ? new IntersectionObserver(function (ents) {
          ents.forEach(function (en) { if (en.isIntersecting) { make(); io.unobserve(card); } });
        }) : null;
        if (io) io.observe(card); else make();
        btns.innerHTML = '<button class="btn small" data-a="anim">▶ Xem nét</button>' +
          '<button class="btn small" data-a="quiz">✍ Tự viết</button>' +
          '<button class="btn small" data-a="say">🔊</button>';
        btns.addEventListener("click", function (e) {
          var a = e.target.getAttribute("data-a"); if (!a) return;
          var wr = make();
          if (a === "anim") { wr.showCharacter(); wr.animateCharacter(); }
          if (a === "quiz") {
            wr.quiz({ showHintAfterMisses: 2, onComplete: function (s) {
              var m = card.querySelector(".qres"); if (m) m.textContent = "Xong! Sai " + s.totalMistakes + " nét";
            } });
          }
          if (a === "say") speak(card.getAttribute("data-say") || ch);
        });
      } else {
        fallbackPad(card, ch);
      }
    });
  }

  function fallbackPad(card, ch) {
    var target = card.querySelector(".wtarget");
    target.innerHTML = '<div class="fallback tian">' + ch + '</div>';
    var cv = document.createElement("canvas");
    cv.width = 150; cv.height = 150; cv.className = "pad";
    cv.style.position = "absolute"; cv.style.left = 0; cv.style.top = 0;
    target.appendChild(cv);
    var ctx = cv.getContext("2d");
    ctx.lineWidth = 6; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#222";
    var drawing = false;
    function pos(e) { var r = cv.getBoundingClientRect(); return [(e.clientX - r.left) * 150 / r.width, (e.clientY - r.top) * 150 / r.height]; }
    cv.addEventListener("pointerdown", function (e) { drawing = true; var p = pos(e); ctx.beginPath(); ctx.moveTo(p[0], p[1]); cv.setPointerCapture(e.pointerId); });
    cv.addEventListener("pointermove", function (e) { if (!drawing) return; var p = pos(e); ctx.lineTo(p[0], p[1]); ctx.stroke(); });
    cv.addEventListener("pointerup", function () { drawing = false; });
    var btns = card.querySelector(".wbtns");
    btns.innerHTML = '<button class="btn small" data-a="clear">Xoá</button><button class="btn small" data-a="say">🔊</button>';
    btns.onclick = function (e) {
      var a = e.target.getAttribute("data-a");
      if (a === "clear") ctx.clearRect(0, 0, 150, 150);
      if (a === "say") speak(card.getAttribute("data-say") || ch);
    };
  }

  /* ---------------- Progress ---------------- */
  var LS_DONE = "hanngu-done";
  function getDone() { try { return JSON.parse(localStorage.getItem(LS_DONE) || "[]"); } catch (e) { return []; } }
  function setDone(list) { localStorage.setItem(LS_DONE, JSON.stringify(list)); }
  function toggleDone(btn) {
    var id = document.body.getAttribute("data-day");
    var list = getDone();
    var i = list.indexOf(id);
    if (i >= 0) list.splice(i, 1); else list.push(id);
    setDone(list);
    renderDoneBtn();
  }
  function renderDoneBtn() {
    var btn = document.querySelector("[data-mark-done]");
    if (!btn) return;
    var done = getDone().indexOf(document.body.getAttribute("data-day")) >= 0;
    btn.textContent = done ? "✓ Đã hoàn thành bài này (bấm để bỏ)" : "Đánh dấu đã học xong bài này";
    btn.classList.toggle("solid", !done);
  }
  function renderIndex() {
    var done = getDone();
    document.querySelectorAll(".days li[data-day]").forEach(function (li) {
      li.classList.toggle("done", done.indexOf(li.getAttribute("data-day")) >= 0);
    });
    document.querySelectorAll(".level-card[data-level]").forEach(function (card) {
      var all = card.querySelectorAll(".days li[data-day]").length;
      var d = card.querySelectorAll(".days li.done").length;
      var bar = card.querySelector(".progressbar > div");
      var txt = card.querySelector(".ptext");
      if (bar && all) bar.style.width = (100 * d / all) + "%";
      if (txt) txt.textContent = d + "/" + all + " bài";
    });
  }

  /* ---------------- Trang từ vựng: lọc, bảng, thẻ ghi nhớ ---------------- */
  function initWords() {
    var box = document.getElementById("flash");
    if (!box || !window.HN_WORDS) return;
    var all = window.HN_WORDS, words = [], i = 0, side = 0;
    var fq = document.getElementById("fq"), fb = document.getElementById("fb"), fs = document.getElementById("fs"), tb = document.getElementById("tb");
    var card = box.querySelector(".card");
    function el(tag, cls, txt) { var x = document.createElement(tag); if (cls) x.className = cls; x.textContent = txt; return x; }
    function show() {
      card.innerHTML = "";
      if (!words.length) { card.appendChild(el("div", "vi", "Không có từ nào khớp")); return; }
      var w = words[i];
      card.appendChild(el("div", "big zh", w[0]));
      if (side) { card.appendChild(el("div", "py", w[1])); card.appendChild(el("div", "vi", w[2])); }
      else card.appendChild(el("small", "", (i + 1) + "/" + words.length + " · bấm để lật"));
    }
    function lessons() {
      fb.length = 1;
      if (!fq.value) return;
      var seen = {};
      all.forEach(function (w) { if (String(w[3]) === fq.value && !seen[w[4]]) { seen[w[4]] = 1; var o = el("option", "", "Bài " + w[4]); o.value = w[4]; fb.appendChild(o); } });
    }
    function plain(s) { return stripTones(s); }
    function filter() {
      var k = fs.value.trim().toLowerCase(), kp = plain(k);
      words = all.filter(function (w) {
        return (!fq.value || String(w[3]) === fq.value) && (!fb.value || String(w[4]) === fb.value) &&
          (!k || w[0].indexOf(k) >= 0 || w[2].toLowerCase().indexOf(k) >= 0 || (kp && plain(w[1]).indexOf(kp) === 0));
      });
      i = 0; side = 0; show();
      var h = document.createDocumentFragment();
      words.forEach(function (w) {
        var tr = document.createElement("tr");
        tr.appendChild(el("td", "", "Q" + w[3] + " · B" + w[4]));
        tr.appendChild(el("td", "hz", w[0]));
        var td = document.createElement("td"), b = el("button", "say", "🔊"); b.setAttribute("data-say", w[0]); td.appendChild(b); tr.appendChild(td);
        tr.appendChild(el("td", "py", w[1])); tr.appendChild(el("td", "vi", w[2])); h.appendChild(tr);
      });
      tb.innerHTML = ""; tb.appendChild(h);
    }
    card.addEventListener("click", function () { if (!words.length) return; side = 1 - side; show(); if (side) speak(words[i][0]); });
    function step(d) { if (words.length) { i = (i + d + words.length) % words.length; side = 0; show(); } }
    box.querySelector("[data-f=prev]").onclick = function () { step(-1); };
    box.querySelector("[data-f=next]").onclick = function () { step(1); };
    box.querySelector("[data-f=say]").onclick = function () { if (words.length) speak(words[i][0]); };
    box.querySelector("[data-f=shuffle]").onclick = function () {
      words = words.slice();
      for (var k = words.length - 1; k > 0; k--) { var j = Math.floor(Math.random() * (k + 1)); var t = words[k]; words[k] = words[j]; words[j] = t; }
      i = 0; side = 0; show();
    };
    fq.onchange = function () { lessons(); filter(); };
    fb.onchange = filter; fs.oninput = filter;
    filter();
  }

  document.addEventListener("DOMContentLoaded", function () {
    var rs = document.getElementById("rateSel");
    if (rs) rs.value = String(baseRate());
    initWriting();
    renderDoneBtn();
    renderIndex();
    initWords();
  });
})();

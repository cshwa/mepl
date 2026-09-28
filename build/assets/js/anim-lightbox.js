/* 모델 예보 애니메이션 확대 보기.

   카드는 월평균을 자동재생하고, 확대 버튼을 누르면 같은 변수의 일별 영상을
   dialog 안에서 재생한다. 일별은 preload="none" 이라 누르기 전에는 내려받지
   않는다.

   재생 위치 → 날짜 환산:
     프레임 수  N = round(duration x fps)
     간격       step = (end - start) / (N - 1)    [일]
     i 번째     date = start + round(i x step)
   프레임 수를 빌드 시점에 알 필요가 없도록 duration 에서 역산한다. fps 만
   맞으면 되고, 그 값은 build.py 의 MODEL_DAILY_FPS 에서 내려온다. */
(function () {
  "use strict";

  var dlg = document.getElementById("anim-lightbox");
  if (!dlg || typeof dlg.showModal !== "function") return;

  var video = dlg.querySelector(".anim-lightbox-video");
  var titleEl = dlg.querySelector(".anim-lightbox-title");
  var dateEl = dlg.querySelector(".anim-lightbox-date");
  var closeBtn = dlg.querySelector(".anim-lightbox-close");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var current = null;   // 열려 있는 버튼
  var opener = null;    // 닫을 때 포커스를 돌려줄 대상

  // 모션 민감 설정이면 카드 자동재생을 끈다. CSS 의 prefers-reduced-motion
  // 규칙은 CSS 애니메이션만 멈추고 영상 재생은 막지 못한다.
  if (reduce) {
    Array.prototype.forEach.call(document.querySelectorAll(".anim-video"), function (v) {
      v.autoplay = false;
      v.removeAttribute("autoplay");
      v.pause();
    });
  }

  var DAY = 86400000;

  function parseDay(s) {
    var p = s.split("-");
    return Date.UTC(+p[0], +p[1] - 1, +p[2]);
  }

  function fmt(ms) {
    var d = new Date(ms);
    return d.getUTCFullYear() + "-" +
      String(d.getUTCMonth() + 1).padStart(2, "0") + "-" +
      String(d.getUTCDate()).padStart(2, "0");
  }

  function frameCount() {
    var fps = parseFloat(current.dataset.fps) || 1;
    var n = Math.round((video.duration || 0) * fps);
    return n > 0 ? n : 1;
  }

  function updateDate() {
    if (!current || !isFinite(video.duration)) return;
    var fps = parseFloat(current.dataset.fps) || 1;
    var n = frameCount();
    var start = parseDay(current.dataset.start);
    var end = parseDay(current.dataset.end);
    var step = n > 1 ? (end - start) / (n - 1) : 0;
    var i = Math.min(n - 1, Math.floor(video.currentTime * fps + 1e-6));
    dateEl.textContent = fmt(start + Math.round(i * step / DAY) * DAY) +
      "  (" + (i + 1) + "/" + n + ")";
  }

  function open(btn) {
    current = btn;
    opener = btn;
    titleEl.textContent = btn.dataset.title;
    dateEl.textContent = "";

    video.pause();
    video.innerHTML = "";
    JSON.parse(btn.dataset.sources).forEach(function (s) {
      var el = document.createElement("source");
      el.src = s.url;   // type 은 붙이지 않는다 — build.py 의 MODEL_CODECS 주석 참고
      video.appendChild(el);
    });
    video.load();

    dlg.showModal();
    if (!reduce) video.play().catch(function () { /* 자동재생 차단은 무시 */ });
  }

  function close() {
    video.pause();
    video.innerHTML = "";
    video.removeAttribute("src");
    video.load();
    current = null;
    if (opener) { opener.focus(); opener = null; }
  }

  function step(dir) {
    if (!current || !isFinite(video.duration)) return;
    var fps = parseFloat(current.dataset.fps) || 1;
    video.pause();
    var t = video.currentTime + dir / fps;
    var dur = video.duration;
    if (dur) t = (t % dur + dur) % dur;
    video.currentTime = Math.max(0, t);
    updateDate();
  }

  Array.prototype.forEach.call(document.querySelectorAll(".anim-zoom"), function (b) {
    b.addEventListener("click", function () { open(b); });
  });

  closeBtn.addEventListener("click", function () { dlg.close(); });
  dlg.addEventListener("close", close);
  dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
  dlg.addEventListener("keydown", function (e) {
    if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
  });

  video.addEventListener("timeupdate", updateDate);
  video.addEventListener("loadedmetadata", updateDate);
  video.addEventListener("seeked", updateDate);
})();

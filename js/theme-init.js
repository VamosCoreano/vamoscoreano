/* ==========================================================================
   js/theme-init.js — First-Paint 이전 동기 테마 복원 (다크모드 FOUC/눈뽕 방지)
   - <head>의 모든 <link rel="stylesheet"> 직전에 동기 실행되어 첫 프레임(0ms)부터
     올바른 테마를 확정하고, 페이지 이동 시 0.4s 흰 화면→다크 전환 플래시를 제거합니다.
   ========================================================================== */
(function () {
  var d = document.documentElement;
  if (d.hasAttribute("data-theme")) return; // join.html 등 고정 테마 페이지 보호

  if (window.matchMedia && window.matchMedia("(max-width: 760px)").matches) {
    d.dataset.theme = "light";
    return;
  }

  try {
    var saved = localStorage.getItem("vc-theme");
    if (saved === "dark" || saved === "light") {
      d.dataset.theme = saved;
    }
  } catch (e) {}
})();

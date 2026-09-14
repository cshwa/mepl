// 정적 사이트에 필요한 최소한의 동작만 둔다.
//  - 좁은 화면에서 메뉴 서랍 열고 닫기 (바깥 클릭 / Esc 로도 닫힘)
//  - 꼬리말 '관련 사이트' 선택 시 새 창으로 이동
(function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('nav');

  if (toggle && nav) {
    var setOpen = function (open) {
      nav.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.querySelector('.sr-only').textContent = open ? '메뉴 닫기' : '메뉴 열기';
    };

    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      setOpen(!nav.classList.contains('is-open'));
    });

    document.addEventListener('click', function (e) {
      if (nav.classList.contains('is-open') && !nav.contains(e.target)) setOpen(false);
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('is-open')) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  var select = document.querySelector('[data-sitelink]');
  if (select) {
    select.addEventListener('change', function () {
      if (select.value) window.open(select.value, '_blank', 'noopener');
      select.selectedIndex = 0;
    });
  }
})();

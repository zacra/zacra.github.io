// 단계 접기: 주소의 #앵커가 가리키는 단계는 자동으로 펼치고, '모두 펼치기' 버튼을 지원합니다.
(function () {
  function openFor(hash) {
    if (!hash) return;
    var el = document.getElementById(hash.slice(1));
    if (!el) return;
    var d = el.matches('details') ? el : (el.querySelector('details') || el.closest('details'));
    if (d) { d.open = true; el.scrollIntoView({ block: 'start' }); }
  }
  document.addEventListener('DOMContentLoaded', function () {
    openFor(location.hash);
    document.querySelectorAll('[data-expand-all]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var list = document.querySelectorAll(btn.getAttribute('data-expand-all') + ' details');
        var anyClosed = Array.prototype.some.call(list, function (d) { return !d.open; });
        list.forEach(function (d) { d.open = anyClosed; });
        btn.textContent = anyClosed ? '모두 접기' : '모두 펼치기';
      });
    });
  });
  window.addEventListener('hashchange', function () { openFor(location.hash); });
})();

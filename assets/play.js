// XOI GAME web: khung chơi trên trang game. Bấm Play mới tải game (không tải hàng chục MB khi chỉ xem trang).
// #playnow trên URL (thẻ ở trang chủ) = bấm Play giúp. Game trong khung gửi postMessage:
//   {xoi:'install'} mở store · {xoi:'end'} hiện "Play again" · {xoi:'adbreak', type:'next'|'reward', name} xin quảng cáo,
//   trang trả lại {xoi:'adbreak:done', name, status}. Trong lúc quảng cáo trang gửi {xoi:'pause', on}.
(function () {
  'use strict';
  var small = function () {
    return matchMedia('(pointer: coarse)').matches && (innerWidth <= 900 || innerHeight <= 500);
  };
  var ads = window.XoiAds || { adBreak: function (o) { if (o.adBreakDone) o.adBreakDone({ breakStatus: 'off' }); } };

  function setMax(stage, on) {
    stage.classList.toggle('is-max', on);
    document.documentElement.classList.toggle('xp-locked', on);
  }

  function leaveFull(stage) {
    setMax(stage, false);
    if (document.fullscreenElement === stage) document.exitFullscreen();
  }

  function goFull(stage) {
    if (stage.requestFullscreen) stage.requestFullscreen().catch(function () { setMax(stage, true); });
    else setMax(stage, true);   // iPhone: không có fullscreen cho phần tử -> phủ kín bằng CSS
  }

  function initStage(stage) {
    var start = stage.querySelector('.xp-start');
    var exit = stage.querySelector('.xp-exit');
    var again = stage.querySelector('.xp-again');
    var src = stage.getAttribute('data-src');
    var store = stage.getAttribute('data-store');
    var frame = null;

    if (stage.hasAttribute('data-unavailable')) {
      start.disabled = true;
      start.querySelector('.xp-btn').textContent = 'Not in this preview yet';
      start.querySelector('.xp-note').textContent = 'This game’s files need extra hosting (R2) that is not set up.';
      return;
    }

    function reset() {
      if (frame) frame.remove();
      frame = null;
      leaveFull(stage);
      start.hidden = false;
      exit.hidden = true;
      if (again) again.hidden = true;
    }

    // Cùng nguồn: chặn nút "x" của trang chơi (khỏi lồng trang game vào khung) và mở link store ở tab mới.
    function hook() {
      var doc;
      try {
        doc = frame.contentDocument;
        var path = frame.contentWindow.location.pathname;
        if (path === location.pathname) return reset();
      } catch (e) { return; }
      if (!doc) return;
      doc.addEventListener('click', function (e) {
        var a = e.target.closest && e.target.closest('a[href]');
        if (!a) return;
        if (a.id === 'xoi-back') { e.preventDefault(); reset(); }
        else if (a.origin !== location.origin) { e.preventDefault(); window.open(a.href, '_blank', 'noopener'); }
      }, true);
    }

    function load() {
      if (again) again.hidden = true;
      if (frame) frame.remove();
      frame = document.createElement('iframe');
      frame.title = stage.getAttribute('data-name') || 'Game';
      frame.allow = 'autoplay; fullscreen; gamepad';
      frame.src = src;
      frame.addEventListener('load', hook);
      stage.insertBefore(frame, stage.firstChild);
      start.hidden = true;
      exit.hidden = false;
      frame.focus();
    }

    function play() {
      load();
      if (small()) setMax(stage, true);
    }

    function send(msg) { if (frame) frame.contentWindow.postMessage(msg, location.origin); }

    start.addEventListener('click', play);
    exit.addEventListener('click', function () {
      if (stage.classList.contains('is-max') || document.fullscreenElement === stage) leaveFull(stage);
      else reset();
    });
    if (again) again.addEventListener('click', function () {
      ads.adBreak({ type: 'next', name: 'replay', adBreakDone: load });   // điểm nghỉ tự nhiên: hết lượt
    });
    var full = document.querySelector('[data-xoi-full="' + stage.id + '"]');
    if (full) full.addEventListener('click', function () {
      if (!frame) load();
      goFull(stage);
    });
    window.addEventListener('message', function (e) {
      if (!frame || e.source !== frame.contentWindow || !e.data) return;
      var d = e.data;
      if (d.xoi === 'install' && store) window.open(store, '_blank', 'noopener');
      if (d.xoi === 'end' && again) again.hidden = false;
      if (d.xoi === 'adbreak') {
        ads.adBreak({
          type: d.type === 'reward' ? 'reward' : 'next',
          name: String(d.name || 'break'),
          beforeAd: function () { send({ xoi: 'pause', on: true }); },
          afterAd: function () { send({ xoi: 'pause', on: false }); },
          beforeReward: function (show) { show(); },
          adViewed: function () {},
          adDismissed: function () {},
          adBreakDone: function (info) { send({ xoi: 'adbreak:done', name: d.name, status: info.breakStatus }); }
        });
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && stage.classList.contains('is-max')) setMax(stage, false);
    });
  }

  // Khung demo cũ (Ring Sort #demo) chỉ cần nút toàn màn hình.
  Array.prototype.forEach.call(document.querySelectorAll('.xp-stage'), initStage);
  Array.prototype.forEach.call(document.querySelectorAll('[data-xoi-full]'), function (b) {
    var box = document.getElementById(b.getAttribute('data-xoi-full'));
    if (!box || box.classList.contains('xp-stage')) return;
    var exit = box.querySelector('.xp-exit');
    b.addEventListener('click', function () {
      var start = box.querySelector('.phone-start');
      if (start) start.click();
      if (exit) exit.hidden = false;
      goFull(box);
    });
    if (exit) exit.addEventListener('click', function () { leaveFull(box); exit.hidden = true; });
    document.addEventListener('fullscreenchange', function () {
      if (exit && !document.fullscreenElement && !box.classList.contains('is-max')) exit.hidden = true;
    });
  });

  if (location.hash === '#playnow') {
    var auto = document.querySelector('[data-xoi-autostart]');
    if (auto && !auto.disabled) {
      var target = auto.closest('.xp, .phone') || auto;
      target.scrollIntoView({ block: 'start', behavior: 'instant' });
      auto.click();
    }
  }
})();

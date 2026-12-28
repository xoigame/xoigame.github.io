// XOI GAME web: ô quảng cáo + Ad Placement API (adBreak). Cấu hình ở assets/xoi-config.js.
// Nạp đồng bộ trong <head> để chừa sẵn chỗ trước lần vẽ đầu (trang không nhảy).
// Trang có ô quảng cáo nạp file này trong <head>. Game XOI engine tự nạp nó (packages/web-kit/src/webads.js của hub) sau vài lượt chơi.
// Luật: không quảng cáo lúc mở game (preroll), không giữa lúc chơi, không có ở trang game trẻ em.
(function () {
  'use strict';
  var cfg = (window.XOI_CONFIG && window.XOI_CONFIG.ads) || {};
  var mode = cfg.mode === 'sample' ? 'sample' : (cfg.mode === 'live' && cfg.client ? 'live' : 'off');
  var root = document.documentElement;
  var lastBreak = 0;
  var busy = false;

  // 'loading' → 'ready' (gọi được) hoặc 'blocked' (trình chặn quảng cáo, mất mạng). Chưa 'ready' thì adBreak trả lời ngay, không xếp hàng: quảng cáo tới trễ sẽ cắt ngang lúc chơi.
  var state = mode === 'sample' ? 'ready' : mode;

  function isKids(doc) { return !!doc.body && doc.body.getAttribute('data-audience') === 'kids'; }
  // Game nằm trong khung cùng tên miền: trang bọc ngoài là trang trẻ em thì game bên trong cũng vậy.
  function kids() {
    if (isKids(document)) return true;
    try { return window.parent !== window && isKids(window.parent.document); } catch (e) { return false; }
  }

  function finish(o, status) {
    if (o.adBreakDone) o.adBreakDone({ breakType: o.type, breakName: o.name, breakStatus: status });
  }

  // Ô mẫu toàn khung cho quảng cáo xen màn / nhận thưởng (chỉ mode 'sample').
  function sampleBreak(o) {
    var reward = o.type === 'reward';
    var host = document.fullscreenElement || document.querySelector('.is-max') || document.body;
    var box = document.createElement('div');
    box.className = 'ad-break';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', 'Advertisement (sample)');
    if (!document.querySelector('.ad-slot')) box.style.cssText = 'position:fixed;inset:0;z-index:99;display:grid;place-content:center;gap:14px;text-align:center;background:#101418;color:#fff;font:500 18px system-ui';   // trang game không có arcade.css
    var title = document.createElement('strong');
    title.textContent = 'Ad';
    var note = document.createElement('p');
    note.textContent = reward ? 'Sample rewarded ad. No real ad is loaded.' : 'Sample ad between rounds. No real ad is loaded.';
    box.appendChild(title);
    box.appendChild(note);
    function button(label, viewed) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      b.addEventListener('click', function () {
        box.remove();
        busy = false;
        lastBreak = Date.now();
        if (reward) { var cb = viewed ? o.adViewed : o.adDismissed; if (cb) cb(); }
        if (o.afterAd) o.afterAd();
        finish(o, viewed ? 'viewed' : 'dismissed');
      });
      box.appendChild(b);
    }
    if (reward) { button('Get reward', true); button('Skip', false); }
    else button('Continue', true);
    busy = true;
    if (o.beforeAd) o.beforeAd();
    host.appendChild(box);
  }

  function adBreak(o) {
    o = o || {};
    if (mode === 'off' || kids() || o.type === 'preroll' || busy) return finish(o, 'notReady');
    if (state !== 'ready') return finish(o, 'notReady');
    // Giãn cách tính từ lúc quảng cáo trước ĐÓNG, kể cả quảng cáo thưởng (Google cấm hiện ngay sau một quảng cáo toàn màn khác).
    if (o.type !== 'reward' && lastBreak && Date.now() - lastBreak < (cfg.interstitialGapSec || 90) * 1000) return finish(o, 'frequencyCapped');
    if (mode === 'sample') {
      if (o.type === 'reward' && o.beforeReward) return o.beforeReward(function () { sampleBreak(o); });
      return sampleBreak(o);
    }
    var p = {};
    for (var k in o) p[k] = o[k];
    p.beforeAd = function () { busy = true; if (o.beforeAd) o.beforeAd(); };
    p.adBreakDone = function (info) {
      if (busy) { busy = false; lastBreak = Date.now(); }
      if (o.adBreakDone) o.adBreakDone(info);
    };
    window.adsbygoogle.push(p);
  }

  // Mở lại bảng đồng ý của Google (EEA, Anh, Thụy Sĩ). false: không có bảng cho người này. privacy(true): chỉ hỏi có hay không.
  function privacy(peek) {
    var fc = window.googlefc;
    if (!fc || !fc.showRevocationMessage) return false;
    if (peek !== true) fc.showRevocationMessage();
    return true;
  }

  window.XoiAds = { mode: mode, adBreak: adBreak, privacy: privacy, state: function () { return kids() ? 'off' : state; } };
  if (mode === 'off') return;
  root.classList.add('ads-on');

  function fill() {
    if (kids()) { root.classList.remove('ads-on'); return; }
    var slots = document.querySelectorAll('.ad-slot');
    Array.prototype.forEach.call(slots, function (slot) {
      if (mode === 'sample') {
        slot.innerHTML = '<span class="ad-sample"><strong>Ad</strong><small>Sample space</small></span>';
        return;
      }
      var id = (cfg.slots || {})[slot.getAttribute('data-ad-slot')];
      if (!id) { slot.style.display = 'none'; return; }
      var ins = document.createElement('ins');
      ins.className = 'adsbygoogle';
      ins.style.cssText = 'display:block;width:100%;height:100%';
      ins.setAttribute('data-ad-client', cfg.client);
      ins.setAttribute('data-ad-slot', id);
      slot.textContent = '';
      slot.appendChild(ins);
      window.adsbygoogle.push({});
    });
    if (mode === 'sample' && slots.length) sampleConsent();
  }

  // Chỗ của bảng xin đồng ý Google (EEA/UK/Thụy Sĩ). Bản thật do thẻ AdSense tự hiện (bật trong AdSense > Privacy & messaging).
  function sampleConsent() {
    try { if (sessionStorage.getItem('xoi-consent-sample')) return; } catch (e) { /* bộ nhớ bị chặn */ }
    var bar = document.createElement('div');
    bar.className = 'consent-sample';
    bar.innerHTML = '<p>Sample only: Google\'s consent message appears here for visitors in the EEA, UK and Switzerland.</p>';
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = 'Close';
    b.addEventListener('click', function () {
      bar.remove();
      try { sessionStorage.setItem('xoi-consent-sample', '1'); } catch (e) { /* bỏ qua */ }
    });
    bar.appendChild(b);
    document.body.appendChild(bar);
  }

  if (mode === 'live' && !kids()) {
    window.adsbygoogle = window.adsbygoogle || [];
    state = 'loading';
    window.adConfig = function (o) { window.adsbygoogle.push(o); };
    var s = document.createElement('script');
    s.async = true;
    s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(cfg.client);
    s.setAttribute('data-ad-client', cfg.client);
    s.setAttribute('data-ad-frequency-hint', cfg.frequencyHint || '120s');
    if (cfg.test) s.setAttribute('data-adbreak-test', 'on');
    s.onerror = function () { state = 'blocked'; };
    window.adConfig({ preloadAdBreaks: 'on', sound: 'on', onReady: function () { state = 'ready'; } });
    document.head.appendChild(s);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fill);
  else fill();
})();

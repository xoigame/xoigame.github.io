// XOI GAME web: ô quảng cáo + Ad Placement API (adBreak). Cấu hình ở assets/xoi-config.js.
// Nạp đồng bộ trong <head> để chừa sẵn chỗ trước lần vẽ đầu (trang không nhảy).
// Luật: không quảng cáo lúc mở game (preroll), không giữa lúc chơi, không có ở trang game trẻ em.
(function () {
  'use strict';
  var cfg = (window.XOI_CONFIG && window.XOI_CONFIG.ads) || {};
  var mode = cfg.mode === 'sample' ? 'sample' : (cfg.mode === 'live' && cfg.client ? 'live' : 'off');
  var root = document.documentElement;
  var lastBreak = 0;
  var busy = false;

  function kids() { return !!document.body && document.body.getAttribute('data-audience') === 'kids'; }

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
    if (o.type !== 'reward') {
      var gap = (cfg.interstitialGapSec || 90) * 1000;
      if (lastBreak && Date.now() - lastBreak < gap) return finish(o, 'frequencyCapped');
      lastBreak = Date.now();
    }
    if (mode === 'sample') {
      if (o.type === 'reward' && o.beforeReward) return o.beforeReward(function () { sampleBreak(o); });
      return sampleBreak(o);
    }
    window.adsbygoogle.push(o);
  }

  window.XoiAds = { mode: mode, adBreak: adBreak };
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

  if (mode === 'live') {
    window.adsbygoogle = window.adsbygoogle || [];
    window.adConfig = function (o) { window.adsbygoogle.push(o); };
    var s = document.createElement('script');
    s.async = true;
    s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(cfg.client);
    s.setAttribute('data-ad-client', cfg.client);
    s.setAttribute('data-ad-frequency-hint', cfg.frequencyHint || '120s');
    document.head.appendChild(s);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fill);
  else fill();
})();

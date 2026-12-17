/* Bernius Consulting — site analytics + cookie consent (one shared file, 2026-12-16).
   Load it in <head> with:  <script src="/assets/consent.js"></script>  (NOT async/defer: it must run before page scripts).

   Soft mode (Google Consent Mode, Stefan's pick):
   - GA4 always loads, but every Google consent signal starts DENIED -> cookieless pings only.
   - Microsoft Clarity loads ONLY after "Accept".
   - "Accept" grants analytics_storage (ads signals stay denied: this site runs no ads) and starts Clarity.
   - "Decline" keeps everything cookieless.
   - The choice lives in localStorage "cookie_consent" ("accepted" / "declined") — the same key the page banners,
     insights/article.js and assets/newsletter-popup.js already use, so one choice counts for the whole site.
   - Pages with their own #cookie-banner keep their own show/hide code; this file only listens for the clicks.
     Pages without one get a small banner injected here.
   - Tracking runs only on the live domain, so local previews never count as visits. */
(function () {
  var KEY = 'cookie_consent', GA_ID = 'G-4MWZQEG2HE', CLARITY_ID = 'xxyzw8y39e';
  var LIVE = /(^|\.)berniusconsulting\.com$/.test(location.hostname);

  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };

  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  var accepted = get() === 'accepted';

  gtag('consent', 'default', {
    ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied',
    analytics_storage: accepted ? 'granted' : 'denied'
  });

  function startClarity() {
    if (!LIVE || window.__bcClarity) return;
    window.__bcClarity = 1;
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r); t.async = 1; t.src = 'https://www.clarity.ms/tag/' + i;
      y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
    })(window, document, 'clarity', 'script', CLARITY_ID);
  }

  if (LIVE) {
    var gs = document.createElement('script');
    gs.async = true; gs.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(gs);
    gtag('js', new Date());
    gtag('config', GA_ID);
    if (accepted) startClarity();
  }

  function grant() { gtag('consent', 'update', { analytics_storage: 'granted' }); startClarity(); }
  window.bcConsent = {
    get: get,
    accept: function () { set('accepted'); grant(); },
    decline: function () { set('declined'); }
  };

  /* any page banner: #cookie-accept / #cookie-decline (the page's own code stores the choice and hides the bar) */
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('#cookie-accept, #cookie-decline') : null;
    if (!t) return;
    if (t.id === 'cookie-accept') { set('accepted'); grant(); } else { set('declined'); }
  }, true);

  /* pages without a banner: inject a small one */
  function inject() {
    if (document.getElementById('cookie-banner') || get()) return;
    var st = document.createElement('style');
    st.textContent = '.bcck{position:fixed;left:0;right:0;bottom:0;z-index:150;background:var(--navy,#002349);color:#fff;border-top:3px solid #C6FF3D;' +
      'padding:14px var(--pad,18px) calc(14px + env(safe-area-inset-bottom));font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}' +
      '.bcck .in{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 22px;max-width:1200px;margin:0 auto}' +
      '.bcck p{margin:0;flex:1;min-width:230px}.bcck a{color:#C6FF3D;text-underline-offset:3px}.bcck .b{display:flex;gap:10px}' +
      '.bcck button{font-family:var(--mono,inherit);font-weight:700;font-size:13px;line-height:1;letter-spacing:.01em;text-transform:uppercase;min-height:44px;padding:0 18px;border:2px solid #fff;cursor:pointer}' +
      '.bcck .ok{background:#C6FF3D;color:var(--navy,#002349);border-color:#C6FF3D;box-shadow:3px 3px 0 #00E5FF}.bcck .no{background:transparent;color:#fff}' +
      '.bcck button:focus-visible{outline:3px solid #FF3DCB;outline-offset:3px}';
    document.head.appendChild(st);
    var b = document.createElement('div');
    b.className = 'bcck'; b.id = 'cookie-banner'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', 'Cookie notice');
    b.innerHTML = '<div class="in"><p>We count visits without cookies. With your OK, Google Analytics and Microsoft Clarity use cookies to see how people use this site. <a href="/privacy">Privacy Policy</a></p>' +
      '<div class="b"><button type="button" class="ok" id="cookie-accept">Accept</button><button type="button" class="no" id="cookie-decline">Decline</button></div></div>';
    document.body.appendChild(b);
    b.addEventListener('click', function (e) { if (e.target.closest('button')) b.remove(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', inject); else inject();
})();

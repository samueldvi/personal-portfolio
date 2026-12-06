/* Basic, opt-in GA4 page measurement. Form values are never read here. */
(function () {
  'use strict';
  const panel = document.getElementById('analyticsConsent');
  const preferences = document.getElementById('analyticsPreferences');
  const accept = document.getElementById('analyticsAccept');
  const reject = document.getElementById('analyticsReject');
  const id = panel?.dataset.measurementId;
  if (!panel || !preferences || !accept || !reject || !/^G-[A-Z0-9]{6,20}$/.test(id || '')) return;

  const storageKey = 'portfolio-analytics-consent';
  let loaded = false;
  let returnFocus = null;
  const read = () => { try { return localStorage.getItem(storageKey); } catch (_) { return null; } };
  const write = (value) => { try { localStorage.setItem(storageKey, value); } catch (_) { /* A per-page choice still works. */ } };

  function startAnalytics() {
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', {
      ad_storage: 'denied', analytics_storage: 'denied',
      ad_user_data: 'denied', ad_personalization: 'denied'
    });
    window.gtag('consent', 'update', { analytics_storage: 'granted' });
    window.gtag('js', new Date());
    window.gtag('config', id, {
      page_location: location.origin + location.pathname,
      allow_google_signals: false,
      allow_ad_personalization_signals: false
    });
    const tag = document.createElement('script');
    tag.async = true;
    tag.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(id)}`;
    document.head.append(tag);
  }

  function closePanel() {
    panel.hidden = true;
    (returnFocus || preferences).focus();
    returnFocus = null;
  }

  preferences.hidden = false;
  preferences.addEventListener('click', () => {
    returnFocus = preferences;
    panel.hidden = false;
    accept.focus();
  });
  accept.addEventListener('click', () => {
    write('granted');
    closePanel();
    startAnalytics();
  });
  reject.addEventListener('click', () => {
    write('denied');
    if (loaded) window[`ga-disable-${id}`] = true;
    closePanel();
  });

  const choice = read();
  if (choice === 'granted') startAnalytics();
  else if (choice !== 'denied') panel.hidden = false;
}());

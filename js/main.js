// תפריט נייד + שנה נוכחית בתחתית
(function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'סגירת תפריט' : 'פתיחת תפריט');
    });
    nav.addEventListener('click', function (e) {
      if (e.target.tagName === 'A') {
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }
  var y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();
})();

// תפריט נגישות – כפתור בפינה השמאלית התחתונה, ההעדפות נשמרות בדפדפן
(function () {
  var KEY = 'a11y-prefs';
  var opts = [
    ['contrast', 'ניגודיות גבוהה'],
    ['gray', 'גווני אפור'],
    ['links', 'הדגשת קישורים'],
    ['font', 'גופן קריא'],
    ['spacing', 'ריווח שורות'],
    ['motion', 'עצירת אנימציות']
  ];
  var prefs = {};
  try { prefs = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { prefs = {}; }
  var root = document.documentElement;

  function apply() {
    root.classList.remove('a11y-z1', 'a11y-z2', 'a11y-z3');
    if (prefs.zoom) root.classList.add('a11y-z' + prefs.zoom);
    opts.forEach(function (o) { root.classList.toggle('a11y-' + o[0], !!prefs[o[0]]); });
    try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) {}
  }
  apply();

  function build() {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'a11y-btn';
    btn.setAttribute('aria-label', 'תפריט נגישות');
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'a11y-panel');
    btn.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="4" r="1.6" fill="currentColor" stroke="none"/><path d="M5 8.5l7 1.5 7-1.5"/><path d="M12 10v5"/><path d="M9 21l3-6 3 6"/></svg>';

    var panel = document.createElement('div');
    panel.id = 'a11y-panel';
    panel.className = 'a11y-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'false');
    panel.setAttribute('aria-labelledby', 'a11y-title');
    panel.hidden = true;
    var html = '<div class="a11y-panel__head"><h2 id="a11y-title">נגישות</h2>' +
      '<button type="button" class="a11y-close" aria-label="סגירת תפריט הנגישות">×</button></div>' +
      '<div class="a11y-size"><span>גודל טקסט</span><div>' +
      '<button type="button" data-zoom="-1" aria-label="הקטנת טקסט">א−</button>' +
      '<button type="button" data-zoom="1" aria-label="הגדלת טקסט">א+</button></div></div>' +
      '<div class="a11y-grid">';
    opts.forEach(function (o) {
      html += '<button type="button" class="a11y-opt" data-opt="' + o[0] + '" aria-pressed="false">' + o[1] + '</button>';
    });
    html += '</div><div class="a11y-foot"><button type="button" class="a11y-reset">איפוס הגדרות</button>' +
      '<a href="/הצהרת-נגישות/">הצהרת נגישות</a></div>';
    panel.innerHTML = html;

    function sync() {
      panel.querySelectorAll('.a11y-opt').forEach(function (b) {
        b.setAttribute('aria-pressed', prefs[b.getAttribute('data-opt')] ? 'true' : 'false');
      });
    }
    function open(state) {
      panel.hidden = !state;
      btn.setAttribute('aria-expanded', state ? 'true' : 'false');
      if (state) panel.querySelector('.a11y-close').focus(); else btn.focus();
    }
    btn.addEventListener('click', function () { open(panel.hidden); });
    panel.querySelector('.a11y-close').addEventListener('click', function () { open(false); });
    panel.addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });
    panel.addEventListener('click', function (e) {
      var t = e.target.closest('button');
      if (!t) return;
      if (t.hasAttribute('data-zoom')) {
        prefs.zoom = Math.max(0, Math.min(3, (prefs.zoom || 0) + Number(t.getAttribute('data-zoom'))));
      } else if (t.hasAttribute('data-opt')) {
        var k = t.getAttribute('data-opt'); prefs[k] = !prefs[k];
      } else if (t.classList.contains('a11y-reset')) {
        prefs = {};
      } else { return; }
      apply(); sync();
    });
    sync();
    document.body.appendChild(panel);
    document.body.appendChild(btn);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();

// מקור הפנייה: מי שעבר מכתבה לעמוד אחר באתר – הודעת הוואטסאפ תציין את הכתבה (נשמר רק עד סגירת הלשונית)
(function () {
  var KEY = 'last-article';
  var el = document.querySelector('[data-article]');
  try {
    if (el) { sessionStorage.setItem(KEY, el.getAttribute('data-article')); return; }
    var title = sessionStorage.getItem(KEY);
    if (!title) return;
    document.querySelectorAll('a.btn[href*="wa.me/"], a.wa-float').forEach(function (a) {
      a.href = a.href.split('?')[0] + '?text=' + encodeURIComponent('שלום, הגעתי מהכתבה "' + title + '" ואשמח לפרטים על הקורס');
    });
  } catch (e) {}
})();

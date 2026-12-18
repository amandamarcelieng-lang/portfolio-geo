/* ==========================================================================
   Portfólio Geo — Micro-script de Animação iOS Deslizante + Selo Ampliar
   Aplica pílula branca deslizante em todas as barras segmentadas do site
   e garante selo visual "🔍 Ampliar imagem" nos cards de mapas/pranchas.
   ========================================================================== */
(function () {
  var SELECTORS = '.tcc-jump, .es-idx, .tcc-seg, .rd-tabs, .dz-seg, .ios-segment, .fz-seg';

  function getActive(track, items) {
    return (
      track.querySelector('.is-active, .active, [aria-selected="true"]') ||
      (track.classList.contains('fz-seg') ? getCheckedLabel(track) : null) ||
      items[0]
    );
  }

  function getCheckedLabel(track) {
    var parent = track.parentElement;
    if (!parent) return null;
    var checked = parent.querySelector('input[type="radio"]:checked');
    return checked ? track.querySelector('label[for="' + checked.id + '"]') : null;
  }

  function initTrack(track) {
    if (track.dataset.iosSegInit) return;
    var items = Array.prototype.slice.call(track.children).filter(function (el) {
      return el.matches('a, button, label');
    });
    if (items.length < 2) return;

    track.dataset.iosSegInit = '1';
    track.classList.add('has-ios-thumb');
    if (getComputedStyle(track).position === 'static') {
      track.style.position = 'relative';
    }

    var thumb = document.createElement('span');
    thumb.className = 'ios-seg-thumb';
    thumb.setAttribute('aria-hidden', 'true');
    track.insertBefore(thumb, track.firstChild);

    function move(el, instant) {
      if (!el || !el.offsetWidth) return;
      if (instant) thumb.style.transition = 'none';
      thumb.style.width = el.offsetWidth + 'px';
      thumb.style.transform = 'translateX(' + el.offsetLeft + 'px)';
      if (instant) {
        void thumb.offsetHeight;
        thumb.style.transition = '';
      }
    }

    // Em barras de âncora (.tcc-jump / .es-idx), sincroniza com location.hash (ou marca o primeiro item)
    if (track.classList.contains('tcc-jump') || track.classList.contains('es-idx')) {
      var syncHash = function (instant) {
        var h = window.location.hash;
        var match = h ? items.find(function (el) { return el.getAttribute('href') === h; }) : null;
        var target = match || track.querySelector('.is-active') || items[0];
        items.forEach(function (i) { i.classList.remove('is-active'); });
        if (target) target.classList.add('is-active');
        move(target, instant);
      };
      syncHash(true);
      window.addEventListener('hashchange', function () { syncHash(false); });
    }

    requestAnimationFrame(function () {
      move(getActive(track, items), true);
    });

    items.forEach(function (item) {
      item.addEventListener('click', function () {
        if (track.classList.contains('tcc-jump') || track.classList.contains('es-idx')) {
          items.forEach(function (i) { i.classList.remove('is-active'); });
          item.classList.add('is-active');
        }
        requestAnimationFrame(function () {
          move(getActive(track, items) || item, false);
        });
      });
    });

    // Escuta troca de radio buttons em .fz-seg (index.html)
    if (track.classList.contains('fz-seg') && track.parentElement) {
      track.parentElement.querySelectorAll('input[type="radio"]').forEach(function (r) {
        r.addEventListener('change', function () {
          move(getActive(track, items), false);
        });
      });
    }

    // Observa mudanças de classe/aria-selected disparadas por scripts da página
    var mo = new MutationObserver(function () {
      move(getActive(track, items), false);
    });
    items.forEach(function (item) {
      mo.observe(item, { attributes: true, attributeFilter: ['class', 'aria-selected'] });
    });

    window.addEventListener('resize', function () {
      move(getActive(track, items), true);
    });
  }

  function initZoomBadges() {
    document.querySelectorAll('.tcc-map-card, .tcc-cad-card').forEach(function (card) {
      if (card.querySelector('.ios-zoom-badge')) return;
      var badge = document.createElement('span');
      badge.className = 'ios-zoom-badge';
      badge.textContent = '🔍 Ampliar imagem';
      card.appendChild(badge);
    });
  }

  function boot() {
    document.querySelectorAll(SELECTORS).forEach(initTrack);
    initZoomBadges();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();

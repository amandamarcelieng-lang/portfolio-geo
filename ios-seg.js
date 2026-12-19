/* ==========================================================================
   Portfólio Geo — Segmentos iOS com pílula deslizante
   - Sincroniza âncoras, tabs e filtros por radio.
   - Recalcula dimensões após resize e carregamento de fontes.
   - Respeita prefers-reduced-motion via CSS.
   ========================================================================== */
(function () {
  'use strict';

  var SELECTORS = '.tcc-jump, .es-idx, .tcc-seg, .rd-tabs, .dz-seg, .ios-segment, .fz-seg';
  var TRACK_SELECTOR = '.tcc-jump, .es-idx';

  function getItems(track) {
    return Array.prototype.filter.call(track.children, function (el) {
      return el.matches('a, button, label');
    });
  }

  function getCheckedLabel(track) {
    var parent = track.parentElement;
    if (!parent) return null;

    var checked = parent.querySelector('input[type="radio"]:checked');
    if (!checked) return null;

    return track.querySelector('label[for="' + CSS.escape(checked.id) + '"]');
  }

  function getActive(track, items) {
    if (track.classList.contains('fz-seg')) {
      var checkedLabel = getCheckedLabel(track);
      if (checkedLabel) return checkedLabel;
    }

    return items.find(function (item) {
      return item.classList.contains('is-active') ||
        item.classList.contains('active') ||
        item.getAttribute('aria-selected') === 'true' ||
        item.getAttribute('aria-pressed') === 'true';
    }) || items[0] || null;
  }

  function initTrack(track) {
    if (track.dataset.iosSegInit === '1') return;

    var items = getItems(track);
    if (items.length < 2) return;

    track.dataset.iosSegInit = '1';
    track.classList.add('has-ios-thumb');

    if (window.getComputedStyle(track).position === 'static') {
      track.style.position = 'relative';
    }

    var thumb = document.createElement('span');
    thumb.className = 'ios-seg-thumb';
    thumb.setAttribute('aria-hidden', 'true');
    track.insertBefore(thumb, track.firstChild);

    var frame = 0;

    function move(target, instant) {
      if (!target || !target.getBoundingClientRect) return;

      var itemRect = target.getBoundingClientRect();
      var trackRect = track.getBoundingClientRect();
      if (!itemRect.width || !itemRect.height) return;

      var x = itemRect.left - trackRect.left + track.scrollLeft - track.clientLeft;

      if (instant) thumb.style.transition = 'none';
      thumb.style.width = itemRect.width + 'px';
      thumb.style.transform = 'translate3d(' + x + 'px, 0, 0)';

      if (instant) {
        // Força o navegador a aplicar o estado sem transição antes de restaurá-la.
        void thumb.offsetHeight;
        thumb.style.transition = '';
      }
    }

    function scheduleMove(instant) {
      if (frame) cancelAnimationFrame(frame);
      frame = requestAnimationFrame(function () {
        frame = 0;
        move(getActive(track, items), !!instant);
      });
    }

    if (track.matches(TRACK_SELECTOR)) {
      function syncHash(instant) {
        var hash = window.location.hash;
        var target = hash ? items.find(function (item) {
          return item.getAttribute('href') === hash;
        }) : null;

        target = target || items.find(function (item) {
          return item.classList.contains('is-active');
        }) || items[0];

        items.forEach(function (item) {
          item.classList.toggle('is-active', item === target);
        });

        move(target, !!instant);
      }

      syncHash(true);
      window.addEventListener('hashchange', function () {
        syncHash(false);
      });
    }

    items.forEach(function (item) {
      item.addEventListener('click', function () {
        if (track.matches(TRACK_SELECTOR)) {
          items.forEach(function (candidate) {
            candidate.classList.toggle('is-active', candidate === item);
          });
        }
        scheduleMove(false);
      });
    });

    if (track.classList.contains('fz-seg') && track.parentElement) {
      track.parentElement.querySelectorAll('input[type="radio"]').forEach(function (radio) {
        radio.addEventListener('change', function () {
          scheduleMove(false);
        });
      });
    }

    // Mudanças de estado acessível ou de classe também atualizam a pílula.
    var mutationObserver = new MutationObserver(function () {
      scheduleMove(false);
    });

    items.forEach(function (item) {
      mutationObserver.observe(item, {
        attributes: true,
        attributeFilter: ['class', 'aria-selected', 'aria-pressed']
      });
    });

    // Recalcula se o texto, fonte, largura do controle ou item mudar.
    if ('ResizeObserver' in window) {
      var resizeObserver = new ResizeObserver(function () {
        scheduleMove(true);
      });
      resizeObserver.observe(track);
      items.forEach(function (item) {
        resizeObserver.observe(item);
      });
    } else {
      window.addEventListener('resize', function () {
        scheduleMove(true);
      }, { passive: true });
    }

    // A pílula acompanha a posição correta quando as fontes web terminam de carregar.
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        scheduleMove(true);
      });
    }

    scheduleMove(true);
  }

  function boot() {
    document.querySelectorAll(SELECTORS).forEach(initTrack);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }
})();

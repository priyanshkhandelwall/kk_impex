/* K. K. Impex – site behaviour (vanilla JS, no dependencies). */
(function () {
  'use strict';
  var d = document, root = d.documentElement;
  var WA = 'https://wa.me/919829433384';
  var EMAIL = 'darshan2k123@yahoo.com';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  var $ = function (s, c) { return (c || d).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };

  function waLink(text) { return WA + '?text=' + encodeURIComponent(text); }
  function enquiryText(name) {
    return 'Hello K. K. Impex, I\'m interested in ' + name + '.\nSize:\nQuantity:\nCity:\n' +
      'Please share price and availability.';
  }

  /* Footer year */
  $$('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });

  /* Sticky header: shrink + glass on scroll */
  var header = $('.site-header');
  if (header) {
    var onScroll = function () { header.classList.toggle('is-scrolled', window.scrollY > 24); };
    requestAnimationFrame(onScroll);
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* Focus trap helper for drawer and modal */
  function trap(container, e) {
    if (e.key !== 'Tab') return;
    var f = $$('a[href],button:not([disabled]),input,select,textarea,[tabindex]:not([tabindex="-1"])', container)
      .filter(function (el) { return el.offsetParent !== null; });
    if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (e.shiftKey && d.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && d.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* Mobile drawer */
  var drawer = $('#drawer'), toggle = $('.nav-toggle');
  if (drawer && toggle) {
    var closeBtn = $('.drawer-close', drawer);
    var openDrawer = function () {
      drawer.classList.add('is-open');
      drawer.removeAttribute('inert');
      drawer.setAttribute('aria-hidden', 'false');
      toggle.setAttribute('aria-expanded', 'true');
      d.body.classList.add('no-scroll');
      setTimeout(function () { closeBtn.focus(); }, 50);
    };
    var closeDrawer = function () {
      drawer.classList.remove('is-open');
      drawer.setAttribute('inert', '');
      drawer.setAttribute('aria-hidden', 'true');
      toggle.setAttribute('aria-expanded', 'false');
      d.body.classList.remove('no-scroll');
      toggle.focus();
    };
    toggle.addEventListener('click', openDrawer);
    closeBtn.addEventListener('click', closeDrawer);
    drawer.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeDrawer();
      trap(drawer, e);
    });
    $$('a', drawer).forEach(function (a) { a.addEventListener('click', function () { if (a.hash && a.pathname === location.pathname) closeDrawer(); }); });
  }

  /* Scroll reveal with stagger inside grids */
  var reveals = $$('.reveal');
  $$('[data-stagger]').forEach(function (g) {
    Array.prototype.forEach.call(g.children, function (c, i) {
      c.classList.add('reveal');
      c.style.setProperty('--d', Math.min(i, 8) * 0.07 + 's');
      reveals.push(c);
    });
  });
  var revealAll = function () { reveals.forEach(function (el) { el.classList.add('is-in'); }); };
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    reveals.forEach(function (el) {
      // Anything already in the viewport is shown straight away; the rest fades in on scroll.
      if (el.getBoundingClientRect().top < window.innerHeight) el.classList.add('is-in');
      else io.observe(el);
    });
    // Content must never stay hidden: show everything after 1.5 s, and always before printing.
    setTimeout(revealAll, 1500);
    window.addEventListener('beforeprint', revealAll);
  } else {
    revealAll();
  }

  /* Desktop-only: 3D tilt on product cards, magnetic buttons */
  if (finePointer && !reduce) {
    $$('.pcard').forEach(function (card) {
      card.addEventListener('mousemove', function (e) {
        var r = card.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        card.style.transform = 'perspective(900px) rotateX(' + (-y * 6) + 'deg) rotateY(' + (x * 6) + 'deg) translateY(-6px)';
      });
      card.addEventListener('mouseleave', function () { card.style.transform = ''; });
    });
    $$('.btn--magnetic').forEach(function (b) {
      b.addEventListener('mousemove', function (e) {
        var r = b.getBoundingClientRect();
        b.style.transform = 'translate(' + (e.clientX - r.left - r.width / 2) * 0.18 + 'px,' + (e.clientY - r.top - r.height / 2) * 0.28 + 'px)';
      });
      b.addEventListener('mouseleave', function () { b.style.transform = ''; });
    });
  }

  /* Cards outside the Products page: a click anywhere opens the product page */
  if (!$('#product-grid')) {
    $$('.pcard').forEach(function (card) {
      card.addEventListener('click', function (e) {
        if (e.target.closest('a,button')) return;
        var a = $('h3 a', card);
        if (a) location.href = a.href;
      });
    });
  }

  /* ---------- Products page: filter, search, deep links, quick view ---------- */
  var grid = $('#product-grid');
  if (grid) {
    var cards = $$('.pcard', grid);
    var chips = $$('.chip');
    var search = $('#product-search');
    var note = $('#result-note');
    var empty = $('#no-results');
    var current = 'all';

    var apply = function () {
      var q = (search.value || '').trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (c) {
        var ok = (current === 'all' || c.dataset.group === current) &&
                 (!q || c.dataset.name.toLowerCase().indexOf(q) !== -1);
        c.hidden = !ok;
        if (ok) shown++;
      });
      chips.forEach(function (ch) { ch.setAttribute('aria-pressed', String(ch.dataset.filter === current)); });
      note.textContent = 'Showing ' + shown + ' of ' + cards.length + ' products';
      empty.hidden = shown !== 0;
    };
    var fromHash = function () {
      var m = /group=([\w-]+)/.exec(location.hash);
      var g = m ? m[1] : 'all';
      current = chips.some(function (c) { return c.dataset.filter === g; }) ? g : 'all';
      apply();
    };
    chips.forEach(function (ch) {
      ch.addEventListener('click', function () {
        current = ch.dataset.filter;
        history.replaceState(null, '', current === 'all' ? location.pathname : '#group=' + current);
        apply();
      });
    });
    search.addEventListener('input', apply);
    window.addEventListener('hashchange', fromHash);
    fromHash();

    /* Quick-view modal */
    var modal = $('#qv-modal');
    var data = (window.KK_DATA && window.KK_DATA.products) || [];
    var lastFocus = null;
    var openModal = function (card) {
      var id = card.dataset.id;
      var p = data.filter(function (x) { return x.id === id; })[0] || {};
      var name = card.dataset.name;
      var img = $('img', card);
      $('#qv-img').src = img.currentSrc || img.src;
      $('#qv-img').alt = img.alt;
      $('#qv-title').textContent = name.replace(/ \/ /g, '\u00a0/\u00a0');   // "/" never starts or ends a line
      $('#qv-group').textContent = $('.tag-g', card).textContent;
      $('#qv-desc').textContent = p.desc || '';
      var det = (p.details && p.details.length) ? p.details : ['Available in multiple sizes – ask for details'];
      var ul = $('#qv-details'); ul.innerHTML = '';
      det.forEach(function (t) { var li = d.createElement('li'); li.textContent = t; ul.appendChild(li); });
      $('#qv-wa').href = waLink(enquiryText(name));
      $('#qv-page').href = $('h2 a, h3 a', card).getAttribute('href');
      lastFocus = d.activeElement;
      modal.classList.add('is-open');
      modal.removeAttribute('inert');
      modal.setAttribute('aria-hidden', 'false');
      d.body.classList.add('no-scroll');
      setTimeout(function () { $('.modal-close', modal).focus(); }, 30);
    };
    var closeModal = function () {
      modal.classList.remove('is-open');
      modal.setAttribute('inert', '');
      modal.setAttribute('aria-hidden', 'true');
      d.body.classList.remove('no-scroll');
      if (lastFocus) lastFocus.focus();
    };
    cards.forEach(function (card) {
      card.addEventListener('click', function (e) {
        if (e.target.closest('a')) return;           // links (Enquire / product page) behave normally
        openModal(card);
      });
    });
    $$('[data-close]', modal).forEach(function (el) { el.addEventListener('click', closeModal); });
    modal.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeModal();
      trap(modal, e);
    });
  }

  /* ---------- Contact form: validate, then send via WhatsApp or email ---------- */
  var form = $('#enquiry-form');
  if (form) {
    var done = $('#form-done');
    var setErr = function (field, msg) {
      var input = form.elements[field], err = $('#err-' + field);
      input.setAttribute('aria-invalid', msg ? 'true' : 'false');
      err.textContent = msg || '';
    };
    var validate = function () {
      var f = form.elements, ok = true, first = null;
      var check = function (name, msg) {
        setErr(name, msg);
        if (msg) { ok = false; first = first || f[name]; }
      };
      check('name', f.name.value.trim() ? '' : 'Please enter your name.');
      var digits = f.phone.value.replace(/\D/g, '');
      check('phone', !digits ? 'Please enter your phone number.' : (digits.length < 10 || digits.length > 13 ? 'Please enter a valid phone number (10 digits, with or without +91).' : ''));
      check('message', f.message.value.trim() ? '' : 'Please enter a short message.');
      if (first) first.focus();
      return ok;
    };
    var compose = function () {
      var f = form.elements;
      var products = $$('input[name="products"]:checked', form).map(function (o) { return o.value; });
      var lines = [
        'Hello K. K. Impex, I would like a quote.',
        '',
        'Name: ' + f.name.value.trim()
      ];
      if (f.company.value.trim()) lines.push('Company: ' + f.company.value.trim());
      if (f.city.value.trim()) lines.push('City: ' + f.city.value.trim());
      lines.push('Phone: ' + f.phone.value.trim());
      if (products.length) lines.push('Product(s): ' + products.join(', '));
      if (f.quantity.value.trim()) lines.push('Quantity: ' + f.quantity.value.trim());
      lines.push('', 'Message: ' + f.message.value.trim());
      return lines.join('\n');
    };
    ['name', 'phone', 'message'].forEach(function (n) {
      form.elements[n].addEventListener('input', function () {
        if (form.elements[n].getAttribute('aria-invalid') === 'true') setErr(n, '');
      });
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var via = (e.submitter && e.submitter.value) || 'whatsapp';
      done.hidden = true;
      if (!validate()) return;
      var body = compose();
      if (via === 'email') {
        var subject = 'Quote enquiry from ' + form.elements.name.value.trim() + ' – K. K. Impex website';
        window.location.href = 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
        done.textContent = 'Thank you! Your email app should open with the enquiry ready to send. If it does not, write to ' + EMAIL + '.';
      } else {
        window.open(waLink(body), '_blank', 'noopener');
        done.textContent = 'Thank you! WhatsApp should open with your enquiry ready to send. If it does not, call +91 98294 33384.';
      }
      done.hidden = false;
      form.dataset.lastMessage = body;   // used by QA tests
    });
  }
})();

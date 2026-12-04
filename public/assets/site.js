(() => {
  const t = document.querySelector('.nav-toggle');
  const nav = document.getElementById('site-nav');
  const header = document.querySelector('.site-header');
  if (t && nav) {
    // Mobile extras: a call button in the bar, a call button in the menu, and submenu toggles.
    const call = document.createElement('a');
    call.className = 'nav-call'; call.href = 'tel:+18303354347'; call.setAttribute('aria-label', 'Call (830) 335-4347');
    call.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg>';
    t.before(call);
    const cta = nav.querySelector('.nav__cta');
    if (cta) { const c2 = document.createElement('a'); c2.className = 'btn btn--ghost nav__call-btn'; c2.href = 'tel:+18303354347'; c2.textContent = 'Call (830) 335-4347'; cta.appendChild(c2); }
    nav.querySelectorAll('.has-sub').forEach((li, i) => {
      const sub = li.querySelector('ul'); const label = li.querySelector('a').textContent.trim();
      sub.id = sub.id || 'subnav-' + i;
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'sub-toggle'; b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-controls', sub.id); b.setAttribute('aria-label', 'Show ' + label + ' pages');
      b.addEventListener('click', () => { const open = !li.classList.contains('is-expanded'); li.classList.toggle('is-expanded', open); b.setAttribute('aria-expanded', String(open)); });
      li.querySelector('a').after(b);
    });
    const here = location.pathname;
    nav.querySelectorAll('a[href]').forEach(a => { if (a.getAttribute('href') === here) { a.setAttribute('aria-current', 'page'); const li = a.closest('.has-sub'); if (li && li.querySelector('ul').contains(a)) { li.classList.add('is-expanded'); li.querySelector('.sub-toggle').setAttribute('aria-expanded', 'true'); } } });
    const setOpen = open => {
      if (open && header) document.documentElement.style.setProperty('--hdr', Math.max(0, header.getBoundingClientRect().bottom) + 'px');
      t.setAttribute('aria-expanded', String(open)); t.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      nav.classList.toggle('is-open', open); document.body.classList.toggle('nav-open', open);
    };
    t.addEventListener('click', () => setOpen(t.getAttribute('aria-expanded') !== 'true'));
    nav.addEventListener('click', e => { if (e.target.closest('a')) setOpen(false); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('is-open')) { setOpen(false); t.focus(); } });
    matchMedia('(min-width: 1021px)').addEventListener('change', e => { if (e.matches) setOpen(false); });
  }
  document.querySelectorAll('[data-year]').forEach(e => e.textContent = new Date().getFullYear());
  // Missing images: hide the broken icon but keep the layout box.
  document.querySelectorAll('main img').forEach(img => {
    const mark = () => { if (img.dataset.ph) return; const tile = img.closest('ul li'); if (tile && tile.closest('[class*="gallery"], [class*="swatch"], .isotope')) { tile.hidden = true; tile.style.display = 'none'; return; } img.dataset.ph = '1'; img.classList.add('img-missing'); img.src = '/assets/placeholder.svg'; };
    if (img.complete && img.naturalWidth === 0) mark(); else img.addEventListener('error', mark);
  });
  // Photo lightbox for gallery links marked data-lightbox.
  const links = [...document.querySelectorAll('a[data-lightbox]')];
  if (links.length) {
    const box = document.createElement('div');
    box.className = 'lightbox'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Photo viewer');
    box.innerHTML = '<figure><img alt=""><figcaption></figcaption></figure><button class="lightbox__close" aria-label="Close">×</button><button class="lightbox__prev" aria-label="Previous photo">‹</button><button class="lightbox__next" aria-label="Next photo">›</button>';
    document.body.appendChild(box);
    const img = box.querySelector('img'), cap = box.querySelector('figcaption');
    let idx = 0, last = null, x0 = null;
    const visible = () => links.filter(a => !a.closest('li[hidden]'));
    const show = i => { const list = visible(); idx = (i + list.length) % list.length; const a = list[idx]; img.src = a.href; img.alt = a.querySelector('img')?.alt || ''; cap.textContent = a.dataset.caption || ''; };
    const open = a => { last = a; show(visible().indexOf(a)); box.classList.add('is-open'); document.body.classList.add('lightbox-open'); box.querySelector('.lightbox__close').focus(); };
    const close = () => { box.classList.remove('is-open'); document.body.classList.remove('lightbox-open'); img.removeAttribute('src'); last && last.focus(); };
    links.forEach(a => a.addEventListener('click', e => { e.preventDefault(); open(a); }));
    box.querySelector('.lightbox__close').addEventListener('click', close);
    box.querySelector('.lightbox__prev').addEventListener('click', () => show(idx - 1));
    box.querySelector('.lightbox__next').addEventListener('click', () => show(idx + 1));
    box.addEventListener('click', e => { if (e.target === box) close(); });
    document.addEventListener('keydown', e => { if (!box.classList.contains('is-open')) return; if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') show(idx - 1); if (e.key === 'ArrowRight') show(idx + 1); });
    box.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, { passive: true });
    box.addEventListener('touchend', e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 50) show(idx + (dx < 0 ? 1 : -1)); x0 = null; });
  }
  document.querySelectorAll('form.quote-form').forEach(form => {
    let status = form.querySelector('.quote-form__status');
    if (!status) { status = document.createElement('p'); status.className = 'quote-form__status'; status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite'); form.appendChild(status); }
    const btn = form.querySelector('button[type=submit], button:not([type]), input[type=submit]');
    const label = btn ? btn.textContent : '';
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      if (btn) { btn.disabled = true; btn.textContent = 'Sending…'; }
      status.className = 'quote-form__status'; status.textContent = '';
      const fd = new FormData(form);
      try {
        const ac = new AbortController(); const timer = setTimeout(() => ac.abort(), 15000);
        const res = await fetch('/api/contact', { method: 'POST', body: fd, headers: { Accept: 'application/json' }, signal: ac.signal }).finally(() => clearTimeout(timer));
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok) throw new Error(data.error || 'Something went wrong');
        // Also email the lead to Ryan via FormSubmit. keepalive lets it finish after we leave the page.
        try {
          fetch('https://formsubmit.co/ajax/ryan@epoxyelitellc.com', {
            method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
            body: JSON.stringify({ _subject: 'New quote request: ' + String(fd.get('name') || '').slice(0, 80), _template: 'table', _captcha: 'false',
              _replyto: fd.get('email'), Name: fd.get('name'), Email: fd.get('email'), Phone: fd.get('phone') || '(not given)',
              'Project details': fd.get('message'), Page: location.pathname }),
          }).catch(() => {});
        } catch (_) {}
        location.href = '/thank-you/';
      } catch (err) {
        if (btn) { btn.disabled = false; btn.textContent = label; }
        status.classList.add('is-error');
        status.innerHTML = (err && err.message && !/abort|fetch|network/i.test(err.message) ? err.message + ' ' : 'Sorry, that didn’t go through. ') + 'Please try again, or call <a href="tel:+18303354347">(830) 335-4347</a>.';
      }
    });
  });
})();

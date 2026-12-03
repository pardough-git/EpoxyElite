(() => {
  const t = document.querySelector('.nav-toggle');
  const nav = document.getElementById('site-nav');
  if (t && nav) t.addEventListener('click', () => {
    const open = t.getAttribute('aria-expanded') === 'true';
    t.setAttribute('aria-expanded', String(!open));
    nav.classList.toggle('is-open', !open);
    document.body.classList.toggle('nav-open', !open);
  });
  document.querySelectorAll('[data-year]').forEach(e => e.textContent = new Date().getFullYear());
  // Missing images: hide the broken icon but keep the layout box.
  document.querySelectorAll('main img').forEach(img => {
    const mark = () => { if (img.dataset.ph) return; const tile = img.closest('ul li'); if (tile && tile.closest('[class*="gallery"], [class*="swatch"], .isotope')) { tile.hidden = true; tile.style.display = 'none'; return; } img.dataset.ph = '1'; img.classList.add('img-missing'); img.src = '/assets/placeholder.svg'; };
    if (img.complete && img.naturalWidth === 0) mark(); else img.addEventListener('error', mark);
  });
  document.querySelectorAll('form.quote-form').forEach(form => {
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const status = form.querySelector('.quote-form__status');
      const btn = form.querySelector('button[type=submit]');
      if (!form.checkValidity()) { form.reportValidity(); return; }
      btn.disabled = true; status.className = 'quote-form__status'; status.textContent = 'Sending…';
      try {
        const res = await fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok) throw new Error(data.error || 'Something went wrong');
        form.reset();
        status.classList.add('is-ok');
        status.textContent = "Thanks! We got your message and will reach out shortly.";
      } catch (err) {
        status.classList.add('is-error');
        status.innerHTML = 'Sorry, that didn’t go through. Please call <a href="tel:+18302672964">(830) 267-2964</a> or email <a href="mailto:ryan@epoxyelitellc.com">ryan@epoxyelitellc.com</a>.';
      } finally { btn.disabled = false; }
    });
  });
})();

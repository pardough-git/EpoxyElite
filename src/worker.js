// Epoxy Elite site worker: serves static assets and handles the quote form.
import { sendMail } from './smtp.js';
const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });

async function handleContact(request, env) {
  const wantsHtml = !(request.headers.get('accept') || '').includes('application/json');
  const done = () => wantsHtml ? Response.redirect(new URL('/thank-you/', request.url).toString(), 303) : json({ ok: true });
  if (request.method !== 'POST') return json({ ok: false, error: 'Method not allowed' }, 405);
  let form;
  try { form = await request.formData(); } catch { return json({ ok: false, error: 'Bad request' }, 400); }
  const get = k => String(form.get(k) || '').trim().slice(0, 5000);
  if (get('company')) return done(); // honeypot: pretend success for bots
  const entry = { name: get('name'), email: get('email'), phone: get('phone'), message: get('message'),
    page: request.headers.get('referer') || '', ip: request.headers.get('cf-connecting-ip') || '', at: new Date().toISOString() };
  if (!entry.name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(entry.email) || !entry.message) return json({ ok: false, error: 'Please fill in your name, a valid email and a message.' }, 400);
  const id = `${entry.at}_${crypto.randomUUID().slice(0, 8)}`;
  await env.LEADS.put(`lead:${id}`, JSON.stringify(entry));
  // Email the lead through Google Workspace. The lead is already saved, so a mail failure
  // is logged rather than shown to the visitor.
  if (env.SMTP_PASS) {
    const safeReply = entry.email.replace(/[\r\n<>]/g, '');
    const text = [
      `New quote request from the website`,
      ``,
      `Name:  ${entry.name}`,
      `Email: ${entry.email}`,
      `Phone: ${entry.phone || '(not given)'}`,
      ``,
      `Project details:`,
      entry.message,
      ``,
      `Sent from ${entry.page || 'epoxyelitellc.com'} at ${entry.at}`,
    ].join('\n');
    try {
      await sendMail({ host: 'smtp.gmail.com', user: env.SMTP_USER, pass: env.SMTP_PASS, from: env.SMTP_USER,
        to: env.LEAD_TO, replyTo: `${entry.name.replace(/[\r\n"<>]/g, '')} <${safeReply}>`,
        subject: `New quote request: ${entry.name.replace(/[\r\n]/g, ' ').slice(0, 80)}`, text });
    } catch (err) {
      console.error('Lead email failed', id, err.message);
    }
  }
  return done();
}

// Old WordPress addresses that Google or other sites may still link to.
const REDIRECTS = {
  '/index.php': '/', '/home/': '/', '/services/': '/flooring-services/', '/type-of-epoxy/': '/types-of-epoxy/',
  '/epoxy-flooring/': '/flooring-services/', '/gallery/': '/flooring-gallery/', '/faq/': '/epoxy-faq/',
  '/about/': '/about-your-flooring-experts/', '/about-us/': '/about-your-flooring-experts/', '/contact/': '/contact-us/',
  '/reviews/': '/testimonials/', '/feed/': '/blog/', '/comments/feed/': '/blog/', '/privacy-policy/': '/',
  '/sitemap_index.xml': '/sitemap.xml', '/wp-sitemap.xml': '/sitemap.xml', '/sitemap.xml.gz': '/sitemap.xml',
  '/austin/': '/epoxy-flooring-austin-tx/', '/san-antonio/': '/epoxy-flooring-san-antonio-tx/',
  '/new-braunfels/': '/epoxy-flooring-new-braunfels-tx/', '/san-marcos/': '/epoxy-flooring-san-marcos-tx/',
};
const LONG_CACHE = /^\/(images|assets)\//;

function oldUrl(url) {
  const p = url.pathname;
  const key = p.endsWith('/') || p.includes('.') ? p : p + '/';
  if (REDIRECTS[key]) return REDIRECTS[key];
  if (p.startsWith('/wp-content/uploads/')) return '/images/' + p.slice('/wp-content/uploads/'.length);
  if (/^\/[a-z0-9_-]*sitemap[a-z0-9_-]*\.xml$/i.test(p) && p !== '/sitemap.xml') return '/sitemap.xml';
  if (/^\/(wp-admin|wp-login\.php|wp-json|xmlrpc\.php)/.test(p)) return '/';
  if (/^\/(category|tag|author)\/.+/.test(p) && p !== '/category/uncategorized/') return '/blog/';
  if (/^\/blog\/page\/\d+\/?$/.test(p)) return '/blog/';
  if (/\/feed\/?$/.test(p)) return p.replace(/feed\/?$/, '');
  const q = url.searchParams;
  if (p === '/' && (q.has('p') || q.has('page_id') || q.has('s') || q.has('cat'))) return q.get('page_id') === '188' ? '/epoxy-faq/' : '/';
  return null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.epoxyelitellc.com') {
      url.hostname = 'epoxyelitellc.com';
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname === '/api/contact') return handleContact(request, env);
    const target = oldUrl(url);
    if (target) return Response.redirect(new URL(target, url.origin).toString(), 301);

    let res = await env.ASSETS.fetch(request);
    // Asset server adds or drops trailing slashes with a temporary 307; make it permanent for Google.
    if (res.status === 307 && res.headers.get('location')) {
      return Response.redirect(new URL(res.headers.get('location'), url.origin).toString(), 301);
    }
    const headers = new Headers(res.headers);
    let changed = false;
    if (res.ok && LONG_CACHE.test(url.pathname)) { headers.set('cache-control', 'public, max-age=2592000'); changed = true; }
    // Keep the workers.dev preview address out of Google; only the real domain should be indexed.
    if (url.hostname !== 'epoxyelitellc.com') { headers.set('x-robots-tag', 'noindex'); changed = true; }
    return changed ? new Response(res.body, { status: res.status, statusText: res.statusText, headers }) : res;
  },
};

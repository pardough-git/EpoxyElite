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

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.epoxyelitellc.com') {
      url.hostname = 'epoxyelitellc.com';
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname === '/api/contact') return handleContact(request, env);
    return env.ASSETS.fetch(request);
  },
};

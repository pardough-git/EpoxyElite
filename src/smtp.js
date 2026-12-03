// Minimal SMTP client over implicit TLS (port 465) for sending quote-form notifications.
import { connect } from 'cloudflare:sockets';

const enc = new TextEncoder();
const dec = new TextDecoder();
const b64 = s => btoa(String.fromCharCode(...enc.encode(s)));

export async function sendMail({ host, port = 465, user, pass, from, to, replyTo, subject, text }) {
  const socket = connect({ hostname: host, port }, { secureTransport: 'on' });
  const writer = socket.writable.getWriter();
  const reader = socket.readable.getReader();
  let buf = '';

  async function reply() {
    // Read until a complete reply: a line with "NNN " (space after the code).
    for (;;) {
      const lines = buf.split('\r\n');
      for (let i = 0; i < lines.length - 1; i++) {
        if (/^\d{3} /.test(lines[i])) {
          const out = lines.slice(0, i + 1).join('\n');
          buf = lines.slice(i + 1).join('\r\n');
          return { code: +lines[i].slice(0, 3), text: out };
        }
      }
      const { value, done } = await reader.read();
      if (done) throw new Error('SMTP connection closed');
      buf += dec.decode(value, { stream: true });
    }
  }
  async function cmd(line, expect) {
    if (line !== null) await writer.write(enc.encode(line + '\r\n'));
    const r = await reply();
    if (!expect.includes(r.code)) throw new Error(`SMTP ${line ? line.split(' ')[0] : 'greeting'} failed: ${r.text}`);
    return r;
  }

  try {
    await cmd(null, [220]);
    await cmd('EHLO epoxyelitellc.com', [250]);
    await cmd('AUTH LOGIN', [334]);
    await cmd(b64(user), [334]);
    await cmd(b64(pass), [235]);
    await cmd(`MAIL FROM:<${from}>`, [250]);
    for (const rcpt of [].concat(to)) await cmd(`RCPT TO:<${rcpt}>`, [250, 251]);
    await cmd('DATA', [354]);
    const headers = [
      `From: Epoxy Elite Website <${from}>`,
      `To: ${[].concat(to).join(', ')}`,
      replyTo ? `Reply-To: ${replyTo}` : null,
      `Subject: =?UTF-8?B?${b64(subject)}?=`,
      `Date: ${new Date().toUTCString()}`,
      `Message-ID: <${crypto.randomUUID()}@epoxyelitellc.com>`,
      'MIME-Version: 1.0',
      'Content-Type: text/plain; charset=UTF-8',
      'Content-Transfer-Encoding: base64',
    ].filter(Boolean).join('\r\n');
    const body = b64(text).replace(/.{1,76}/g, '$&\r\n');
    await cmd(`${headers}\r\n\r\n${body}\r\n.`, [250]);
    await cmd('QUIT', [221]).catch(() => {});
  } finally {
    try { await writer.close(); } catch {}
    try { socket.close(); } catch {}
  }
}

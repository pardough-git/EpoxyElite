# Epoxy Elite website

The website for [epoxyelitellc.com](https://epoxyelitellc.com), hosted on Cloudflare Workers.

## How it works

- `public/` is the website: plain HTML pages, plus `assets/` (CSS, JS, icons) and `images/`.
  Each page lives at `public/<path>/index.html`, matching its URL.
- `src/worker.js` serves those files, redirects `www` to the bare domain, and receives the
  quote form at `/api/contact`. Each submission is saved in the `LEADS` KV store and emailed
  to `LEAD_TO` through Google Workspace SMTP (`src/smtp.js`), signed in as `SMTP_USER` with the
  app password stored as the Worker secret `SMTP_PASS` (set it in the Cloudflare dashboard:
  Workers & Pages › epoxyelite-site › Settings › Variables and Secrets). The secret is set.
  If the app password is ever revoked, leads are still saved but the email stops; make a new
  app password for ryan@ and replace the secret. After sending, visitors go to `/thank-you/`.
- Every push to `main` deploys automatically through `.github/workflows/deploy.yml`.
  It needs a repository secret named `CLOUDFLARE_API_TOKEN`.

## Editing

Change the HTML in `public/` and push to `main`. The header and footer are repeated in every
page, so a menu change means updating each file (a find-and-replace across `public/` works).

Images go in `public/images/` at the path the pages already reference
(see `tools/content/images-needed.txt` for the full list).

To preview locally: `npm install && npx wrangler dev`.

## DNS (Cloudflare)

Email is Google Workspace. Never remove the MX records (`aspmx.l.google.com` and `alt1`–`alt4`)
or the `google-site-verification` TXT record. The website records for `epoxyelitellc.com`
and `www` are managed by the Worker's custom domains.

## Where this came from

The pages were rebuilt from the recovered HTML of the previous WordPress site using
`tools/import_wordpress.py` (a one-time import, kept for reference).

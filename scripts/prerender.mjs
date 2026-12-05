/**
 * Writes static HTML for every public page, plus sitemap.xml, after `vite build`.
 *
 * Why: the site is a single-page app, so the server used to send an empty <div id="root"> and every word was drawn
 * by JavaScript. Search engines and AI assistants that don't run JavaScript saw nothing. Each page now ships its
 * real text, its own title, description and canonical URL, and JSON-LD structured data. The browser app then
 * renders over it as before.
 *
 * Needs: dist/ (client build) and dist-server/entry-server.js (`vite build --ssr src/entry-server.tsx`).
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(root, 'dist');
const serverDir = join(root, 'dist-server');

// The Supabase client reads localStorage when its module loads. Give it an empty in-memory store at build time;
// renderToString runs no effects, so nothing is fetched.
if (typeof globalThis.localStorage === 'undefined') {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => void store.set(k, String(v)),
    removeItem: (k) => void store.delete(k),
    clear: () => store.clear(),
    key: (i) => [...store.keys()][i] ?? null,
    get length() {
      return store.size;
    },
  };
}

// React warns that layout effects don't run on the server. That's expected here: the browser app re-renders the
// page, so the warning is noise in the build log.
const consoleError = console.error;
console.error = (msg, ...rest) => {
  if (typeof msg === 'string' && msg.includes('useLayoutEffect does nothing on the server')) return;
  consoleError(msg, ...rest);
};

const { render, getPageMeta, prerenderPaths, SITE_URL, BLOG_POSTS } = await import(pathToFileURL(join(serverDir, 'entry-server.js')).href);

const template = readFileSync(join(dist, 'index.html'), 'utf8');
// Unprerendered shell for every other URL (workspace, portal, articles): vercel.json rewrites to it, so those
// routes don't flash the prerendered homepage before the app loads.
writeFileSync(join(dist, 'app.html'), template);

const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// JSON-LD inside <script>: only "</" needs breaking up.
const ld = (obj) => JSON.stringify(obj).replace(/<\//g, '<\\/');

const withMeta = (html, meta) =>
  html
    .replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(meta.title)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*(")/, `$1${esc(meta.description)}$2`)
    .replace(/(<link rel="canonical" href=")[^"]*(")/, `$1${esc(meta.canonical)}$2`)
    .replace(/(<meta property="og:url" content=")[^"]*(")/, `$1${esc(meta.canonical)}$2`)
    .replace(/(<meta property="og:title" content=")[^"]*(")/, `$1${esc(meta.title)}$2`)
    .replace(/(<meta property="og:description" content=")[^"]*(")/, `$1${esc(meta.description)}$2`)
    .replace(
      '</head>',
      `${meta.jsonLd.map((o) => `    <script type="application/ld+json">${ld(o)}</script>`).join('\n')}\n  </head>`,
    );

const paths = prerenderPaths();
const failed = [];

for (const path of paths) {
  try {
    const body = render(path);
    const html = withMeta(template, getPageMeta(path)).replace('<div id="root"></div>', `<div id="root">${body}</div>`);
    const out = path === '/' ? join(dist, 'index.html') : join(dist, path.slice(1), 'index.html');
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, html);
  } catch (err) {
    failed.push(path);
    console.error(`prerender: ${path} failed, it will load as before (client-side only).`, err);
  }
}

const today = new Date().toISOString().slice(0, 10);
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${paths
  .filter((p) => !failed.includes(p))
  .map((p) => `  <url><loc>${SITE_URL}${p === '/' ? '/' : p}</loc><lastmod>${today}</lastmod></url>`)
  .join('\n')}
</urlset>
`;
writeFileSync(join(dist, 'sitemap.xml'), sitemap);

rmSync(serverDir, { recursive: true, force: true });
console.log(`prerender: wrote ${paths.length - failed.length}/${paths.length} pages and sitemap.xml`);
for (const post of BLOG_POSTS) {
  if (post.image && !existsSync(join(dist, post.image))) {
    console.error(`prerender: /blog/${post.slug} uses image ${post.image}, which is not in public/`);
    process.exitCode = 1;
  }
}
if (failed.length) process.exitCode = 1;

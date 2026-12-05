import { markdownToHtml } from '@/lib/markdown';
import { TEAM } from '@/data/team';

export interface BlogPost {
  slug: string;
  title: string;
  summary: string;
  author: string;
  /** From src/data/team.ts when the author is on the team. */
  authorRole?: string;
  /** YYYY-MM-DD */
  date: string;
  image?: string;
  imageAlt?: string;
  imageCredit?: string;
  imageCreditUrl?: string;
  imageLicense?: string;
  imageLicenseUrl?: string;
  tags: string[];
  /** Safe HTML (markdownToHtml escapes any raw HTML in the file). */
  html: string;
  readingTime: number;
}

const files = import.meta.glob('/src/content/blog/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;

/** Splits "---\nkey: value\n---\nbody" into fields and body. Values are plain text; tags are comma-separated. */
function parse(raw: string): { fields: Record<string, string>; body: string } {
  const m = raw.replace(/\r\n?/g, '\n').match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/);
  if (!m) return { fields: {}, body: raw };
  const fields: Record<string, string> = {};
  for (const line of m[1].split('\n')) {
    const i = line.indexOf(':');
    if (i > 0) fields[line.slice(0, i).trim()] = line.slice(i + 1).trim();
  }
  return { fields, body: m[2] };
}

const REQUIRED = ['title', 'summary', 'author', 'date'] as const;
const OPTIONAL = ['tags', 'image', 'imageAlt', 'imageCredit', 'imageCreditUrl', 'imageLicense', 'imageLicenseUrl'] as const;
const KNOWN: readonly string[] = [...REQUIRED, ...OPTIONAL];

/** Fails the build with a message naming the file and the problem. */
function check(file: string, f: Record<string, string>) {
  const fail = (msg: string) => { throw new Error(`${file}: ${msg}`); };
  for (const k of REQUIRED) if (!f[k]) fail(`missing "${k}"`);
  for (const k of Object.keys(f)) if (!KNOWN.includes(k)) fail(`unknown field "${k}". Allowed: ${KNOWN.join(', ')}`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(f.date)) fail(`date must be YYYY-MM-DD, got "${f.date}"`);
  if (!TEAM.some((p) => p.name === f.author)) fail(`author "${f.author}" is not in src/data/team.ts`);
  if (f.image && !f.image.startsWith('/blog/')) fail('image must be a file in public/blog/, written as /blog/<name>');
  if (f.image && !f.imageAlt) fail('image needs imageAlt');
  if (f.imageLicense && !f.imageCredit) fail('imageLicense needs imageCredit (most free licences require attribution)');
}

export const BLOG_POSTS: BlogPost[] = Object.entries(files)
  .map(([path, raw]) => {
    const { fields: f, body } = parse(raw);
    check(path, f);
    const slug = path.split('/').pop()!.replace(/\.md$/, '');
    const words = body.split(/\s+/).filter(Boolean).length;
    return {
      slug,
      title: f.title,
      summary: f.summary,
      author: f.author,
      authorRole: TEAM.find((p) => p.name === f.author)?.role,
      date: f.date,
      image: f.image,
      imageAlt: f.imageAlt,
      imageCredit: f.imageCredit,
      imageCreditUrl: f.imageCreditUrl,
      imageLicense: f.imageLicense,
      imageLicenseUrl: f.imageLicenseUrl,
      tags: f.tags ? f.tags.split(',').map((t) => t.trim()).filter(Boolean) : [],
      html: markdownToHtml(body),
      readingTime: Math.max(1, Math.round(words / 220)),
    };
  })
  .sort((a, b) => b.date.localeCompare(a.date));

export const getBlogPost = (slug?: string) => BLOG_POSTS.find((p) => p.slug === slug);

/** "5 December 2026", without time-zone drift. */
export const formatBlogDate = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number);
  const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  return y && m && d ? `${d} ${months[m - 1]} ${y}` : iso;
};

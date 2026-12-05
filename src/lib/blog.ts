/**
 * The blog: one Markdown file per post in src/content/blog/. See src/content/blog/README.md for how to add one.
 * Posts are bundled at build time, so every post is prerendered to static HTML (readable by search engines and AI
 * assistants) and needs no database.
 */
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

export const BLOG_POSTS: BlogPost[] = Object.entries(files)
  .map(([path, raw]) => {
    const { fields: f, body } = parse(raw);
    const slug = path.split('/').pop()!.replace(/\.md$/, '');
    const words = body.split(/\s+/).filter(Boolean).length;
    return {
      slug,
      title: f.title ?? slug,
      summary: f.summary ?? '',
      author: f.author ?? '',
      authorRole: TEAM.find((p) => p.name === f.author)?.role,
      date: f.date ?? '',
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
  .filter((p) => p.title && p.date)
  .sort((a, b) => b.date.localeCompare(a.date));

export const getBlogPost = (slug?: string) => BLOG_POSTS.find((p) => p.slug === slug);

/** "5 December 2026", without time-zone drift. */
export const formatBlogDate = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number);
  const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  return y && m && d ? `${d} ${months[m - 1]} ${y}` : iso;
};

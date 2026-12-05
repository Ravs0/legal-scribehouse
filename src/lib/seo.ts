/**
 * Per-page title, description, canonical URL and structured data.
 * Used twice: by the build-time prerender (scripts/prerender.mjs, so crawlers that don't run JavaScript
 * see real HTML) and by <ScrollManager /> in the browser (so client-side navigation updates the head too).
 */
import { SITE } from '@/config/site';
import { SERVICES } from '@/data/services';
import { SERVICE_DETAILS } from '@/data/serviceDetails';
import { MARKETS } from '@/data/markets';
import { FAQS } from '@/data/faqs';
import { TEAM } from '@/data/team';
import { BLOG_POSTS, getBlogPost } from '@/lib/blog';

export const SITE_URL = 'https://obiters.com';

export interface PageMeta {
  title: string;
  description: string;
  canonical: string;
  /** JSON-LD objects to embed in the page head. */
  jsonLd: Record<string, unknown>[];
}

const suffix = (t: string) => `${t} · ${SITE.name}`;
const url = (path: string) => `${SITE_URL}${path === '/' ? '/' : path.replace(/\/+$/, '')}`;

const MARKET_NAMES = MARKETS.map((m) => m.name);

const organization = {
  '@type': 'LegalService',
  '@id': `${SITE_URL}/#firm`,
  name: SITE.name,
  url: `${SITE_URL}/`,
  logo: `${SITE_URL}/icon-512.png`,
  image: `${SITE_URL}/og.png`,
  description: SITE.description,
  email: SITE.email,
  address: { '@type': 'PostalAddress', addressLocality: SITE.city, addressCountry: 'SG' },
  areaServed: MARKET_NAMES.map((name) => ({ '@type': 'Country', name })),
  founder: TEAM.filter((p) => p.role === 'Co-founder').map((p) => ({ '@type': 'Person', name: p.name, jobTitle: p.role })),
  knowsAbout: SERVICES.map((s) => s.title),
  hasOfferCatalog: {
    '@type': 'OfferCatalog',
    name: 'Export legal services',
    itemListElement: SERVICES.map((s) => ({
      '@type': 'Offer',
      itemOffered: { '@type': 'Service', name: s.title, url: `${SITE_URL}/services/${SERVICE_DETAILS[s.id].slug}` },
    })),
  },
};

const faqPage = {
  '@type': 'FAQPage',
  mainEntity: FAQS.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })),
};

const graph = (...nodes: Record<string, unknown>[]) => [{ '@context': 'https://schema.org', '@graph': nodes }];

const plain = (title: string, description: string, path: string): PageMeta => ({
  title: suffix(title),
  description,
  canonical: url(path),
  jsonLd: graph(organization),
});

/** Meta for a public path. Unknown paths fall back to the homepage title with their own canonical. */
export function getPageMeta(pathname: string): PageMeta {
  const path = pathname.replace(/\/+$/, '') || '/';

  if (path === '/') {
    return {
      title: `${SITE.name} · Export lawyers for small businesses selling into Southeast Asia`,
      description: SITE.description,
      canonical: url('/'),
      jsonLd: graph(organization, { '@type': 'WebSite', name: SITE.name, url: `${SITE_URL}/` }, faqPage),
    };
  }

  if (path === '/services') {
    return plain(
      'Export legal services for Southeast Asia',
      'Six fixed-fee jobs for small exporters entering ASEAN: market-entry structure, export contracts, customs and FTAs, product registration, trademarks, and disputes.',
      path,
    );
  }

  const service = path.match(/^\/services\/([^/]+)$/);
  if (service) {
    const s = SERVICES.find((x) => SERVICE_DETAILS[x.id]?.slug === service[1]);
    if (s) {
      const d = SERVICE_DETAILS[s.id];
      return {
        title: suffix(d.seoTitle),
        description: d.intro,
        canonical: url(path),
        jsonLd: graph(organization, {
          '@type': 'Service',
          name: s.title,
          description: d.intro,
          serviceType: s.title,
          provider: { '@id': `${SITE_URL}/#firm` },
          areaServed: MARKET_NAMES.map((name) => ({ '@type': 'Country', name })),
          url: url(path),
        }),
      };
    }
  }

  if (path === '/markets') {
    return plain(
      'Exporting to the ten ASEAN markets',
      `Who regulates what, and where small exporters get stuck, in ${MARKET_NAMES.join(', ')}.`,
      path,
    );
  }

  const market = path.match(/^\/markets\/([^/]+)$/);
  if (market) {
    const m = MARKETS.find((x) => x.code.toLowerCase() === market[1].toLowerCase());
    if (m) return plain(`Exporting to ${m.name}: regulators, registration and customs`, m.snapshot, `/markets/${m.code.toLowerCase()}`);
  }

  if (path === '/blog') {
    return plain('Blog', 'Notes on Southeast Asian trade and investment from the Obiters team.', path);
  }

  const blog = path.match(/^\/blog\/([^/]+)$/);
  if (blog) {
    const post = getBlogPost(blog[1]);
    if (post) {
      const author = { '@type': 'Person', name: post.author, ...(post.authorRole ? { jobTitle: `${post.authorRole}, ${SITE.name}` } : {}) };
      return {
        title: suffix(post.title),
        description: post.summary,
        canonical: url(path),
        jsonLd: graph(organization, {
          '@type': 'BlogPosting',
          headline: post.title,
          description: post.summary,
          datePublished: post.date,
          author,
          publisher: { '@id': `${SITE_URL}/#firm` },
          mainEntityOfPage: url(path),
          ...(post.image ? { image: `${SITE_URL}${post.image}` } : {}),
          keywords: post.tags.join(', '),
        }),
      };
    }
  }

  const fixed: Record<string, [string, string]> = {
    '/about': ['About', `${SITE.name} helps small and growing product businesses sell into Southeast Asia, without a legal department.`],
    '/compare': ['Export lawyer options for Southeast Asia compared', 'Going it alone, a local firm in each country, a large international firm, or one trade counsel on fixed fees: when each makes sense for a small exporter entering ASEAN.'],
    '/team': ['Our team', `${SITE.name} is run by its co-founders, ${TEAM.map((p) => p.name).join(', ')}. The person on your first call stays on your file to the end.`],
    '/insights': ['Insights', 'Plain-English guides to ASEAN trade rules for small exporters.'],
    '/privacy': ['Privacy policy', `How ${SITE.name} handles personal data.`],
    '/terms': ['Terms of use', `Terms of use for the ${SITE.name} website.`],
    '/disclaimer': ['Disclaimer', `Legal disclaimer for the ${SITE.name} website.`],
  };
  if (fixed[path]) return plain(fixed[path][0], fixed[path][1], path);

  return { title: suffix(SITE.descriptor), description: SITE.description, canonical: url(path), jsonLd: graph(organization) };
}

/** Public paths written to static HTML at build time and listed in sitemap.xml. */
export function prerenderPaths(): string[] {
  return [
    '/',
    '/services',
    ...SERVICES.map((s) => `/services/${SERVICE_DETAILS[s.id].slug}`),
    '/markets',
    ...MARKETS.map((m) => `/markets/${m.code.toLowerCase()}`),
    '/about',
    '/compare',
    '/team',
    '/blog',
    ...BLOG_POSTS.map((p) => `/blog/${p.slug}`),
    '/insights',
    '/privacy',
    '/terms',
    '/disclaimer',
  ];
}

/** Applies meta to the live document (client-side navigation). */
export function applyPageMeta(pathname: string) {
  const meta = getPageMeta(pathname);
  document.title = meta.title;
  const set = (selector: string, attr: string, value: string) => {
    const el = document.head.querySelector(selector);
    if (el) el.setAttribute(attr, value);
  };
  set('meta[name="description"]', 'content', meta.description);
  set('link[rel="canonical"]', 'href', meta.canonical);
  set('meta[property="og:title"]', 'content', meta.title);
  set('meta[property="og:url"]', 'content', meta.canonical);
  set('meta[property="og:description"]', 'content', meta.description);
}

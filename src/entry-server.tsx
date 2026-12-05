/**
 * Build-time render of the public pages (see scripts/prerender.mjs).
 * Crawlers and AI assistants that don't run JavaScript get the page's real text; the browser app then takes over.
 */
import { renderToString } from 'react-dom/server';
import { StaticRouter } from 'react-router-dom/server';
import { AppProviders, AppRoutes } from './App';

export { getPageMeta, prerenderPaths, SITE_URL } from './lib/seo';
export { BLOG_POSTS } from './lib/blog';

export function render(url: string): string {
  return renderToString(
    <AppProviders>
      <StaticRouter location={url}>
        <AppRoutes />
      </StaticRouter>
    </AppProviders>,
  );
}

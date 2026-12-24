import type { APIRoute } from 'astro';
import { DOCS_FLAT, MARKETING_PAGES, SITE, normalizePath } from '../data/site';

const STATIC_ROUTES = [
  '/',
  '/download/',
  '/features/',
  '/themes/',
  '/roadmap/',
  '/releases/',
  '/sponsor/',
  '/press/',
  '/privacy/',
  '/code-signing/',
  '/security/',
];

export const GET: APIRoute = () => {
  const routes = new Set<string>([...STATIC_ROUTES, ...MARKETING_PAGES.map((p) => p.href), ...DOCS_FLAT.map((d) => d.href)]);
  routes.add('/docs/');
  const lastmod = '2026-12-24';
  const urls = [...routes]
    .map((r) => normalizePath(r))
    .sort((a, b) => (a === '/' ? -1 : b === '/' ? 1 : a.localeCompare(b)))
    .map((path) => {
      const priority = path === '/' ? '1.0' : path.startsWith('/docs/') ? '0.75' : path === '/download/' || path === '/themes/' ? '0.9' : '0.65';
      return `  <url>\n    <loc>${SITE.url}${path}</loc>\n    <lastmod>${lastmod}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>${priority}</priority>\n  </url>`;
    })
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};

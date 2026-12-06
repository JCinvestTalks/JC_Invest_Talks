import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';

interface SitemapEntry {
  loc: string;
  lastmod?: string;
  changefreq: 'daily' | 'weekly' | 'monthly';
  priority: string;
}

function escapeXml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

export const GET: APIRoute = async () => {
  const site = (import.meta.env.SITE_URL || 'https://jc-invest-talks-eight.vercel.app').replace(/\/$/, '');
  const today = new Date().toISOString().slice(0, 10);

  const staticRoutes: Array<{ path: string; changefreq: 'daily' | 'weekly' | 'monthly'; priority: string }> = [
    { path: '/', changefreq: 'daily', priority: '1.0' },
    { path: '/about', changefreq: 'monthly', priority: '0.8' },
    { path: '/articles', changefreq: 'daily', priority: '0.9' },
    { path: '/briefs', changefreq: 'daily', priority: '0.9' },
    { path: '/privacy', changefreq: 'monthly', priority: '0.4' },
    { path: '/guide', changefreq: 'monthly', priority: '0.7' },
    { path: '/zh-cn/', changefreq: 'daily', priority: '0.9' },
    { path: '/zh-cn/about', changefreq: 'monthly', priority: '0.7' },
    { path: '/zh-cn/articles', changefreq: 'daily', priority: '0.8' },
    { path: '/zh-cn/briefs', changefreq: 'daily', priority: '0.8' },
    { path: '/zh-cn/privacy', changefreq: 'monthly', priority: '0.4' },
    { path: '/en/', changefreq: 'daily', priority: '0.9' },
    { path: '/en/about', changefreq: 'monthly', priority: '0.7' },
    { path: '/en/articles', changefreq: 'daily', priority: '0.8' },
    { path: '/en/briefs', changefreq: 'daily', priority: '0.8' },
    { path: '/en/privacy', changefreq: 'monthly', priority: '0.4' },
  ];

  const entries: SitemapEntry[] = staticRoutes.map((r) => ({
    loc: `${site}${r.path}`,
    lastmod: today,
    changefreq: r.changefreq,
    priority: r.priority,
  }));

  const [articles, articlesZhCn, articlesEn, briefs, briefsZhCn, briefsEn] = await Promise.all([
    getCollection('articles'),
    getCollection('articlesZhCn'),
    getCollection('articlesEn'),
    getCollection('briefs'),
    getCollection('briefsZhCn'),
    getCollection('briefsEn'),
  ]);

  for (const a of articles) {
    entries.push({ loc: `${site}/articles/${a.id}`, lastmod: a.data.date, changefreq: 'weekly', priority: '0.8' });
  }
  for (const a of articlesZhCn) {
    entries.push({ loc: `${site}/zh-cn/articles/${a.id}`, lastmod: a.data.date, changefreq: 'weekly', priority: '0.7' });
  }
  for (const a of articlesEn) {
    entries.push({ loc: `${site}/en/articles/${a.id}`, lastmod: a.data.date, changefreq: 'weekly', priority: '0.7' });
  }
  for (const b of briefs) {
    entries.push({ loc: `${site}/briefs/${b.id}`, lastmod: b.data.date, changefreq: 'daily', priority: '0.8' });
  }
  for (const b of briefsZhCn) {
    entries.push({ loc: `${site}/zh-cn/briefs/${b.id}`, lastmod: b.data.date, changefreq: 'daily', priority: '0.7' });
  }
  for (const b of briefsEn) {
    entries.push({ loc: `${site}/en/briefs/${b.id}`, lastmod: b.data.date, changefreq: 'daily', priority: '0.7' });
  }

  const urlNodes = entries
    .map((e) => {
      const lastmodTag = e.lastmod ? `\n    <lastmod>${escapeXml(e.lastmod)}</lastmod>` : '';
      return `  <url>\n    <loc>${escapeXml(e.loc)}</loc>${lastmodTag}\n    <changefreq>${e.changefreq}</changefreq>\n    <priority>${e.priority}</priority>\n  </url>`;
    })
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urlNodes}\n</urlset>\n`;

  return new Response(xml, {
    headers: {
      'Content-Type': 'application/xml; charset=utf-8',
    },
  });
};

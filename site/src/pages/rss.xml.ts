import type { APIRoute } from 'astro';
import { RELEASES, SITE } from '../data/site';

function esc(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

export const GET: APIRoute = () => {
  const items = RELEASES.map((release) => {
    const body = release.sections
      .map((s) => `## ${s.title}\n\n${s.items.map((i) => `- ${i.replace(/<[^>]+>/g, '')}`).join('\n')}`)
      .join('\n\n');
    const link = `${SITE.url}/releases/#v${release.version.replace(/\./g, '-')}`;
    const pubDate = release.version === '1.0.2' ? 'Fri, 25 Dec 2026 21:00:00 +0000' : release.version === '1.0.1' ? 'Fri, 25 Dec 2026 18:00:00 +0000' : release.version === '1.0.0' ? 'Fri, 25 Dec 2026 12:00:00 +0000' : 'Thu, 24 Dec 2026 16:41:16 +0000';
    return `    <item>\n      <title>${esc(`Bloodtty ${release.version} — ${release.label}`)}</title>\n      <link>${link}</link>\n      <guid isPermaLink="false">bloodtty-${release.tag}</guid>\n      <pubDate>${pubDate}</pubDate>\n      <description>${esc(release.summary)}</description>\n      <content:encoded><![CDATA[<p>${esc(release.summary)}</p><pre>${esc(body)}</pre>]]></content:encoded>\n    </item>`;
  }).join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Bloodtty Releases</title>
    <link>${SITE.url}/releases/</link>
    <atom:link href="${SITE.url}/rss.xml" rel="self" type="application/rss+xml" />
    <description>Release notes and changelog for Bloodtty, a fast native GPU terminal for macOS and Linux written in Blood.</description>
    <language>en-us</language>
    <lastBuildDate>Fri, 25 Dec 2026 18:00:00 +0000</lastBuildDate>
    <image>
      <url>${SITE.url}/og.png</url>
      <title>Bloodtty Releases</title>
      <link>${SITE.url}/releases/</link>
    </image>
${items}
  </channel>
</rss>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
};

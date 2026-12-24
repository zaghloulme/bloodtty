import type { APIRoute } from 'astro';
import optionsData from '../data/options.json';
import actionsData from '../data/actions.json';
import themesData from '../data/themes.json';
import { DOCS_FLAT, MARKETING_PAGES, normalizePath } from '../data/site';
import { plainText } from '../lib/markdown';

type Entry = { t: string; u: string; k: string; d: string };

export const GET: APIRoute = () => {
  const entries: Entry[] = [];

  // Marketing pages
  for (const page of MARKETING_PAGES) {
    entries.push({ t: page.title, u: page.href, k: 'Page', d: page.description });
  }

  // Documentation guides
  for (const doc of DOCS_FLAT) {
    entries.push({ t: doc.title, u: doc.href, k: 'Doc', d: doc.description });
  }

  // Config options
  for (const opt of optionsData as any[]) {
    entries.push({
      t: opt.key,
      u: `/docs/config/reference/#option-${opt.key}`,
      k: 'Option',
      d: `${opt.groupLabel} — ${plainText(opt.doc, 140)}`,
    });
  }

  // Actions
  for (const action of actionsData as any[]) {
    entries.push({
      t: action.key,
      u: `/docs/config/keybindings/#action-${action.key}`,
      k: 'Action',
      d: `${action.group} — ${plainText(action.doc, 130)}`,
    });
  }

  // Themes
  for (const theme of themesData as any[]) {
    entries.push({
      t: theme.name,
      u: `/themes/#theme-${theme.slug}`,
      k: 'Theme',
      d: `${theme.dark ? 'Dark' : 'Light'} built-in palette · background ${theme.bg} · foreground ${theme.fg}`,
    });
  }

  return new Response(JSON.stringify(entries), {
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
    },
  });
};

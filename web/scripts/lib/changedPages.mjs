import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { routesOf } from './checkedPages.mjs';

const IMPORT = /(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+|@import\s+(?:url\(\s*)?)["']([^"']+)["']/g;
const TYPE_ONLY = /\b(?:import|export)\s+type\b[^;]*?\bfrom\s*["'][^"']+["']/g;
const SITE_WIDE = ['next.config.mjs', 'package.json', 'package-lock.json'];
const ENDINGS = ['', '.ts', '.tsx', '.mjs', '.js', '.json', '/index.ts', '/index.tsx'];

export function imports(source) {
  return [...source.replace(TYPE_ONLY, '').matchAll(IMPORT)].map(([, name]) => name);
}

function locate(root, from, name) {
  const base = name.startsWith('@/') ? join(root, name.slice(2)) : name.startsWith('.') ? resolve(dirname(from), name) : null;
  if (!base) return null;
  return ENDINGS.map((ending) => base + ending).find((file) => existsSync(file) && statSync(file).isFile()) ?? null;
}

function filesUnder(folder) {
  return readdirSync(folder, { recursive: true }).map((name) => join(folder, name));
}

function shellOf(root, page) {
  const found = [];
  for (let folder = dirname(page); folder.startsWith(join(root, 'app')); folder = dirname(folder)) {
    for (const name of ['layout.tsx', 'template.tsx']) {
      if (existsSync(join(folder, name))) found.push(join(folder, name));
    }
  }
  return found;
}

function reach(root, starts, direct) {
  const seen = new Set(starts);
  const queue = [...starts];
  while (queue.length) {
    const file = queue.pop();
    if (!direct.has(file)) {
      const source = /\.(tsx?|mjs|js|css)$/.test(file) ? readFileSync(file, 'utf8') : '';
      direct.set(file, imports(source).map((name) => locate(root, file, name)).filter(Boolean));
    }
    for (const next of direct.get(file)) {
      if (!seen.has(next)) {
        seen.add(next);
        queue.push(next);
      }
    }
  }
  return seen;
}

function dataRoutes(root, page) {
  const folder = dirname(page);
  return folder === join(root, 'app') ? [] : filesUnder(folder).filter((file) => file.endsWith(`${sep}route.ts`));
}

export function changedPages(root, changed) {
  const files = new Set(changed.map((file) => resolve(root, file)));
  const everywhere = SITE_WIDE.map((name) => join(root, name)).filter((file) => files.has(file));
  const direct = new Map();
  const used = new Set(everywhere);
  const routes = [];
  for (const page of filesUnder(join(root, 'app')).filter((file) => file.endsWith(`${sep}page.tsx`)).sort()) {
    const starts = [page, ...shellOf(root, page), ...dataRoutes(root, page)];
    const hits = [...reach(root, starts, direct)].filter((file) => files.has(file));
    hits.forEach((file) => used.add(file));
    if (!hits.length && !everywhere.length) continue;
    const route = `/${relative(join(root, 'app'), dirname(page)).split(sep).join('/')}`;
    routes.push({ route, own: hits.some((file) => dirname(file) === dirname(page)) });
  }
  const unused = [...files].filter((file) => !used.has(file)).map((file) => relative(root, file));
  return { routes, unused };
}

const once = (paths) => [...new Set(paths)];
const deployed = (route, list) => list.filter((entry) => routesOf(entry).includes(route));
const itself = (route) => (route.includes('[') ? [] : [route]);

export function plan(routes, { terms, accessibility }, limit) {
  const wide = routes.length > limit;
  const picked = routes.filter(({ own }) => own || !wide).map(({ route }) => route);
  const scanned = once([...picked.flatMap((route) => [...itself(route), ...deployed(route, accessibility)]), ...(wide ? accessibility : [])]);
  return {
    glossary: once([...picked.flatMap((route) => deployed(route, terms)), ...(wide ? terms : [])]),
    glossaryOnlyReported: picked.filter((route) => !deployed(route, terms).length).flatMap(itself),
    accessibility: scanned,
    left: routes.map(({ route }) => route).filter((route) => !scanned.some((entry) => routesOf(entry).includes(route))),
  };
}

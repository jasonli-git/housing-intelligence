import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { EXAMPLES } from './checkedPages.mjs';

const IMPORT = /(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+|@import\s+(?:url\(\s*)?)["']([^"']+)["']/g;
const TYPE_ONLY = /\b(?:import|export)\s+type\b[^;]*?\bfrom\s*["'][^"']+["']/g;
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

export function routeOf(root, page) {
  const route = relative(join(root, 'app'), dirname(page)).split(sep).join('/');
  return `/${route}`;
}

export function changedPages(root, changed) {
  const files = new Set(changed.map((file) => resolve(root, file)));
  const direct = new Map();
  const used = new Set();
  const own = [];
  const affected = [];
  for (const page of filesUnder(join(root, 'app')).filter((file) => file.endsWith(`${sep}page.tsx`)).sort()) {
    const hits = [...reach(root, [page, ...shellOf(root, page)], direct)].filter((file) => files.has(file));
    if (!hits.length) continue;
    hits.forEach((file) => used.add(file));
    const route = routeOf(root, page);
    const paths = EXAMPLES[route] ?? [route];
    affected.push(...paths);
    if (hits.some((file) => dirname(file) === dirname(page))) own.push(...paths);
  }
  const unused = [...files].filter((file) => !used.has(file)).map((file) => relative(root, file));
  return { affected, own, unused };
}

export function pagesToCheck({ affected, own }, deployed, limit) {
  return affected.length <= limit ? affected : [...new Set([...own, ...deployed])];
}

export function plan(found, { terms, accessibility }, limit) {
  const glossary = pagesToCheck(found, terms, limit);
  const scanned = pagesToCheck(found, accessibility, limit);
  return {
    glossary: glossary.filter((path) => terms.includes(path)),
    glossaryOnlyReported: glossary.filter((path) => !terms.includes(path)),
    accessibility: scanned,
    left: found.affected.filter((path) => !glossary.includes(path) && !scanned.includes(path)),
  };
}

import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import { mkdir, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const origin = process.env.A11Y_ORIGIN ?? 'http://localhost:3000';
const output = process.env.A11Y_OUTPUT ?? '/tmp/hip-accessibility.json';
const paths = (process.env.A11Y_PATHS ?? '/,/states/new-jersey,/nj/atlantic-county,/nj/absecon,/nj/absecon/full,/nj/zip-07001,/afford?income=120000,/tax,/freshness,/changes,/stories,/stories/pricier-towns,/stories/the-starbucks-index').split(',');
const widths = (process.env.A11Y_WIDTHS ?? '1440,390').split(',').map(Number);
const themes = (process.env.A11Y_THEMES ?? 'light,dark').split(',');
const workers = Number(process.env.A11Y_WORKERS ?? 4);
const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const nodesOf = (nodes) => nodes.map(({ target, failureSummary }) => ({ target, failureSummary }));

async function visit(page, path) {
  const response = await page.goto(`${origin}${path}`, { waitUntil: 'networkidle', timeout: 60000 });
  if (!response?.ok()) throw new Error(`HTTP ${response?.status()}`);
  await page.locator('main h1').first().waitFor();
  const heading = await page.locator('main h1').first().textContent();
  if (/no report|not found|unavailable/i.test(heading ?? '')) throw new Error(`Unexpected fallback page: ${heading}`);
  await page.keyboard.press('Tab');
  if (await page.locator('.skip-link').evaluate((node) => node !== document.activeElement)) throw new Error('Skip link is not first in tab order');
  await page.keyboard.press('Enter');
  if (await page.locator('#main-content').evaluate((node) => node !== document.activeElement)) throw new Error('Skip link does not focus main content');
}

async function scan(browser, { width, theme, path }) {
  const context = await browser.newContext({ viewport: { width, height: 1000 }, colorScheme: theme, reducedMotion: 'reduce' });
  const page = await context.newPage();
  const errors = [];
  const entries = [];
  page.on('pageerror', (error) => errors.push(error.message));
  try {
    await visit(page, path);
    for (const state of ['default', 'expanded']) {
      if (state === 'expanded') {
        await page.locator('main details').evaluateAll((nodes) => nodes.forEach((node) => { node.open = true; }));
        await page.locator('main').evaluate((node) => node.scrollIntoView());
      }
      const found = await new AxeBuilder({ page }).withTags(tags).analyze();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      entries.push({
        path, width, theme, state, errors, overflow,
        violations: found.violations.map(({ id, impact, description, helpUrl, nodes }) => ({ id, impact, description, helpUrl, nodes: nodesOf(nodes) })),
        incomplete: found.incomplete.map(({ id, nodes }) => ({ id, nodes: nodesOf(nodes) })),
      });
      const summary = found.violations.map((v) => `${v.id}(${v.nodes.length})`).join(', ') || 'no axe violations';
      console.log(`${width} ${theme} ${path} ${state}: ${summary}${overflow ? ' OVERFLOW' : ''}`);
    }
  } catch (error) {
    entries.push({ path, width, theme, state: 'error', errors: [...errors, String(error)], violations: [], incomplete: [], overflow: false });
    console.error(`${width} ${theme} ${path}: ${error}`);
  }
  await context.close();
  return entries;
}

const jobs = widths.flatMap((width) => themes.flatMap((theme) => paths.map((path) => ({ width, theme, path }))));
const scanned = jobs.map(() => []);
const browser = await chromium.launch();
try {
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(workers, jobs.length) }, async () => {
    while (next < jobs.length) {
      const index = next++;
      scanned[index] = await scan(browser, jobs[index]);
    }
  }));
} finally {
  await browser.close();
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, JSON.stringify(scanned.flat(), null, 2));
}
const failed = scanned.some((entries) => !entries.length || entries.some((entry) => entry.errors.length || entry.violations.length || entry.overflow));
if (failed) process.exitCode = 1;

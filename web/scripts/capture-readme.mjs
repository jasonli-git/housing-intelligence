// README screenshots and the stories' covers from the build about to ship (#175,
// #393): `make deploy` runs this against dist/site served locally and writes the images
// into dist/artifacts/screenshots/, which the same deploy uploads beside the data. The
// README links to them there, so they are never committed and always show the deployed
// site — refreshed by every deploy, the Friday one included.
import { existsSync } from 'node:fs';
import { mkdir, readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from 'playwright';
import { captureShareCard } from './story-share.mjs';

const origin = process.env.SCREENSHOT_ORIGIN ?? 'http://localhost:3006';
const outDir = resolve(process.env.SCREENSHOT_DIR ?? '../dist/artifacts/screenshots');

// What the README shows, in its groups: places (both states, each kind of place page), every
// tool in the bar, the visual stories (the library and one story), and the four pages about
// the data (COHORT in SourcesCohort.tsx). Kept in step with the bar's links (Masthead.tsx):
// three of them went unpictured from 2026-10-12 to 2026-10-22, and Pennsylvania, ZIPs, a
// story and the data pages until 2026-12-14. `phone: false` skips the phone capture for a
// page the README pictures only on a desktop.
const PAGES = [
  { name: 'home', path: '/' },
  { name: 'new-jersey', path: '/states/new-jersey' },
  { name: 'pennsylvania', path: '/states/pennsylvania', phone: false },
  { name: 'county', path: '/nj/mercer-county' },
  { name: 'town', path: '/nj/princeton/full' },
  { name: 'pa-town', path: '/pa/pittsburgh', phone: false },
  { name: 'zip', path: '/nj/zip-08540', phone: false },
  { name: 'budget-explorer', path: '/atlas?level=municipality&measure=sr1a_median_sale_price&view=latest&budget=1&income=110000' },
  { name: 'buyers-guide', path: '/nj/princeton' },
  { name: 'tax-lookup', path: '/tax' },
  { name: 'atlas', path: '/atlas' },
  { name: 'compare', path: '/compare?places=224,394,85' },
  { name: 'visual-stories', path: '/stories' },
  { name: 'story', path: '/stories/the-wawa-line', phone: false },
  { name: 'data', path: '/data', phone: false },
  { name: 'sources', path: '/sources', phone: false },
  { name: 'freshness', path: '/freshness', phone: false },
  { name: 'changes', path: '/changes', phone: false },
];
const VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 1000, scale: 1 },
  { name: 'mobile', width: 390, height: 844, scale: 2 },
];

// The home page's showcase of the visual stories: each story as a reader first sees it,
// light and dark, as JPEGs into screenshots/stories/. The list is read from lib/stories.ts,
// not the /stories index: place pages show covers for stories the index leaves out, and
// those went unpictured until 2026-11-02. A new story is pictured without touching this file.
const SHOT = { width: 1440, height: 900, scale: 1 };
const INDEX = { width: 1800, height: 1600, aspect: 0.5625, columns: 10 };
const only = process.env.SCREENSHOT_ONLY;

const storySource = await readFile(new URL('../lib/stories.ts', import.meta.url), 'utf8');
// SCREENSHOT_STORIES=slug,slug narrows a local run to a few stories.
const storyFilter = process.env.SCREENSHOT_STORIES?.split(',');
// A story's file name is its address after /stories/, a Pennsylvania version's
// "/pennsylvania" joined by a hyphen (storySlug in lib/storyLibrary.ts, Milestone 70).
const slugOf = (href) => href.replace(/^\/stories\//, '').replace('/', '-');
const storyHrefs = [...new Set([...storySource.matchAll(/href: ?"(\/stories\/[a-z0-9-]+(?:\/pennsylvania)?)"/g)].map((match) => match[1]))]
  .filter((href) => !storyFilter || storyFilter.includes(slugOf(href)));
if (!storyHrefs.length) throw new Error('lib/stories.ts: no stories found');
// The /stories index's featured cover is a second shot of that story: its chart area alone,
// with a margin, so the cover shows the figure rather than the page's title and lede.
const librarySource = await readFile(new URL('../lib/storyLibrary.ts', import.meta.url), 'utf8');
const featured = librarySource.match(/FEATURED_STORY = "([a-z0-9-]+)"/)?.[1];
if (!featured) throw new Error('lib/storyLibrary.ts: no FEATURED_STORY');

await mkdir(resolve(outDir, 'stories'), { recursive: true });
const browser = await chromium.launch();
try {
  // The home page's tool cards, and the tool covers captured for them, were removed in
  // Milestone 67; the README captures below picture each tool's own page.
  if (only !== 'readme') {
    for (const scheme of ['light', 'dark']) {
      const context = await browser.newContext({ viewport: { width: SHOT.width, height: SHOT.height }, deviceScaleFactor: SHOT.scale, colorScheme: scheme, reducedMotion: 'reduce', locale: 'en-US' });
      const page = await context.newPage();
      for (const href of storyHrefs) {
        const response = await page.goto(origin + href, { waitUntil: 'networkidle', timeout: 90_000 });
        if (!response?.ok()) throw new Error(`${href}: ${response?.status() ?? 'no response'}`);
        await page.evaluate(() => document.fonts.ready);
        await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}' });
        const slug = slugOf(href);
        // A card's thumbnail starts at the story's title, not the bar above it, and spans the
        // page's full content width, so the card shows it whole at its own 16:10 shape.
        const frame = await page.evaluate(() => {
          const main = document.querySelector('#main-content');
          const title = document.querySelector('h1.page-title');
          if (!main || !title) return null;
          const box = main.getBoundingClientRect(), style = getComputedStyle(main), margin = 20;
          const x = box.left + parseFloat(style.paddingLeft) - margin;
          const width = box.width - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) + margin * 2;
          return { x, y: title.getBoundingClientRect().top + scrollY - margin * 1.5, width, height: width * 10 / 16 };
        });
        if (!frame) throw new Error(`${href}: no title to start its thumbnail at`);
        await page.screenshot({ path: resolve(outDir, 'stories', `${slug}-${scheme}.jpg`), type: 'jpeg', quality: 80, fullPage: true, clip: frame });
        console.log(`screenshot: stories/${slug}-${scheme}`);
        if (slug === featured) {
          const box = await page.locator('[data-story-shot]').boundingBox();
          if (!box) throw new Error(`${href}: no [data-story-shot]`);
          const pad = 24;
          await page.screenshot({ path: resolve(outDir, 'stories', `${slug}-chart-${scheme}.jpg`), type: 'jpeg', quality: 80, fullPage: true, clip: { x: box.x - pad, y: box.y - pad, width: box.width + pad * 2, height: box.height + pad * 2 } });
          console.log(`screenshot: stories/${slug}-chart-${scheme}`);
        }
        if (scheme === 'light') {
          if (await captureShareCard(browser, page, { slug, outDir })) console.log(`screenshot: share/${slug} and share/${slug}-4x5`);
          // A story newly without a chart needs adding to NO_SHARE_CARD in lib/meta.ts, or
          // its link preview points at an image that was never drawn.
          else console.warn(`no share card: ${slug} shows no chart until a reader picks something (list it in NO_SHARE_CARD)`);
        }
      }
      // Then the stories page itself, for the home page. Its cards show the pictures just
      // taken, which are not uploaded yet, so those requests are answered from disk.
      // The other theme's pictures are in the markup too, hidden, and may not be taken
      // yet on this pass: a missing one is answered 404 rather than ending the run.
      await page.route('**/screenshots/stories/*', async (route) => {
        const file = resolve(outDir, 'stories', route.request().url().split('/').pop());
        await route.fulfill(existsSync(file) ? { path: file } : { status: 404 });
      });
      await page.setViewportSize({ width: INDEX.width, height: INDEX.height });
      await page.goto(origin + '/stories', { waitUntil: 'networkidle', timeout: 90_000 });
      await page.getByRole('button', { name: /^See all \d+ stories/ }).click();
      await page.evaluate(async () => {
        await document.fonts.ready;
        // Lazy pictures below the fold would otherwise be blank in the shot.
        await Promise.all([...document.images].map((img) => { img.loading = 'eager'; return img.decode().catch(() => {}); }));
      });
      await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}' });
      // Ten across on a wide page (seven held 28; 37 need ten for four rows), pictures and titles only, so one picture holds
      // every story; the page itself keeps each story's line of explanation.
      await page.addStyleTag({ content: `.stories-page{max-width:none!important}.library-grid{grid-template-columns:repeat(${INDEX.columns},minmax(0,1fr))!important}.library-card p,.library-cover-open{display:none!important}` });
      // The cards, not the page's head: the home page gives the section its own heading.
      const grid = await page.locator('.library-grid').boundingBox();
      if (!grid) throw new Error('/stories: no .library-grid');
      await page.screenshot({ path: resolve(outDir, `stories-index-${scheme}.jpg`), type: 'jpeg', quality: 80, fullPage: true, clip: { x: grid.x, y: grid.y, width: grid.width, height: Math.min(grid.height, Math.round(grid.width * INDEX.aspect)) } });
      console.log(`screenshot: stories-index-${scheme}`);
      await context.close();
    }
  }
  for (const viewport of only === 'stories' ? [] : VIEWPORTS) {
    const context = await browser.newContext({
      viewport: { width: viewport.width, height: viewport.height },
      deviceScaleFactor: viewport.scale,
      colorScheme: 'light',
      reducedMotion: 'reduce',
      locale: 'en-US',
    });
    const page = await context.newPage();
    for (const { name, path, phone = true } of PAGES) {
      if (viewport.name === 'mobile' && !phone) continue;
      const response = await page.goto(origin + path, { waitUntil: 'networkidle', timeout: 90_000 });
      if (!response?.ok()) throw new Error(`${path}: ${response?.status() ?? 'no response'}`);
      await page.evaluate(() => document.fonts.ready);
      await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}' });
      const file = resolve(outDir, `${name}-${viewport.name}.png`);
      await page.screenshot({ path: file, animations: 'disabled', scale: viewport.scale > 1 ? 'device' : 'css' });
      console.log(`screenshot: ${name}-${viewport.name}`);
    }
    await context.close();
  }
} finally {
  await browser.close();
}

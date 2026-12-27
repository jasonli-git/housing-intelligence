import { execFileSync, spawn } from 'node:child_process';
import { rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { A11Y_PATHS, TERMS_PAGES } from './lib/checkedPages.mjs';
import { changedPages, plan } from './lib/changedPages.mjs';

const web = resolve(import.meta.dirname, '..');
const repo = resolve(web, '..');
const base = process.env.PAGES_BASE ?? 'origin/main';
const limit = Number(process.env.PAGES_LIMIT ?? 12);
const apiPort = 8031;
const webPort = 3031;
const running = [];

function git(...args) {
  return execFileSync('git', args, { cwd: repo, encoding: 'utf8' }).split('\n').filter(Boolean);
}

function changedFiles() {
  const [start] = git('merge-base', base, 'HEAD');
  const files = [...git('diff', '--name-only', start), ...git('ls-files', '--others', '--exclude-standard')];
  return [...new Set(files)]
    .filter((file) => file.startsWith('web/') && !file.startsWith('web/scripts/') && !/\.(test\.tsx?|md)$/.test(file))
    .map((file) => file.slice('web/'.length));
}

function start(name, command, args, cwd, env = {}) {
  const child = spawn(command, args, { cwd, env: { ...process.env, ...env }, detached: true, stdio: ['ignore', 'pipe', 'pipe'] });
  const server = { name, child, log: '', ended: false };
  for (const stream of [child.stdout, child.stderr]) {
    stream.on('data', (chunk) => { server.log = (server.log + chunk).slice(-4000); });
  }
  child.on('error', (error) => { server.log += String(error); server.ended = true; });
  child.on('exit', () => { server.ended = true; });
  running.push(server);
  return server;
}

function stopAll() {
  for (const { child, ended } of running.splice(0)) {
    if (ended || !child.pid) continue;
    try { process.kill(-child.pid, 'SIGTERM'); } catch (error) { if (error.code !== 'ESRCH') throw error; }
  }
}

async function ready(server, url) {
  for (const deadline = Date.now() + 60_000; Date.now() < deadline;) {
    if (server.ended) break;
    const answer = await fetch(url).catch(() => null);
    if (answer?.ok) return;
    await new Promise((done) => setTimeout(done, 300));
  }
  if (server.log.includes('Another next dev server is already running')) {
    const address = server.log.match(/already running[\s\S]*?(http:\/\/localhost:\d+)/)?.[1] ?? 'its address';
    throw new Error(`a development server for this checkout is already running. Leave it, and run: PAGES_ORIGIN=${address} make check-pages`);
  }
  throw new Error(`the ${server.name} did not start:\n${server.log}`);
}

function check(script, env) {
  return new Promise((done) => {
    const child = spawn(process.execPath, [join('scripts', script)], { cwd: web, env: { ...process.env, ...env }, stdio: ['ignore', 'inherit', 'inherit'] });
    child.on('exit', (code) => done({ script, code: code ?? 1 }));
  });
}

async function serve() {
  if (process.env.PAGES_ORIGIN) return process.env.PAGES_ORIGIN;
  const api = `http://localhost:${apiPort}`;
  const origin = `http://localhost:${webPort}`;
  const apiServer = start('API', 'uv', ['run', 'uvicorn', 'hip.api.main:app', '--port', String(apiPort)], repo);
  await ready(apiServer, `${api}/health`);
  const site = start('site', 'npx', ['next', 'dev', '-p', String(webPort)], web, { NEXT_PUBLIC_API_URL: api, NEXT_PUBLIC_ARTIFACT_URL: api });
  await ready(site, `${origin}/terms`);
  rmSync(join(web, '.next/dev/cache/fetch-cache'), { recursive: true, force: true });
  return origin;
}

async function main() {
  const found = changedPages(web, changedFiles());
  if (found.unused.length) console.log(`No page imports: ${found.unused.join(', ')}`);
  if (!found.affected.length) {
    console.log(`check-pages: no page changed since ${base}`);
    return 0;
  }
  const { glossary, glossaryOnlyReported, accessibility, left } = plan(found, { terms: TERMS_PAGES, accessibility: A11Y_PATHS }, limit);
  const pages = [...new Set([...glossary, ...glossaryOnlyReported, ...accessibility])];
  console.log(`Checking ${pages.length} page(s): ${pages.join(' ')}`);
  if (left.length) console.log(`Not checked, ${left.length} more affected page(s), over the limit of ${limit} (PAGES_LIMIT): ${left.join(' ')}`);

  const origin = await serve();
  for (const path of pages) {
    const answer = await fetch(origin + path);
    if (!answer.ok) throw new Error(`${path} answered ${answer.status}`);
    await answer.arrayBuffer();
  }
  const report = join(tmpdir(), 'hip-changed-pages.json');
  const terms = (list) => check('check-terms.mjs', { TERMS_ORIGIN: origin, TERMS_PAGES: list.join(',') });
  if (glossaryOnlyReported.length) {
    console.log('Glossary, reported only: a deploy does not check these pages for it');
    await terms(glossaryOnlyReported);
  }
  const results = [];
  if (glossary.length) results.push(await terms(glossary));
  results.push(await check('check-accessibility.mjs', { A11Y_ORIGIN: origin, A11Y_PATHS: accessibility.join(','), A11Y_OUTPUT: report }));
  const failed = results.filter(({ code }) => code !== 0).map(({ script }) => script);
  if (failed.length) console.error(`check-pages failed: ${failed.join(', ')}. Accessibility details: ${report}`);
  else console.log(`check-pages: ${pages.length} page(s) passed`);
  return failed.length ? 1 : 0;
}

for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => { stopAll(); process.exit(130); });
try {
  process.exitCode = await main();
} catch (error) {
  console.error(`check-pages: ${error.message}`);
  process.exitCode = 1;
} finally {
  stopAll();
}

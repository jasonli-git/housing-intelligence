import { readFile } from 'node:fs/promises';
import { navigate } from './lib/navigate.mjs';
import { movedTo } from '../worker/oldDomain.mjs';

const SITE = ['/', '/nj/princeton', '/pa/pittsburgh/', '/states/pennsylvania', '/stories', '/afford?income=90000&place=2', '/regions/1', '/sitemap.xml'];
const DATA = ['/manifest.json', '/status.json', '/screenshots/home-desktop.png'];

const config = JSON.parse(await readFile(new URL('../../config/old-domain-worker.json', import.meta.url), 'utf8'));
const { HOSTS, STATUS } = config.vars;
const targetsOnly = process.argv.includes('--targets');
const problems = [];

async function ask(address) {
  try {
    return await navigate(address);
  } catch (error) {
    return { status: error.message, location: null };
  }
}

async function check(old) {
  const target = movedTo(old, HOSTS);
  const there = await ask(target);
  const sameHost = there.location && new URL(there.location, target).host === new URL(target).host;
  if (there.status !== 200 && !([301, 307, 308].includes(there.status) && sameHost)) {
    problems.push(`${target} answered ${there.status}${there.location ? ` to ${there.location}` : ''}, expected the page`);
  }
  if (targetsOnly) return;
  const here = await ask(old);
  if (here.status !== STATUS || here.location !== target) {
    problems.push(`${old} answered ${here.status}${here.location ? ` to ${here.location}` : ''}, expected ${STATUS} to ${target}`);
  }
}

const hosts = config.routes.map(({ pattern }) => pattern.replace('/*', ''));
const addresses = hosts.flatMap((host) => (host.startsWith('housing-data.') ? DATA : SITE).map((path) => `https://${host}${path}`));
await Promise.all(addresses.map(check));
problems.forEach((problem) => console.error(problem));
if (problems.length) process.exit(1);
console.log(targetsOnly ? `The new addresses answer: ${addresses.length} checked` : `Old addresses redirect: ${addresses.length} checked`);

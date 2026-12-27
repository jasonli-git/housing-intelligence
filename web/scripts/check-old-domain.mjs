import { readFile } from 'node:fs/promises';
import { navigate } from './lib/navigate.mjs';
import { movedTo } from '../worker/oldDomain.mjs';

const SITE = ['/', '/nj/princeton', '/pa/pittsburgh/', '/states/pennsylvania', '/stories', '/afford?income=90000&place=2', '/regions/1', '/sitemap.xml'];
const DATA = ['/manifest.json', '/status.json', '/screenshots/home-desktop.png'];

const config = JSON.parse(await readFile(new URL('../../config/old-domain-worker.json', import.meta.url), 'utf8'));
const { HOSTS, STATUS } = config.vars;
const [site, data] = ['housing.jasonli.app', 'housing-data.jasonli.app'];
const samples = (host) => (host === data ? DATA : SITE).map((path) => `https://${host}${path}`);
const phase = process.argv[2];

async function ask(address) {
  try {
    return await navigate(address);
  } catch (error) {
    return { status: error.message, location: null, text: '' };
  }
}

const said = ({ status, location }) => `answered ${status}${location ? ` to ${location}` : ''}`;

async function targetProblem(old) {
  const target = movedTo(old, HOSTS);
  const there = await ask(target);
  const sameHost = there.location && new URL(there.location, target).host === new URL(target).host;
  if (there.status === 200 || ([301, 307, 308].includes(there.status) && sameHost)) return null;
  return `${target} ${said(there)}, expected the page`;
}

async function buildProblem() {
  const { text } = await ask(`https://${HOSTS[site]}/`);
  if (text.includes(`rel="canonical" href="https://${HOSTS[site]}`)) return null;
  return `https://${HOSTS[site]}/ does not name itself as the canonical address: deploy the address change first`;
}

async function corsProblem() {
  const origin = `https://${HOSTS[site]}`;
  const address = `https://${HOSTS[data]}/manifest.json`;
  const allowed = await fetch(address, { headers: { Origin: origin, 'User-Agent': 'Mozilla/5.0' }, signal: AbortSignal.timeout(20_000) })
    .then((response) => response.headers.get('access-control-allow-origin'), () => null);
  return allowed === origin ? null : `${address} does not let ${origin} read it: run make r2-cors`;
}

async function redirectProblem(old) {
  const target = movedTo(old, HOSTS);
  const here = await ask(old);
  return here.status === STATUS && here.location === target ? null : `${old} ${said(here)}, expected ${STATUS} to ${target}`;
}

const found = async (checks) => (await Promise.all(checks)).filter(Boolean);
const targets = () => found([...Object.keys(HOSTS).flatMap(samples).map(targetProblem), buildProblem(), corsProblem()]);
const redirects = () => found(config.routes.map(({ pattern }) => pattern.replace('/*', '')).flatMap(samples).map(redirectProblem));

let problems = await (phase === '--targets' ? targets() : redirects());
for (let tries = 0; phase === '--wait' && problems.length && tries < 8; tries += 1) {
  await new Promise((done) => setTimeout(done, 15_000));
  problems = await redirects();
}
problems.forEach((problem) => console.error(problem));
if (problems.length && phase === '--wait') console.error('The redirect Worker IS deployed. To undo it: docs/RUNBOOK.md, "The old domain\'s redirects".');
if (problems.length) process.exit(1);
console.log(phase === '--targets' ? 'The new addresses are ready' : 'The old addresses redirect');

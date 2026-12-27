import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,readFile,writeFile,rm} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fixedRoutes,publishedPlaces,legacyManifest,validateManifest,inventory} from './lib/publication.mjs';
import {navigate} from './lib/navigate.mjs';
import {createLegacyRedirect,createHandler} from '../worker/legacy.mjs';
import oldDomain,{movedTo} from '../worker/oldDomain.mjs';

test('fixed routes reject wildcards, external and unsafe targets',()=>{
 for(const [from,to] of [['/regions/*','/'],['/regions/1','https://evil.test'],['/regions/1','//evil/path'],['/regions/1','/../x'],['/regions/01','/'],['/other','/']])assert.throws(()=>fixedRoutes({[from]:to}));
 assert.deepEqual(fixedRoutes({'/regions/1':'/states/new-jersey'}),[{from:'/regions/1',to:'/states/new-jersey'}]);
 // A retired story's address (Milestone 71), but only one story deep.
 assert.deepEqual(fixedRoutes({'/stories/how-data-gets-rewritten':'/changes'}),[{from:'/stories/how-data-gets-rewritten',to:'/changes'}]);
 for(const from of ['/stories','/stories/a/b','/stories/*'])assert.throws(()=>fixedRoutes({[from]:'/'}));
});
test('only sitemap places; every old page, and both old report addresses to the place (a NJ town to /full); fixed routes cannot shadow a place',()=>{
 const registry={2:{state:'nj',slug:'town',level:'municipality'},3:{state:'nj',slug:'zip-07030',level:'zip'},4:{state:'nj',slug:'gone',level:'zip'}};
 const places=publishedPlaces(registry,'<loc>https://test.example/nj/town</loc><loc>https://test.example/nj/zip-07030</loc>');
 assert.equal(places.length,2);
 assert.deepEqual(legacyManifest(places,[{from:'/regions/1',to:'/'}]).map(e=>`${e.from} ${e.to}`),
  ['/nj/town/report /nj/town/full','/nj/zip-07030/report /nj/zip-07030','/regions/1 /','/regions/2 /nj/town','/regions/2/report /nj/town/full','/regions/3 /nj/zip-07030','/regions/3/report /nj/zip-07030']);
 assert.throws(()=>legacyManifest(places,[{from:'/regions/2',to:'/'}]),/shadows/);
});
test('validation needs every target and refuses files that would shadow the Worker',async()=>{
 const root=await mkdtemp(path.join(tmpdir(),'hip-publication-test-'));
 try {
  await mkdir(path.join(root,'nj'),{recursive:true});await writeFile(path.join(root,'nj/town.html'),'canonical');
  const entries=[{from:'/regions/2',to:'/nj/town'}];await validateManifest(root,entries);
  for(const name of ['_redirects','regions.html']) {
   await writeFile(path.join(root,name),'');await assert.rejects(validateManifest(root,entries),/shadow/);await rm(path.join(root,name));
  }
  await mkdir(path.join(root,'regions'));await assert.rejects(validateManifest(root,entries),/shadow/);await rm(path.join(root,'regions'),{recursive:true});
  await rm(path.join(root,'nj/town.html'));await assert.rejects(validateManifest(root,entries),/Missing redirect target/);
 }finally{await rm(root,{recursive:true,force:true});}
});
test('runtime exact allowlist preserves queries; unknown and artifact paths pass through',async()=>{
 const redirect=createLegacyRedirect([{from:'/regions/2',to:'/nj/town'},{from:'/regions/2/report',to:'/nj/town/report'}]);
 for(const method of ['GET','HEAD']) {
  const response=redirect(new Request('https://housing.test/regions/2/report?x=1&x=2',{method}));
  assert.equal(response.status,301);assert.equal(response.headers.get('Location'),'https://housing.test/nj/town/report?x=1&x=2');assert.equal(await response.text(),'');
 }
 for(const suffix of ['/3','/02','/2/metrics.json','/2/','/2/report/extra'])assert.equal(redirect(new Request(`https://housing.test/regions${suffix}`)),null);
 assert.equal(redirect(new Request('https://housing.test/regions/2',{method:'POST'})).status,405);
});
test('the Worker hands everything it does not redirect to the static assets',async()=>{
 const worker=createHandler([{from:'/regions/2',to:'/nj/town'}]);
 const env={ASSETS:{fetch:request=>new Response(`asset ${new URL(request.url).pathname}`,{status:404})}};
 assert.equal((await worker.fetch(new Request('https://housing.test/regions/2'),env)).status,301);
 const passed=await worker.fetch(new Request('https://housing.test/regions/999'),env);
 assert.equal(passed.status,404);assert.equal(await passed.text(),'asset /regions/999');
});
test('per-place attribution excludes adjacent slugs and includes nested report payloads',()=>{
 const report=inventory([{path:'nj/town.html',bytes:10},{path:'nj/town.txt',bytes:2},{path:'nj/town/report.html',bytes:20},{path:'nj/township.html',bytes:50}],[{id:'2',route:'/nj/town',level:'municipality'}]);
 assert.equal(report.byPlace[0].files,3);assert.equal(report.files,4);assert.equal(report.headroom.files,99996);
});
test('navigate really sends a navigation and follows no redirect',async()=>{
 const server=createServer((request,response)=>{response.writeHead(301,{location:'/there','x-mode':request.headers['sec-fetch-mode']});response.end('moved');});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 try {
  const seen=[];server.on('request',request=>seen.push(request.headers['sec-fetch-mode']));
  const answer=await navigate(`http://127.0.0.1:${server.address().port}/here`);
  assert.deepEqual([answer.status,answer.location,answer.text,seen],[301,'/there','moved',['navigate']]);
 } finally {server.closeAllConnections();server.close();}
});
test('the Worker runs first on every old address, or readers get the 404 page (#454, #600)',async()=>{
 const config=await readFile(new URL('../../wrangler.jsonc',import.meta.url),'utf8');
 const first=JSON.parse(config.match(/^\s*"run_worker_first":\s*(\[[^\]]*\])/m)[1]);
 const covered=address=>first.some(rule=>new RegExp(`^${rule.replaceAll('*','.*')}$`).test(address));
 const fixed=JSON.parse(await readFile(new URL('../lib/legacyFixedRoutes.json',import.meta.url),'utf8'));
 for(const address of ['/regions/2','/nj/princeton/report',...Object.keys(fixed)])assert.ok(covered(address),`${address} never reaches the Worker`);
 for(const page of ['/','/guide','/stories/heat','/nj/princeton','/changes'])assert.ok(!covered(page),`${page} would be billed as a Worker request`);
});
const oldDomainConfig=JSON.parse(await readFile(new URL('../../config/old-domain-worker.json',import.meta.url),'utf8'));
test('an old address keeps its path and query on the new domain, over https',()=>{
 const {HOSTS}=oldDomainConfig.vars;
 for(const [from,to] of [
  ['http://housing.jasonli.app/','https://housingintelligence.app/'],
  ['https://housing.jasonli.app/nj/princeton?a=1&a=%20b','https://housingintelligence.app/nj/princeton?a=1&a=%20b'],
  ['https://housing.jasonli.app//evil.test/x','https://housingintelligence.app//evil.test/x'],
  ['https://housing-data.jasonli.app/regions/2/packet/5y.json','https://data.housingintelligence.app/regions/2/packet/5y.json'],
 ])assert.equal(movedTo(from,HOSTS),to);
 for(const other of ['https://jasonli.app/','https://constructor/'])assert.equal(movedTo(other,HOSTS),null);
});
test('the old domain answers with the configured status, and only on hosts it knows',()=>{
 const env=oldDomainConfig.vars;
 const moved=oldDomain.fetch(new Request('https://housing.jasonli.app/tax?q=1'),env);
 assert.deepEqual([moved.status,moved.headers.get('Location')],[env.STATUS,'https://housingintelligence.app/tax?q=1']);
 assert.equal(oldDomain.fetch(new Request('https://jasonli.app/'),env).status,404);
});
test('every route of the old-domain Worker is a whole host it has a new address for, and the site still holds the old one',async()=>{
 const site=await readFile(new URL('../../wrangler.jsonc',import.meta.url),'utf8');
 assert.match(site,/^[^/]*"pattern": "housing\.jasonli\.app", "custom_domain": true/m);
 assert.ok([301,302].includes(oldDomainConfig.vars.STATUS));
 for(const {pattern,zone_name} of oldDomainConfig.routes) {
  const [host,rest]=pattern.split('/');
  assert.equal(rest,'*');assert.equal(zone_name,'jasonli.app');assert.ok(oldDomainConfig.vars.HOSTS[host],host);
 }
});
test('the site is one address everywhere, and the old one keeps its place in front of the redirects (#601, #602)',async()=>{
 const read=file=>readFile(new URL(`../../${file}`,import.meta.url),'utf8');
 const site=(await read('web/lib/site.ts')).match(/SITE_URL = "https:\/\/([^"]+)"/)[1];
 const data=(await read('web/next.config.mjs')).match(/PUBLISHED_ARTIFACTS = "https:\/\/([^"]+)"/)[1];
 const {HOSTS}=oldDomainConfig.vars;
 assert.deepEqual(HOSTS,{'housing.jasonli.app':site,'housing-data.jasonli.app':data});
 const domains=[...(await read('wrangler.jsonc')).matchAll(/"pattern": "([^"]+)", "custom_domain": true/g)].map(m=>m[1]);
 assert.deepEqual(domains,[site,'housing.jasonli.app']);
 assert.deepEqual(JSON.parse(await read('config/r2-cors.json')).rules[0].allowed.origins,domains.map(host=>`https://${host}`));
 const makefile=await read('Makefile');
 assert.match(makefile,new RegExp(`^SITE_URL +\\?= https://${site}$`,'m'));assert.match(makefile,new RegExp(`^ARTIFACT_URL +\\?= https://${data}$`,'m'));
 assert.ok((await read('scripts/scheduled_refresh.py')).includes(`"https://${data}"`));
 assert.ok((await read('src/hip/packets/download.py')).includes(`SITE = "https://${site}"`));
});

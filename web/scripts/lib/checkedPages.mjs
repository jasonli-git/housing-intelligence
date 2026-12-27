export const TERMS_PAGES = [
  '/', '/states/new-jersey', '/nj/mercer-county', '/nj/princeton', '/nj/princeton/full', '/nj/zip-08540',
  '/afford', '/guide', '/tax', '/atlas', '/freshness', '/changes', '/sources',
];

export const A11Y_PATHS = [
  '/', '/states/new-jersey', '/nj/atlantic-county', '/nj/absecon', '/nj/absecon/full', '/nj/zip-07001',
  '/afford?income=120000', '/tax', '/freshness', '/changes', '/stories', '/stories/pricier-towns',
  '/stories/the-starbucks-index',
];

const REDIRECTS = { '/afford': '/atlas' };

export function routesOf(entry) {
  const [path] = entry.split('?');
  const place = path.match(/^\/(?:nj|pa)\/[^/]+(\/full)?$/);
  if (place) return [`/[state]/[place]${place[1] ?? ''}`];
  return REDIRECTS[path] ? [path, REDIRECTS[path]] : [path];
}

export function movedTo(address, hosts) {
  const url = new URL(address);
  const host = Object.hasOwn(hosts, url.hostname) && hosts[url.hostname];
  if (!host) return null;
  return `https://${host}${url.pathname}${url.search}`;
}

export default {
  fetch(request, env) {
    const target = movedTo(request.url, env.HOSTS);
    if (!target) return new Response('Not found', { status: 404 });
    return new Response(null, { status: env.STATUS, headers: { Location: target } });
  },
};

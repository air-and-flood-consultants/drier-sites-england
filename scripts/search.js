// The search, as in src/drier_sites/tool.py. tests/test_page.py checks that both give the same sites.
// A site: [lat, lon, homes, hectares, permitted, share high, share medium, council number, address, permission date, zone 3, zone 2, surface high, medium, low, reference]
const LEVELS = ['low', 'medium', 'high'];
const level = (s, limit) => s[5] > limit ? 2 : s[5] + s[6] > limit ? 1 : 0;
function kmBetween(lat, lon, s) {
  const r = Math.PI / 180, x = (s[1] - lon) * r * Math.cos((s[0] + lat) / 2 * r);
  return 6371 * Math.hypot(x, (s[0] - lat) * r);
}
// where: {lat, lon, km} or {council}; homes needed; own risk 2 (high) or 1 (medium)
function search(sites, where, homes, own, limit) {
  const good = [], same = [], out = [], small = [];
  sites.forEach((s, i) => {
    const km = where.lat === undefined ? null : kmBetween(where.lat, where.lon, s);
    if (km === null ? s[7] !== where.council : km > where.km) return;
    const l = level(s, limit), why = [];
    if (l > own) why.push(`mapped flood risk is ${LEVELS[l]}, above the proposal's`);
    const little = s[2] > 0 && s[2] < homes;
    if (little) why.push(`the register gives ${s[2]} homes, fewer than ${homes}`);
    if (l < own && little) small.push(i);
    (why.length ? out : l === own ? same : good).push({ i, km, level: l, why: why.join('; ') });
  });
  good.sort((a, b) => a.level - b.level || (a.km === null ? sites[b.i][2] - sites[a.i][2] : a.km - b.km));
  same.sort((a, b) => (own === 2 ? 0 : sites[a.i][6] - sites[b.i][6]) + sites[a.i][5] - sites[b.i][5]);
  return { good, same, out, small };
}
if (typeof module !== 'undefined') module.exports = { search, level };

// One lost request should not cost anybody the street, and neither should one that breaks off half way. Ask again, twice, a little later each time.
const wait = ms => new Promise(f => setTimeout(f, ms));
export async function again(ask, times = 2) { for (let n = 0; ; n++) try { return await ask(); } catch (e) { if (n >= times) throw e; await wait(500 * (n + 1)); } }
export const get = url => again(async () => { const r = await fetch(url); if (!r.ok) throw new Error(`${r.status} ${url}`); return new Response(await r.arrayBuffer(), { headers: r.headers }); });

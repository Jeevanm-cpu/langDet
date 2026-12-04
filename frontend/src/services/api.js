const cache = new Map()
async function req(path, opt) {
  const r = await fetch('/api' + path, opt)
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(typeof j.detail === 'string' ? j.detail : j.detail?.[0]?.msg || 'Request failed')
  return j
}
export const api = {
  detect: async (text, mode) => {
    const k = mode + '|' + text
    if (cache.has(k)) return cache.get(k)
    const r = await req('/detect', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text, mode})})
    cache.set(k, r); return r
  },
  stats: () => req('/statistics'), history: () => req('/history'), model: () => req('/model-info'), languages: () => req('/languages'),
}

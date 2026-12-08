// Calls the app's whitelisted methods as the signed-in person (same session as ERPNext).
const BASE = '/api/method/wombshine_ops.api.'

function plain(text) {
  return String(text || '')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<[^>]+>/g, '')
    .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#39;/g, "'").replace(/&quot;/g, '"')
    .trim()
}

function serverMessage(data) {
  if (data && data._server_messages) {
    try {
      return JSON.parse(data._server_messages)
        .map((m) => { try { return JSON.parse(m).message } catch { return m } })
        .map(plain).join('\n')
    } catch { /* fall through */ }
  }
  if (data && data.exception) return plain(String(data.exception).replace(/^[\w.]+(Error|Exception): /, ''))
  return null
}

export async function call(method, params = {}, { post = false } = {}) {
  let url = BASE + method
  const init = { credentials: 'same-origin', headers: { Accept: 'application/json' } }
  if (post) {
    init.method = 'POST'
    init.headers['Content-Type'] = 'application/json'
    init.headers['X-Frappe-CSRF-Token'] = window.csrf_token
    init.body = JSON.stringify(params)
  } else {
    const q = new URLSearchParams()
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null) q.set(k, typeof v === 'object' ? JSON.stringify(v) : v)
    if ([...q].length) url += '?' + q
  }
  const res = await fetch(url, init)
  const data = await res.json().catch(() => ({}))
  if (res.status === 401 || res.status === 403 && /login|session/i.test(JSON.stringify(data))) {
    window.location.href = '/login?redirect-to=' + encodeURIComponent(window.location.pathname)
    throw new Error('Please sign in again.')
  }
  if (!res.ok || data.exc_type) throw new Error(serverMessage(data) || `Something went wrong (${res.status}). Try again, or open ERPNext.`)
  return data.message
}

export const get = (method, params) => call(method, params)
export const post = (method, params) => call(method, params, { post: true })

export const boot = window.ops_boot && typeof window.ops_boot === 'object' ? window.ops_boot : { user: {}, links: { desk: '/desk', handbook: '/handbook' } }

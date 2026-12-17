/**
 * 运行时子路径与嵌入模式辅助工具。
 * - 直接访问 aistudio-api (:8080) 时，挂载基路径为 ""。
 * - 通过 Egg Relay 网关 (/upstream/*) 反向代理访问时，挂载基路径为 "/upstream"。
 */

declare global {
  interface Window {
    __AISTUDIO_BASE__?: string
  }
}

const EMBED_SESSION_KEY = 'asp_embed_mode'

export function getMountBase(): string {
  if (typeof window === 'undefined') return ''
  const injected = (window.__AISTUDIO_BASE__ || '').trim().replace(/\/+$/, '')
  if (injected) return injected
  const p = window.location.pathname || ''
  if (p === '/upstream' || p.startsWith('/upstream/')) {
    return '/upstream'
  }
  return ''
}

export function withBase(path: string): string {
  if (!path) return path
  if (/^https?:\/\//i.test(path)) return path
  const base = getMountBase()
  if (!base) return path
  if (path === base || path.startsWith(`${base}/`)) return path
  return base + (path.startsWith('/') ? path : `/${path}`)
}

export function stripBase(path: string): string {
  const base = getMountBase()
  if (!base || !path) return path
  if (path === base) return '/'
  if (path.startsWith(`${base}/`)) {
    return path.slice(base.length) || '/'
  }
  return path
}

export function markEmbeddedFromQuery(embedParam?: unknown): void {
  if (typeof window === 'undefined') return
  if (embedParam === '1' || embedParam === 'true') {
    try {
      sessionStorage.setItem(EMBED_SESSION_KEY, '1')
    } catch {
      // ignore storage failure
    }
  } else if (embedParam === '0' || embedParam === 'false') {
    try {
      sessionStorage.removeItem(EMBED_SESSION_KEY)
    } catch {
      // ignore storage failure
    }
  }
}

export function isEmbeddedMode(): boolean {
  if (typeof window === 'undefined') return false
  try {
    const qs = new URLSearchParams(window.location.search)
    const q = qs.get('embed')
    if (q === '1' || q === 'true') {
      sessionStorage.setItem(EMBED_SESSION_KEY, '1')
      return true
    }
    if (q === '0' || q === 'false') {
      sessionStorage.removeItem(EMBED_SESSION_KEY)
      return false
    }
    if (sessionStorage.getItem(EMBED_SESSION_KEY) === '1') {
      return true
    }
  } catch {
    // ignore storage/url errors
  }
  return window.self !== window.top && getMountBase() === '/upstream'
}

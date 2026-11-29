// All phones share one sandbox: poll /api/sync every second and refetch when its version moves.
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { get, post } from './api'
import type { Meta, Sync } from './types'

interface Live {
  sync: Sync | null
  meta: Meta | null
  tick: number
  refresh: () => Promise<void>
}

const LiveContext = createContext<Live>({ sync: null, meta: null, tick: 0, refresh: async () => {} })

export function LiveProvider({ children }: { children: ReactNode }) {
  const [sync, setSync] = useState<Sync | null>(null)
  const [meta, setMeta] = useState<Meta | null>(null)
  const [tick, setTick] = useState(0)
  const version = useRef(0)

  const refresh = useCallback(async () => {
    const next = await get<Sync>(`/sync?since=${version.current}`)
    if (next.version !== version.current) {
      version.current = next.version
      setSync(next)
      setTick((t) => t + 1)
    }
  }, [])

  useEffect(() => {
    let stop = false
    let timer = 0
    const loop = async () => {
      if (!document.hidden) await refresh().catch(() => {})
      if (!stop) timer = window.setTimeout(loop, 1000)
    }
    // /meta first, so the sandbox cookie exists before the poll starts.
    get<Meta>('/meta').then(setMeta).catch(() => {}).finally(loop)
    return () => {
      stop = true
      window.clearTimeout(timer)
    }
  }, [refresh])

  return <LiveContext.Provider value={{ sync, meta, tick, refresh }}>{children}</LiveContext.Provider>
}

export const useLive = () => useContext(LiveContext)

/** GET a resource and keep it fresh. Pass null to wait. */
export function useData<T>(path: string | null) {
  const { tick, refresh } = useLive()
  const [state, setState] = useState<{ path: string | null; data: T | null; error: string | null }>(
    { path: null, data: null, error: null })

  useEffect(() => {
    if (!path) return
    let stale = false
    get<T>(path)
      .then((data) => !stale && setState({ path, data, error: null }))
      .catch((e: Error) => !stale && setState((s) => ({ path, data: s.path === path ? s.data : null, error: e.message })))
    return () => {
      stale = true
    }
  }, [path, tick])

  const current = state.path === path
  return { data: current ? state.data : null, error: current ? state.error : null, refresh }
}

/** Run a write, surface its error, then refresh at once. */
export function useAction() {
  const { refresh } = useLive()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const running = useRef(false)

  const act = useCallback(async <T,>(path: string, body?: unknown): Promise<T | null> => {
    if (running.current) return null
    running.current = true
    setBusy(true)
    setError(null)
    try {
      const result = await post<T>(path, body)
      await refresh()
      return result
    } catch (e) {
      setError((e as Error).message)
      return null
    } finally {
      running.current = false
      setBusy(false)
    }
  }, [refresh])

  return { act, busy, error }
}

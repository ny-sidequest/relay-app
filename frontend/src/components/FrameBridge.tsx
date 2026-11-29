// Inside a demo-stage phone: obey the stage's navigation messages.
import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

export default function FrameBridge() {
  const navigate = useNavigate()
  useEffect(() => {
    const on = (e: MessageEvent) => {
      const to = e.data?.relayNavigate
      if (e.origin === window.location.origin && e.source === window.parent && typeof to === 'string' && to.startsWith('/')) {
        if (window.location.pathname + window.location.search !== to) navigate(to, { replace: true })
      }
    }
    window.addEventListener('message', on)
    window.parent.postMessage({ relayReady: true }, window.location.origin)
    return () => window.removeEventListener('message', on)
  }, [navigate])
  return null
}

import { useLive } from '../lib/live'

export default function ModeBadge() {
  const { meta } = useLive()
  if (!meta) return null
  return <span className="mode-badge">{meta.ai_mode ? 'AI mode' : 'Demo mode · no keys needed'}</span>
}

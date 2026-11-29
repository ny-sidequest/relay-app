import { useCallback, useEffect, useRef } from 'react'
import { useLive } from './live'
import { embedded, speak, stopSpeaking, type Lang } from './speech'

/**
 * Returns a `say` function, and reads `auto` aloud whenever it changes after the first screen.
 * Demo-stage phones stay quiet so three of them don't talk over each other.
 */
export function useSpeak(auto?: string, lang: Lang = 'hi-IN') {
  const { meta } = useLive()
  const sarvam = meta?.tts === 'sarvam'
  const say = useCallback((text: string, l: Lang = lang) => speak(text, l, sarvam), [lang, sarvam])
  const last = useRef<string | undefined>(undefined)
  useEffect(() => {
    if (!auto || auto === last.current) return
    last.current = auto
    if (!embedded && (navigator as any).userActivation?.hasBeenActive) say(auto)
  }, [auto, say])
  useEffect(() => stopSpeaking, [])
  return say
}

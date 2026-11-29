// Browser speech: Web Speech API for listening and talking. Chrome is the target.
import { useCallback, useEffect, useRef, useState } from 'react'

export type Lang = 'hi-IN' | 'en-IN'

const Recognition: any = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
export const canListen = Boolean(Recognition)
const SILENCE_MS = 2500

const ERRORS: Record<string, string> = {
  'not-allowed': 'Microphone is blocked. Use the sample answer or type.',
  'service-not-allowed': 'Microphone is blocked. Use the sample answer or type.',
  'audio-capture': 'No microphone found. Use the sample answer or type.',
  network: 'Speech service unreachable. Use the sample answer or type.',
  'no-speech': 'Did not hear anything. Tap and try again.',
}

export function useRecognizer(lang: Lang, onDone: (text: string) => void) {
  const [listening, setListening] = useState(false)
  const [heard, setHeard] = useState('')
  const [error, setError] = useState<string | null>(null)
  const rec = useRef<any>(null)
  const done = useRef(onDone)
  done.current = onDone

  useEffect(() => () => {
    if (rec.current) {
      rec.current.onend = null
      rec.current.abort()
    }
  }, [])

  const toggle = useCallback(() => {
    if (!Recognition) {
      setError('This browser cannot listen. Use the sample answer or type.')
      return
    }
    if (rec.current) {
      rec.current.stop()
      return
    }
    window.speechSynthesis?.cancel()
    const r = new Recognition()
    let text = ''
    let silence = 0
    r.lang = lang
    r.continuous = true
    r.interimResults = true
    r.onresult = (event: any) => {
      text = Array.from(event.results as ArrayLike<any>).map((x) => x[0].transcript).join(' ').trim()
      setHeard(text)
      window.clearTimeout(silence)
      silence = window.setTimeout(() => r.stop(), SILENCE_MS)
    }
    r.onerror = (e: any) => setError(ERRORS[e.error] ?? 'Could not listen. Use the sample answer or type.')
    r.onend = () => {
      window.clearTimeout(silence)
      rec.current = null
      setListening(false)
      setHeard('')
      if (text) done.current(text)
    }
    rec.current = r
    setError(null)
    setListening(true)
    r.start()
  }, [lang])

  return { listening, heard, error, toggle }
}

let audio: HTMLAudioElement | null = null

export function stopSpeaking() {
  window.speechSynthesis?.cancel()
  audio?.pause()
  audio = null
}

function browserSpeak(text: string, lang: Lang, onEnd?: () => void) {
  const synth = window.speechSynthesis
  if (!synth) return onEnd?.()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = lang
  utterance.voice = synth.getVoices().find((v) => v.lang.replace('_', '-') === lang) ?? null
  utterance.rate = 0.95
  utterance.onend = utterance.onerror = () => onEnd?.()
  synth.speak(utterance)
}

/** Read text aloud. With `sarvam`, try the server voice first and fall back to the browser. */
export async function speak(text: string, lang: Lang = 'hi-IN', sarvam = false, onEnd?: () => void) {
  stopSpeaking()
  if (sarvam) {
    try {
      const res = await fetch('/api/tts', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, lang }),
      })
      if (!res.ok) throw new Error('tts failed')
      audio = new Audio(URL.createObjectURL(await res.blob()))
      audio.onended = () => onEnd?.()
      await audio.play()
      return
    } catch {
      /* fall through to the browser voice */
    }
  }
  browserSpeak(text, lang, onEnd)
}

export const embedded = window.self !== window.top

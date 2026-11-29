// Every voice step offers three ways in: speak, "Use sample answer", or type.
import { useState, type FormEvent } from 'react'
import { stopSpeaking, useRecognizer, type Lang } from '../lib/speech'
import { Mic } from './Icons'

interface Props {
  lang: Lang
  sample: string
  onSubmit: (text: string) => void
  busy?: boolean
  theme: 'teacher' | 'student' | 'parent'
  size?: 'big' | 'compact'
  micLabel?: string
  title?: string
  hint?: string
}

export default function VoiceInput({ lang, sample, onSubmit, busy, theme, size = 'big', micLabel = 'Speak your answer', title, hint }: Props) {
  const [typed, setTyped] = useState('')
  const send = (text: string) => {
    stopSpeaking()
    if (text.trim() && !busy) onSubmit(text.trim())
  }
  const mic = useRecognizer(lang, send)
  const submit = (e: FormEvent) => {
    e.preventDefault()
    send(typed)
    setTyped('')
  }

  return (
    <div className={`voice voice-${theme} voice-${size}`}>
      <button type="button" className={`voice-mic${mic.listening ? ' listening' : ''}`} onClick={mic.toggle} disabled={busy}
        aria-label={mic.listening ? 'Stop listening' : micLabel} aria-pressed={mic.listening}>
        <Mic size={size === 'big' ? 48 : 22} stroke={2.1} fill={theme === 'student' ? '#FFFFFF' : 'none'} />
      </button>
      <div className="voice-status" aria-live="polite">
        {mic.listening ? mic.heard || 'Listening… tap to stop' : busy ? 'Relay is thinking…' : title}
      </div>
      {hint && !mic.listening && <div className="voice-hint">{hint}</div>}
      {mic.error && <div className="voice-error" role="alert">{mic.error}</div>}
      {sample && (
        <button type="button" className="voice-sample" onClick={() => send(sample)} disabled={busy}>Use sample answer</button>
      )}
      <form className="voice-type" onSubmit={submit}>
        <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="or type here" aria-label="Type your answer" maxLength={500} />
        <button type="submit" disabled={busy || !typed.trim()}>Send</button>
      </form>
    </div>
  )
}

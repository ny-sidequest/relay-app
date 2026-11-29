// Voice notes only. Text is hidden unless a judge asks to see it.
import { useEffect, useRef, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { Mic, Pause, Play } from '../components/Icons'
import { ErrorLine, Loading } from '../components/States'
import VoiceInput from '../components/VoiceInput'
import { timeOf } from '../lib/demo'
import { useAction, useData, useLive } from '../lib/live'
import { speak, stopSpeaking } from '../lib/speech'
import type { Notice } from '../lib/types'

interface Thread {
  guardian: { name: string; relation: string }
  child: string
  messages: Notice[]
}

const LABELS: Record<string, string> = {
  hw_heads_up: 'Homework news', nudge: 'Reminder', day_summary: 'Daily report', question: 'Your question', answer: 'Relay answers',
}
const seconds = (text: string) => Math.max(3, Math.round(text.split(/\s+/).length / 2.3))
const length = (n: number) => `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`

export default function Parent() {
  const { id = '' } = useParams()
  const [params] = useSearchParams()
  const { data, error } = useData<Thread>(`/parent/${id}/thread`)
  const { meta } = useLive()
  const { act, busy, error: actionError } = useAction()
  const [showText, setShowText] = useState(params.get('text') === '1')
  const [playing, setPlaying] = useState<number | null>(null)
  const [asking, setAsking] = useState(false)
  const chat = useRef<HTMLElement>(null)
  const count = data?.messages.length ?? 0
  useEffect(() => {
    if (chat.current) chat.current.scrollTop = chat.current.scrollHeight
  }, [count])
  useEffect(() => stopSpeaking, [])
  if (!data) return <Loading error={error} />

  const play = (note: Notice) => {
    if (playing === note.id) {
      stopSpeaking()
      return setPlaying(null)
    }
    setPlaying(note.id)
    speak(note.text, 'hi-IN', meta?.tts === 'sarvam', () => setPlaying((p) => (p === note.id ? null : p)))
    if (!note.played_at) act(`/notification/${note.id}/played`)
  }

  return (
    <div className="screen wa">
      <header className="wa-head">
        <span className="wa-avatar" aria-hidden="true">R</span>
        <span className="wa-title"><b>Relay · {data.child} ki padhai</b><span>{data.guardian.relation} · {data.guardian.name}</span></span>
        <button className="wa-toggle" aria-pressed={showText} onClick={() => setShowText(!showText)}>
          {showText ? 'HIDE TEXT' : 'SHOW TEXT'}
        </button>
      </header>
      <main className="wa-chat" ref={chat}>
        <div className="wa-day">AAJ · MONDAY</div>
        {count === 0 && <div className="wa-day">Relay tabhi bolta hai jab homework ki khabar ho.</div>}
        {data.messages.map((m) => (
          <div key={m.id} className={`wa-msg${m.kind === 'question' ? ' out' : ''}`}>
            <div className="wa-note">
              <button className="wa-play" onClick={() => play(m)}
                aria-label={`${playing === m.id ? 'Stop' : 'Play'} voice note: ${LABELS[m.kind]}, ${timeOf(m.created_at)}`}>
                {playing === m.id ? <Pause /> : <Play />}
              </button>
              <span className={`wa-wave${playing === m.id ? ' on' : ''}`} />
              <span className="wa-len">{length(seconds(m.text))}</span>
            </div>
            {showText && <div className="wa-text" lang="hi-Latn">{m.text}</div>}
            <div className="wa-time">{m.created_at.startsWith('2026-12-01') ? 'Tue · ' : ''}{timeOf(m.created_at)}{m.played_at ? ' · heard' : ''}</div>
          </div>
        ))}
      </main>
      <footer className="wa-foot">
        <ErrorLine error={actionError} />
        {asking && (
          <VoiceInput theme="parent" size="compact" lang="hi-IN" micLabel="Record a voice question" busy={busy}
            sample={`Aaj ${data.child} ne homework kiya?`}
            onSubmit={async (text) => { if (await act(`/parent/${id}/ask`, { text })) setAsking(false) }} />
        )}
        <div className="wa-ask-row">
          <button className="wa-ask-label" onClick={() => setAsking(!asking)} aria-expanded={asking}>
            {asking ? 'Band karein' : 'Kuch poochna ho toh bol ke poochiye'}
          </button>
          {!asking && <button className="wa-ask-mic" onClick={() => setAsking(true)} aria-label="Record a voice reply"><Mic size={24} /></button>}
        </div>
      </footer>
    </div>
  )
}

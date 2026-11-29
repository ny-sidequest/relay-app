import { useEffect, useRef } from 'react'
import { Speaker } from '../../components/Icons'
import { ErrorLine } from '../../components/States'
import VoiceInput from '../../components/VoiceInput'
import { useAction } from '../../lib/live'
import type { Session } from '../../lib/types'
import { useSpeak } from '../../lib/useSpeak'
import { PauseButton } from './shared'

const MARKS = { yes: ['✓', '#2BB673', 'knows'], half: ['~', '#FFC93C', 'knows a bit'], no: ['?', '#FF6B5B', 'not yet'] } as const

export default function Call({ session, studentId }: { session: Session; studentId: string }) {
  const call = session.call!
  const { act, busy, error } = useAction()
  const ack = call.turns.at(-1)?.ack
  const line = [ack, call.prompt.text].filter(Boolean).join(' ')
  const say = useSpeak(line)
  const chat = useRef<HTMLElement>(null)
  useEffect(() => {
    // Keep the newest question in view without scrolling the page around the phone.
    const el = chat.current
    if (el && call.turns.length) el.scrollTop = el.scrollHeight
  }, [call.turns.length])
  const answer = (text: string) => act(`/call/${session.day_id}/turn`, { answer: text })

  return (
    <div className="screen s s-blue">
      <header className="s-head">
        <PauseButton dayId={session.day_id} studentId={studentId} />
        <span className="s-tag">SCIENCE · LEG 1 OF 3 · BAAT-CHEET</span>
      </header>
      <main ref={chat} style={{ gap: 14, padding: '6px 20px 20px' }}>
        {call.turns.map((t, i) => (
          <div className="s-exchange" key={i}>
            {i > 0 && call.turns[i - 1].ack && <Bubble>{call.turns[i - 1].ack}</Bubble>}
            <Bubble>{t.prompt}</Bubble>
            <div className="s-said">"{t.answer}"</div>
          </div>
        ))}
        {call.turns.length > 0 && (
          <section className="s-card s-known" aria-label="What you know already">
            <h2>What you know already</h2>
            {call.concepts.map((c) => (
              <div key={c.id}>
                <span style={{ background: MARKS[c.mark][1] }} aria-label={MARKS[c.mark][2]}>{MARKS[c.mark][0]}</span>
                {c.label}
              </div>
            ))}
          </section>
        )}
        {ack && <Bubble>{ack}</Bubble>}
        <Bubble big onSpeak={() => say(call.prompt.text)}>{call.prompt.text}</Bubble>
        <ErrorLine error={error} />
        {call.done ? (
          <button className="s-cta s-bottom" disabled={busy} onClick={() => act(`/session/${session.day_id}/next`)}>
            Leg 2 · Ma'am's homework →
          </button>
        ) : (
          <div className="s-answer">
            {call.prompt.choices && (
              <div className="s-choices">
                {call.prompt.choices.map((c) => <button key={c} disabled={busy} onClick={() => answer(c)}>{c}</button>)}
              </div>
            )}
            <VoiceInput theme="student" size={call.turns.length ? 'compact' : 'big'} lang="hi-IN" sample={call.sample}
              onSubmit={answer} busy={busy} title="Bolo, apne shabdon mein" />
          </div>
        )}
      </main>
    </div>
  )
}

function Bubble({ children, big, onSpeak }: { children: React.ReactNode; big?: boolean; onSpeak?: () => void }) {
  return (
    <div className={`s-bubble${big ? ' big' : ''}`}>
      <span className="s-avatar" aria-hidden="true">R</span>
      <div>
        {children}
        {onSpeak && <button className="s-hear" onClick={onSpeak} aria-label="Hear this"><Speaker /></button>}
      </div>
    </div>
  )
}

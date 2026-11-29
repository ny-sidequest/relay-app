import { Speaker } from '../../components/Icons'
import { ErrorLine } from '../../components/States'
import VoiceInput from '../../components/VoiceInput'
import { useAction } from '../../lib/live'
import type { Session } from '../../lib/types'
import { useSpeak } from '../../lib/useSpeak'
import { PauseButton } from './shared'

const KIND: Record<string, string> = { gap: "TODAY'S GAP", review: 'REVIEW', stretch: 'STRETCH' }

export default function Run({ session, studentId }: { session: Session; studentId: string }) {
  const run = session.run!
  const q = run.question!
  const { act, busy, error } = useAction()
  const last = run.last
  const say = useSpeak(last?.story ?? undefined)
  const answer = (text: string) => act(`/run/${session.day_id}/answer`, { answer: text })

  return (
    <div className="screen s s-grape">
      <header className="s-head col">
        <div className="s-row">
          <PauseButton dayId={session.day_id} studentId={studentId} />
          <h1>Leg 3 · Relay Run</h1>
          <span className="s-count">{run.batons} BATONS</span>
        </div>
        <div className="s-track" aria-label={`Question ${q.number} of up to ${run.max}`}>
          {Array.from({ length: run.max }, (_, i) => <span key={i} className={i < run.asked ? 'done' : i === run.asked ? 'now' : ''} />)}
        </div>
      </header>
      <main style={{ gap: 12, padding: '10px 20px 20px' }}>
        {last && (
          <div className={`s-feedback${last.say_english ? ' hindi' : last.correct ? ' right' : ''}`} role="status">
            <b>{last.say_english ? 'Sahi idea! Ab English mein bolo' : last.correct ? 'Correct! Baton passed.' : 'Not yet. Kahani suno:'}</b>
            {last.say_english && <span>"{last.say_english}"</span>}
            {last.story && (
              <>
                <span>{last.story}</span>
                <button onClick={() => say(last.story!)}><Speaker />Play the story</button>
              </>
            )}
          </div>
        )}
        <div className="s-card s-question">
          <div className="s-row">
            <div className="s-mono">{KIND[q.kind]} · {run.label?.toUpperCase()}</div>
            <div className="s-ladder" aria-label={`Rung ${q.rung} of 4`}>
              {[1, 2, 3, 4].map((r) => <span key={r} className={r <= q.rung ? 'on' : ''} style={{ height: 6 + r * 4 }} />)}
            </div>
          </div>
          <p>{q.q.replace(/\s+A\) .*$/, '')}</p>
          <button className="s-hear" onClick={() => say(q.q, 'en-IN')} aria-label="Hear the question"><Speaker /></button>
        </div>
        {q.options && (
          <div className="s-options">
            {q.options.map((o, i) => (
              <button key={o} disabled={busy} onClick={() => answer(o)}><span>{'ABC'[i]}</span>{o}</button>
            ))}
          </div>
        )}
        <ErrorLine error={error} />
        <div className="s-answer grow">
          <VoiceInput key={q.number} theme="student" size="compact" lang="en-IN" sample={run.sample} busy={busy}
            title="Answer in English" onSubmit={answer} />
        </div>
      </main>
    </div>
  )
}

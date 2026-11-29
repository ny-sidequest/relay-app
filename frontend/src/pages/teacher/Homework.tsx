import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Mic } from '../../components/Icons'
import { ErrorLine, Loading } from '../../components/States'
import VoiceInput from '../../components/VoiceInput'
import { useAction, useData } from '../../lib/live'
import type { HomeworkView, LogView } from '../../lib/types'

export default function Homework() {
  const { id = '', section = '' } = useParams()
  const log = useData<LogView>(`/teacher/${id}/log/${section}`)
  const card = log.data?.card
  const ready = card && card.status === 'confirmed' && log.data?.subject === 'science'
  const view = useData<HomeworkView>(ready ? `/log/${card.id}/suggestions` : null)

  if (!log.data) return <Loading error={log.error} />
  if (!ready) {
    const noClass = card?.status === 'no_class'
    return (
      <div className="screen t">
        <header className="t-head"><Link className="t-back" to={`/teacher/${id}`}>← Today</Link><h1>{section} · Homework</h1></header>
        <main>
          <div className="t-sent">
            <p>{log.data.subject === 'maths' ? 'Maths is log-only in this prototype. No homework step.'
              : noClass ? 'No class today, so children get their Relay Run only. Parents will hear at 4 PM.'
                : 'Confirm the teaching log first. Relay suggests homework only from what you taught.'}</p>
            <Link className="t-btn" to={noClass || log.data.subject === 'maths' ? `/teacher/${id}` : `/teacher/${id}/log/${section}`}>
              {noClass || log.data.subject === 'maths' ? 'Back to today' : 'Go to Step 1'}
            </Link>
          </div>
        </main>
      </div>
    )
  }
  if (!view.data) return <Loading error={view.error} />
  return <Editor view={view.data} teacher={id} />
}

function Editor({ view, teacher }: { view: HomeworkView; teacher: string }) {
  const { act, busy, error } = useAction()
  const [speaking, setSpeaking] = useState(false)
  const picked = view.questions.filter((q) => q.selected).map((q) => q.question_id)
  const own = view.own.map((o) => o.text)
  const save = (question_ids: string[], ownQs: string[], none: boolean, send = false) =>
    act('/homework', { log_id: view.log_id, question_ids, own: ownQs, none, send })
  const toggle = (qid: string) => save(picked.includes(qid) ? picked.filter((x) => x !== qid) : [...picked, qid], own, false)

  if (view.status !== 'draft') {
    return (
      <div className="screen t">
        <Header teacher={teacher} section={view.section} />
        <main>
          <div className="t-sent">
            <div className="stamp huge">SENT · {view.section}</div>
            <h2>Ho gaya, {view.teacher.honorific}</h2>
            <p>At 4 PM, {view.families} parents get a voice note in their language. Each child gets
              {view.status === 'assigned' ? ' this homework plus their own Relay Run' : ' their own Relay Run'} tonight. Report at 8 AM tomorrow.</p>
            <Link className="t-btn" to={`/teacher/${teacher}`}>Back to today</Link>
          </div>
        </main>
      </div>
    )
  }

  const warnings = view.questions.filter((q) => q.selected && q.warning)
  return (
    <div className="screen t">
      <Header teacher={teacher} section={view.section} />
      <main style={{ padding: '12px 20px', gap: 8 }}>
        <div className="t-sub" style={{ fontSize: 14 }}>Book questions on what {view.section} has learned</div>
        {warnings.map((q) => (
          <div className="t-warn" role="alert" key={q.question_id}>
            {q.warning}
            <div>
              <span className="t-mono" style={{ alignSelf: 'center', flex: 1 }}>Q{q.number} is ticked</span>
              <button onClick={() => toggle(q.question_id)} disabled={busy}>Hata do</button>
            </div>
          </div>
        ))}
        {view.questions.map((q) => {
          const on = q.selected && !view.none
          return (
            <button key={q.question_id} className={`t-q${on ? ' on' : ''}`} aria-pressed={on} onClick={() => toggle(q.question_id)}>
              <span className="t-box" aria-hidden="true">{on ? '✓' : ''}</span>
              <span className="t-q-body">
                <span className="t-mono">Q{q.number} · p.{q.page} · {q.section_label}</span>
                <span className="text">{q.text}</span>
                <span className="how">{q.ask_label}</span>
              </span>
            </button>
          )
        })}
        {view.hidden.length > 0 && (
          <div className="t-hidden">Hidden: {view.hidden.map((n) => `Q${n}`).join(', ')} · topics not taught yet</div>
        )}
        {view.own.map((o, i) => (
          <button key={i} className="t-q on" onClick={() => save(picked, own.filter((_, k) => k !== i), view.none)}
            aria-label={`Remove your question: ${o.text}`}>
            <span className="t-box" aria-hidden="true">✓</span>
            <span className="t-q-body"><span className="t-mono">Your question · tap to remove</span><span className="text">"{o.text}"</span></span>
          </button>
        ))}
        <button className="t-own-btn" aria-expanded={speaking} onClick={() => setSpeaking(!speaking)}>
          <Mic />Add your own question by voice
        </button>
        {speaking && (
          <VoiceInput theme="teacher" size="compact" lang="hi-IN" sample={view.sample_own} busy={busy}
            micLabel="Speak your question" hint='Speak a question, or say "Q5 bhi de do".'
            onSubmit={async (text) => { if (await act(`/log/${view.log_id}/homework/voice`, { text })) setSpeaking(false) }} />
        )}
        <button className="t-none" aria-pressed={view.none} onClick={() => save(picked, own, !view.none)}>
          No homework today · Relay Run only
        </button>
        <ErrorLine error={error} />
        <div className="t-card t-send">
          <div className="t-row">
            <span>{view.none || !view.count ? 'No homework · Relay Run only' : `${view.count} questions + Relay Run`}</span>
            <b>~{view.minutes} min</b>
          </div>
          <button className="t-btn" disabled={busy} onClick={() => save(picked, own, view.none, true)}>
            Send to {view.families} families at 4 PM
          </button>
        </div>
      </main>
    </div>
  )
}

function Header({ teacher, section }: { teacher: string; section: string }) {
  return (
    <header className="t-head">
      <div className="t-row">
        <Link className="t-back" to={`/teacher/${teacher}/log/${section}`}>← Log</Link>
        <span className="t-mono">Step 2 of 2</span>
      </div>
      <h1>{section} · Homework for tonight</h1>
      <div className="t-steps"><span className="done" /><span className="now" /></div>
    </header>
  )
}

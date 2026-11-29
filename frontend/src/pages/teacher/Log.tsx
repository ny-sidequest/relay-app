import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ErrorLine, Loading } from '../../components/States'
import VoiceInput from '../../components/VoiceInput'
import { useAction, useData } from '../../lib/live'
import type { LogCard, LogView } from '../../lib/types'

const MODES = [['continues', 'Continues'], ['revision', 'Revision'], ['gap', 'Skipped some']] as const

export default function Log() {
  const { id = '', section = '' } = useParams()
  const { data, error } = useData<LogView>(`/teacher/${id}/log/${section}`)
  const { act, busy, error: actionError } = useAction()
  const [redo, setRedo] = useState(false)
  const [unclear, setUnclear] = useState<string | null>(null)
  if (!data) return <Loading error={error} />
  const subject = data.subject === 'maths' ? 'Maths' : 'Science'
  const card = data.card
  const listening = !card || redo

  const hear = async (transcript: string) => {
    const out = await act<{ understood: boolean; message?: string }>('/log/parse', { teacher_id: id, section, transcript })
    if (!out) return
    setUnclear(out.understood ? null : out.message ?? null)
    if (out.understood) setRedo(false)
  }

  return (
    <div className="screen t">
      <header className="t-head">
        <div className="t-row">
          <Link className="t-back" to={`/teacher/${id}`}>← Today</Link>
          <span className="t-mono">{data.subject === 'maths' ? 'Teaching log only' : 'Step 1 of 2'}</span>
        </div>
        <h1>{section} · {subject} · Teaching log</h1>
        <div className="t-steps"><span className="now" /><span /></div>
      </header>
      <main style={{ gap: 12 }}>
        <div className="t-ask">
          <div className="t-mono">Relay asks</div>
          <p>{data.ask.before}<b>{data.ask.bold}</b>{data.ask.after}</p>
        </div>
        <ErrorLine error={actionError ?? unclear} />
        {listening ? (
          <div className="t-center">
            <VoiceInput theme="teacher" lang="hi-IN" sample={data.sample} onSubmit={hear} busy={busy}
              micLabel="Speak what you taught" title="Tap and speak · Hindi, English, mixed"
              hint="Chapter, pages, what you showed, your examples. 20 seconds is enough." />
            {card && <button className="t-btn light" style={{ marginTop: 12 }} onClick={() => setRedo(false)}>Keep the earlier log</button>}
          </div>
        ) : (
          <Understood card={card} view={data} teacher={id} busy={busy} act={act} onRedo={() => setRedo(true)} />
        )}
      </main>
    </div>
  )
}

interface Props {
  card: LogCard; view: LogView; teacher: string; busy: boolean; onRedo: () => void
  act: ReturnType<typeof useAction>['act']
}

function Understood({ card, view, teacher, busy, act, onRedo }: Props) {
  const navigate = useNavigate()
  const [mode, setMode] = useState<LogCard['continuity'] | null>(null)
  const continuity = mode ?? card.continuity
  const noClass = card.sections.length === 0
  const maths = view.subject === 'maths'
  const next = maths || noClass ? `/teacher/${teacher}` : `/teacher/${teacher}/homework/${view.section}`
  const confirmed = card.status !== 'draft'

  const confirm = async () => {
    if (!confirmed || mode) {
      if (!view.locked && !(await act(`/log/${card.id}/confirm`, { continuity }))) return
    }
    navigate(next)
  }
  const line = continuity === card.continuity ? card.continuity_line
    : continuity === 'revision' ? 'Same part again' : continuity === 'gap' ? 'Something was skipped' : 'Carries on'
  const stamp = continuity === 'gap' ? ' red' : continuity === 'revision' ? ' ochre' : ''

  return (
    <>
      <div className="t-quote">"{card.transcript}"</div>
      <div className="t-card t-panel">
        <div className="t-panel-head">RELAY UNDERSTOOD · CH {card.chapter_number}</div>
        <div className="t-panel-body">
          <div>
            <div className="t-mono">Taught</div>
            {noClass && <div><b>No class today.</b> Relay Run only.</div>}
            {card.sections.map((s) => (
              <div key={s.id}><b>{s.number}</b> {s.title}{s.pages ? ` · ${s.pages}` : ''}</div>
            ))}
          </div>
          {card.activities.length > 0 && (
            <div>
              <div className="t-mono">Shown in class</div>
              {card.activities.map((a) => (
                <div key={a.number}>Activity {a.number} · {a.title.replace(/^Let us \w+( \w+)? \(|\)$/g, '')}{a.type === 'demonstration' ? ' (demo)' : ''}</div>
              ))}
            </div>
          )}
          {card.examples.length > 0 && (
            <div>
              <div className="t-mono">Your example</div>
              {card.examples.map((e) => <div key={e}>"{e[0].toUpperCase() + e.slice(1)}"</div>)}
            </div>
          )}
        </div>
      </div>

      {!noClass && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <div className="t-cont">
            <span className={`stamp${stamp}`}>{continuity === 'gap' ? 'GAP' : continuity.toUpperCase()}</span>
            <span>{line}</span>
          </div>
          <div className="t-chips" role="group" aria-label="Correct the continuity">
            {MODES.map(([key, label]) => (
              <button key={key} aria-pressed={continuity === key} disabled={view.locked} onClick={() => setMode(key)}>{label}</button>
            ))}
          </div>
        </div>
      )}

      <div className="t-actions">
        {!view.locked && <button className="t-btn light" onClick={onRedo}>Change by voice</button>}
        <button className="t-btn grow" disabled={busy} onClick={confirm}>
          {view.locked ? 'See homework' : maths || noClass ? 'Sahi hai ✓ Save' : 'Sahi hai → Homework'}
        </button>
      </div>
    </>
  )
}

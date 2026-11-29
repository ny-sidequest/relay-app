import { Link, useParams } from 'react-router-dom'
import { ErrorLine, Loading } from '../../components/States'
import { useAction, useData } from '../../lib/live'
import type { Report as Data } from '../../lib/types'
import { ClassSwitch, TeacherNav } from './shared'

export default function Report() {
  const { id = '', section = '7B' } = useParams()
  const { data, error } = useData<Data>(`/teacher/${id}/report/${section}`)
  const { act, busy, error: actionError } = useAction()
  if (!data) return <Loading error={error} />

  const colour = (n: number) => (n / data.total >= 0.73 ? '#1D7A55' : n / data.total >= 0.5 ? '#C88A1E' : '#C4452F')
  const next = data.suggestion
  const choose = (choice: 'reteach' | 'move_on') => act(`/log/${data.log_id}/next-step`, { choice })

  return (
    <div className="screen t">
      <header className="t-head">
        <div className="t-row">
          <Link className="t-back" to={`/teacher/${id}`}>← Today</Link>
          <span className="t-mono">{data.arrived}</span>
        </div>
        <h1>{section} · Homework report</h1>
        {data.ready && <div className="t-sub" style={{ fontSize: 14 }}>
          Ch {data.chapter_number} · {data.sections.join(' and ')} · set {data.set_on}</div>}
      </header>
      <main style={{ padding: '14px 20px', gap: 12 }}>
        <ClassSwitch base={`/teacher/${id}/report`} current={section} />
        {!data.ready ? <div className="t-sent"><p>No report yet. It arrives at 8 AM after homework is set.</p></div> : (
          <>
            <div className="t-stats">
              <div className="t-tile"><div className="t-num">{data.finished}<small>/{data.total}</small></div><span>finished</span></div>
              <div className="t-tile"><div className="t-num">{data.average}%</div><span>average</span></div>
              <div className="t-tile"><div className="t-num">{data.on_streak}</div><span>on a streak</span></div>
            </div>
            {next && (
              <div className="t-card t-next">
                <div className="t-mono">Suggested next step</div>
                <h2>{next.title}</h2>
                <p>{next.body}</p>
                <div className="t-actions">
                  {data.choice ? (
                    <span className="stamp">{data.choice === 'reteach' ? 'ADDED TO TODAY' : 'MOVING ON'}</span>
                  ) : (
                    <>
                      <button className={`t-btn grow${next.kind === 'reteach' ? '' : ' light'}`} disabled={busy} onClick={() => choose('reteach')}>Add to today</button>
                      <button className={`t-btn grow${next.kind === 'move_on' ? '' : ' light'}`} disabled={busy} onClick={() => choose('move_on')}>
                        Move on{next.next_section ? ` to ${next.next_section}` : ''}
                      </button>
                    </>
                  )}
                </div>
                <ErrorLine error={actionError} />
              </div>
            )}
            {data.bars.length > 0 && (
              <section className="t-group" style={{ gap: 7 }}>
                <h2>Who understood what</h2>
                {data.bars.map((b) => (
                  <div className="t-bar" key={b.concept_id}>
                    <div className="t-row"><span>{b.label}</span><b>{b.understood}/{data.total}</b></div>
                    <div className="track"><div style={{ width: `${(100 * b.understood) / data.total}%`, background: colour(b.understood) }} /></div>
                  </div>
                ))}
              </section>
            )}
            {data.misconceptions.length > 0 && (
              <section className="t-group" style={{ gap: 6 }}>
                <h2>Misconceptions heard</h2>
                {data.misconceptions.map((m) => (
                  <div className="t-word" key={m.concept_id}><span><b>{m.count} {m.count === 1 ? 'child' : 'children'}</b> · "{m.belief}"</span></div>
                ))}
              </section>
            )}
            <section className="t-group" style={{ gap: 6 }}>
              <h2>Didn't finish ({data.unfinished.length})</h2>
              <div className="t-tags">{data.unfinished.map((n, i) => <span key={i}>{n}</span>)}</div>
              {data.reminded && <div className="t-note">Parents already got a reminder voice note at 8:00 PM.</div>}
            </section>
          </>
        )}
      </main>
      <TeacherNav teacherId={id} />
    </div>
  )
}

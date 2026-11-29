import { useNavigate, useParams } from 'react-router-dom'
import { Flame } from '../../components/Icons'
import { ErrorLine, Loading } from '../../components/States'
import { useAction, useData } from '../../lib/live'
import { embedded } from '../../lib/speech'
import type { StudentToday } from '../../lib/types'

export default function Home() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { data, error } = useData<StudentToday>(`/student/${id}/today`)
  const { act, busy, error: actionError } = useAction()
  if (!data) return <Loading error={error} />
  const { science } = data
  const full = science.mode !== 'run_only'
  const done = science.state === 'done'
  const started = !['not_started', 'done'].includes(science.state)

  const start = async () => {
    const out = await act<{ state: string }>('/session/start', { student_id: id })
    if (out) navigate(`/student/${id}/${{ leg1: 'call', leg2: 'homework' }[out.state] ?? 'run'}`)
  }
  const legs = [
    ['#FFC93C', 'Baat-cheet', 'tell Relay what you learnt'],
    ['#2BB673', "Ma'am's homework", science.questions ? `${science.questions} question${science.questions > 1 ? 's' : ''} in English` : 'in English'],
    ['#7B61FF', 'Relay Run', 'made just for you'],
  ]

  return (
    <div className="screen s">
      <header className="s-home-head">
        <div>
          <h1>Namaste, {data.first_name}!</h1>
          <div className="s-sub">Monday shaam · Class {data.student.section_id}</div>
        </div>
        <div className="s-streak" aria-label={`${data.streak} day streak`}><Flame /><span>{data.streak}</span></div>
      </header>
      <main style={{ gap: 16, padding: '8px 20px 20px' }}>
        <section className="s-subject">
          <div className="s-row">
            <h2>Science</h2>
            {science.minutes > 0 && !done && <span>~{science.minutes} min</span>}
          </div>
          {science.mode === 'waiting' ? (
            <>
              <div className="s-leg">Sharma Ma'am ne abhi aaj ka homework nahi bheja.</div>
              {!embedded && (
                <button className="s-cta" disabled={busy} onClick={() => act('/demo/teach', { section: data.student.section_id })}>
                  Demo: send sample homework
                </button>
              )}
            </>
          ) : done ? (
            <>
              <div className="s-leg"><span className="s-n" style={{ background: '#2BB673' }}>✓</span>
                <span><b>All done for today!</b>{science.batons != null && ` ${science.batons} batons`}</span></div>
              <button className="s-cta" onClick={() => navigate(`/student/${id}/run`)}>See my result →</button>
            </>
          ) : (
            <>
              <div className="s-legs">
                {(full ? legs : legs.slice(2)).map(([colour, title, text], i) => (
                  <div className="s-leg" key={title}>
                    <span className="s-n" style={{ background: colour, color: colour === '#7B61FF' ? '#fff' : undefined }}>{i + 1}</span>
                    <span><b>{title}</b> · {text}</span>
                  </div>
                ))}
              </div>
              <button className="s-cta" disabled={busy} onClick={start}>
                {started ? 'Continue' : 'Start'} {full ? 'Science homework' : 'Relay Run'} →
              </button>
              {science.paused && <div className="s-saved">Paused. Progress saved.</div>}
            </>
          )}
          <ErrorLine error={actionError} />
        </section>

        <section className="s-card s-other">
          <span><h2>Maths</h2><span className="s-sub">No Maths homework today</span></span>
        </section>

        <div className="s-sub" style={{ textAlign: 'center', fontSize: 14 }}>Phone chahiye kisi ko? Ruk jao, progress save rahegi.</div>

        <section className="s-card s-week">
          <div className="s-row"><h2>This week</h2><span className="s-sub">{data.streak} days in a row</span></div>
          <ol>
            {data.week.map((d) => (
              <li key={d.day}>
                <span className={d.done ? 'done' : d.today ? 'today' : ''} aria-label={d.done ? 'done' : d.today ? 'today' : 'missed'}>
                  {d.done ? '✓' : d.today ? '?' : '–'}
                </span>
                <small>{d.day}</small>
              </li>
            ))}
          </ol>
        </section>
      </main>
    </div>
  )
}

import { Link, useParams } from 'react-router-dom'
import { Loading } from '../../components/States'
import { useData } from '../../lib/live'
import type { ClassPage as Data } from '../../lib/types'
import { ClassSwitch, TeacherNav } from './shared'

export default function ClassPage() {
  const { id = '', section = '7B' } = useParams()
  const { data, error } = useData<Data>(`/teacher/${id}/class/${section}`)
  if (!data) return <Loading error={error} />
  const { start, end } = data.chapter.pages

  return (
    <div className="screen t">
      <header className="t-head">
        <div className="t-row">
          <Link className="t-back" to={`/teacher/${id}`}>← Today</Link>
          <span className="t-mono">{data.students} students</span>
        </div>
        <h1>Class {section} · {data.subject === 'maths' ? 'Maths' : 'Science'}</h1>
        <div className="t-sub" style={{ fontSize: 14 }}>
          Ch {data.chapter.number} · {data.chapter.title} · {end ? `pp ${start}–${end}` : `from p. ${start}`}</div>
        <div className="t-lane" />
      </header>
      <main style={{ padding: '14px 20px', gap: 12 }}>
        <ClassSwitch base={`/teacher/${id}/classes`} current={section} />
        <section className="t-card t-panel" style={{ boxShadow: 'none' }}>
          <div className="t-panel-head"><span>CHAPTER MAP</span><span>{data.done} OF {data.map.length} DONE</span></div>
          {data.map.map((s) => (
            <div className="t-map-row" key={s.id}>
              <span className={`t-dot ${s.status}`} aria-hidden="true" />
              <span className="num">{s.number}</span>
              <span className="name">{s.short}</span>
              <span className={`when ${s.status}`}>{s.when}</span>
            </div>
          ))}
        </section>
        <section style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <h2>Last 5 school days</h2>
          {data.recent.map((d) => (
            <div className="t-day" key={d.day}>
              <span className="d">{d.day}</span><span className="what">{d.what}</span>
              <span className={`tag ${d.tag.split(' ')[0]}`}>{d.tag}</span><span className="n">{d.done}</span>
            </div>
          ))}
        </section>
        {data.needs_word.length > 0 && (
          <section className="t-word">
            <h2 style={{ fontSize: 16 }}>Needs a word today</h2>
            {data.needs_word.map((n) => (
              <div key={n.name}><b>{n.name}</b> · {n.reason}{n.weak.length ? ` · weak on ${n.weak.join(', ')}` : ''}</div>
            ))}
          </section>
        )}
      </main>
      <TeacherNav teacherId={id} />
    </div>
  )
}

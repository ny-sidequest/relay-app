import { Link, useParams } from 'react-router-dom'
import { Mic } from '../../components/Icons'
import { Loading } from '../../components/States'
import { useData } from '../../lib/live'
import type { Task, TeacherToday } from '../../lib/types'
import { TeacherNav } from './shared'

export default function Today() {
  const { id = '' } = useParams()
  const { data, error } = useData<TeacherToday>(`/teacher/${id}/today`)
  if (!data) return <Loading error={error} />
  const subject = data.teacher.subject_id === 'maths' ? 'Maths' : 'Science'

  return (
    <div className="screen t">
      <header className="t-head" style={{ paddingTop: 20 }}>
        <div className="t-row">
          <span className="t-mono">Relay · Teacher</span>
          <Link className="t-from" to={`/wa/teacher/${id}`}>FROM WHATSAPP</Link>
        </div>
        <h1 className="big">Namaste, {data.teacher.honorific}</h1>
        <div className="t-sub">{data.date_label} · {subject} · Class 7</div>
        <div className="t-lane" />
      </header>
      <main>
        <section className="t-group">
          <div className="t-row">
            <h2>Post-class tasks</h2>
            <span className="t-mono" style={{ color: '#C4452F', fontWeight: 600 }}>
              {data.left ? `${data.left} of ${data.tasks.length} left` : 'All done'}
            </span>
          </div>
          {data.tasks.map((task) => <TaskCard key={task.section} task={task} teacher={id} subject={subject} />)}
        </section>

        {data.results.length > 0 && (
          <section className="t-group">
            <h2>{data.results[0].date === '2026-11-30' ? "Last night's homework" : "Yesterday's homework"}</h2>
            <div className="t-two">
              {data.results.map((r) => (
                <Link key={r.section} className="t-tile" to={`/teacher/${id}/report/${r.section}`}>
                  <div className="t-mono">{r.section}</div>
                  <div className="t-num">{r.done}<small>/{r.total}</small></div>
                  <div className={r.reteach ? 'bad' : 'good'}>{r.note}</div>
                </Link>
              ))}
            </div>
          </section>
        )}

        <section className="t-group">
          <h2>Ch {data.chapter.number} · {data.chapter.title}</h2>
          {data.progress.map((p) => (
            <Link key={p.section} className="t-progress" to={`/teacher/${id}/classes/${p.section}`}>
              <div className="t-row"><b>{p.section}</b><span className="t-sub" style={{ fontSize: 13 }}>
                {p.at ? `at ${p.at} · ` : ''}{p.done} of {p.total} parts</span></div>
              <div className="t-bars">{p.parts.map((on, i) => <span key={i} className={on ? 'on' : ''} />)}</div>
            </Link>
          ))}
        </section>
      </main>
      <TeacherNav teacherId={id} />
    </div>
  )
}

function TaskCard({ task, teacher, subject }: { task: Task; teacher: string; subject: string }) {
  const sent = task.homework !== null
  const done = task.logged && sent
  const to = !task.logged ? `/teacher/${teacher}/log/${task.section}` : `/teacher/${teacher}/homework/${task.section}`
  const label = !task.logged ? (task.draft ? `Check ${task.section} log` : `Start · log ${task.section} by voice`) : 'Step 2 · set homework'
  return (
    <div className={`t-card t-task${done ? ' done' : ''}`}>
      <div className="t-row">
        <div>
          <div className="t-mono">Period {task.period} · {task.start}</div>
          <div className="t-title">{task.section} · {subject}</div>
        </div>
        {done ? <span className="stamp">{task.no_class ? 'NO CLASS' : 'LOGGED'}</span> : <span className="t-pending">PENDING</span>}
      </div>
      {done ? (
        <div className="t-checks">
          <b>Log ✓</b>
          {task.homework === 'log_only' ? null : <><span>·</span><b>{task.homework === 'none' ? 'Relay Run only ✓' : 'Homework ✓'}</b>
            <span>·</span><span>Report tomorrow 8 AM</span></>}
        </div>
      ) : (
        <>
          {task.last_stop && (
            <div className="t-sub" style={{ fontSize: 14 }}>
              Last time: <b style={{ color: '#1E2A3A' }}>{task.last_stop.number} {task.last_stop.short.split(':')[0]}</b>
              {task.last_stop.end_page ? ` (p. ${task.last_stop.end_page})` : ''}
            </div>
          )}
          <Link className="t-btn" to={to}><Mic />{label}</Link>
        </>
      )}
    </div>
  )
}

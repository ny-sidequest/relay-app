// A simulated WhatsApp thread: the teacher's only entry point.
import { Link, useParams } from 'react-router-dom'
import { Loading } from '../../components/States'
import { timeOf } from '../../lib/demo'
import { useData } from '../../lib/live'
import type { Notice } from '../../lib/types'

export default function Doorbell() {
  const { id = '' } = useParams()
  const { data, error } = useData<{ teacher: { honorific: string }; messages: Notice[] }>(`/teacher/${id}/whatsapp`)
  if (!data) return <Loading error={error} />
  return (
    <div className="screen wa">
      <header className="wa-head">
        <Link to={`/teacher/${id}`} className="wa-avatar" aria-label="Open Relay">R</Link>
        <span className="wa-title"><b>Relay</b><span>{data.teacher.honorific}</span></span>
      </header>
      <main className="wa-chat">
        {data.messages.length === 0 && <div className="wa-day">Nothing yet</div>}
        {data.messages.map((m) => (
          <div className="wa-msg" key={m.id}>
            <div className="wa-text">{m.text}</div>
            {m.link && <Link className="wa-link" to={m.link}>{m.kind === 'teacher_report' ? 'Report ready' : 'Open tasks'}</Link>}
            <div className="wa-time">{m.created_at.slice(5, 10) === '11-28' ? 'Sat · ' : ''}{timeOf(m.created_at)}</div>
          </div>
        ))}
      </main>
    </div>
  )
}

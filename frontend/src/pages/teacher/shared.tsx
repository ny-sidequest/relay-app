import { Link, useLocation } from 'react-router-dom'
import { useLive } from '../../lib/live'

export function TeacherNav({ teacherId }: { teacherId: string }) {
  const { pathname } = useLocation()
  const { meta } = useLive()
  const maths = meta?.teachers.find((t) => t.id === teacherId)?.subject_id === 'maths'
  const base = `/teacher/${teacherId}`
  const items = [['Today', base], ['Classes', `${base}/classes`], ...(maths ? [] : [['Reports', `${base}/report`]])]
  return (
    <nav className="t-nav" aria-label="Teacher sections">
      {items.map(([label, to]) => (
        <Link key={to} to={to} aria-current={(to === base ? pathname === base : pathname.startsWith(to)) ? 'page' : undefined}>{label}</Link>
      ))}
    </nav>
  )
}

export function ClassSwitch({ base, current }: { base: string; current: string }) {
  return (
    <div className="t-switch">
      {['7A', '7B'].map((s) => <Link key={s} to={`${base}/${s}`} aria-current={s === current ? 'page' : undefined}>{s}</Link>)}
    </div>
  )
}

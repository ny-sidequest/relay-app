// One route per leg, but the server's state decides which screen is open.
import { Navigate, useParams } from 'react-router-dom'
import { Loading } from '../../components/States'
import { useData } from '../../lib/live'
import type { Session } from '../../lib/types'
import Call from './Call'
import Result from './Result'
import Run from './Run'
import Story from './Story'

export default function Leg() {
  const { id = '' } = useParams()
  const { data, error } = useData<Session>(`/student/${id}/session`)
  if (!data) return <Loading error={error} />
  if (data.state === 'leg1' && data.call) return <Call session={data} studentId={id} />
  if (data.state === 'leg2' && data.homework) return <Story session={data} studentId={id} />
  if (data.state === 'leg3' && data.run) return <Run session={data} studentId={id} />
  if (data.state === 'done' && data.result) return <Result session={data} studentId={id} />
  return <Navigate to={`/student/${id}`} replace />
}

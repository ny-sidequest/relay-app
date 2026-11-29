export function Loading({ error }: { error?: string | null }) {
  return (
    <div className="state" role={error ? 'alert' : 'status'}>
      {error ? <><b>Could not load this screen.</b><span>{error}</span><a href="/">Back to home</a></> : <span className="spinner">Loading…</span>}
    </div>
  )
}

export const ErrorLine = ({ error }: { error: string | null }) =>
  error ? <div className="error-line" role="alert">{error}</div> : null

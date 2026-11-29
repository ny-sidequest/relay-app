// A crash on one screen should never leave a judge looking at a blank phone.
import { Component, type ReactNode } from 'react'

export default class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="state" role="alert">
        <b>Something went wrong on this screen.</b>
        <button className="state-retry" onClick={() => window.location.reload()}>Reload</button>
        <a href="/">Back to home</a>
      </div>
    )
  }
}

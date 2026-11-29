import { useEffect, useState } from 'react'
import { Speaker } from '../../components/Icons'
import { ErrorLine } from '../../components/States'
import VoiceInput from '../../components/VoiceInput'
import { useAction } from '../../lib/live'
import type { Session } from '../../lib/types'
import { useSpeak } from '../../lib/useSpeak'
import { PauseButton } from './shared'

export default function Story({ session, studentId }: { session: Session; studentId: string }) {
  const hw = session.homework!
  const { item } = hw
  const { act, busy, error } = useAction()
  const [retrying, setRetrying] = useState(false)
  useEffect(() => setRetrying(false), [item.ref, item.tries])
  const told = item.story ? `${item.story.text}${item.story.example ? ` Ma'am ne kaha tha: ${item.story.example}.` : ''}` : undefined
  const say = useSpeak(told)
  const last = item.said.at(-1)
  const finished = item.status === 'done'
  const asking = !finished && (!item.story || retrying)
  const colour = (v: string | null) => (v === 'passed' ? '#2BB673' : v ? '#FFC93C' : '#FFFFFF')

  return (
    <div className="screen s">
      <header className="s-head col">
        <div className="s-row">
          <PauseButton dayId={session.day_id} studentId={studentId} />
          <h1>Leg 2 · Ma'am's homework</h1>
          <span className="s-count">Q {hw.index + 1} OF {hw.total}</span>
        </div>
        <div className="s-bars">{hw.bars.map((b, i) => <span key={i} style={{ background: colour(b) }} />)}</div>
      </header>
      <main style={{ gap: 12, padding: '6px 20px 20px' }}>
        <div className="s-card s-question">
          <div className="s-mono">{item.source === 'book' ? `FROM SHARMA MA'AM · BOOK Q${item.number}, P.${item.page}` : "SHARMA MA'AM'S OWN QUESTION"}</div>
          <p>{item.prompt_en}</p>
          <button className="s-hear" onClick={() => say(item.prompt_en, item.source === 'book' ? 'en-IN' : 'hi-IN')} aria-label="Hear the question"><Speaker /></button>
          <div className="s-words">
            <span>Useful words:</span>
            {item.useful_words.map((w) => <b key={w}>{w}</b>)}
          </div>
        </div>

        {last && <div className="s-said yellow">"{last}"</div>}
        <ErrorLine error={error} />

        {item.verdict === 'say_english' && !finished && (
          <div className="s-card s-model" role="status">
            <h2>Sahi idea! Ab English mein bolo</h2>
            <p>"{item.model_en}"</p>
            <button className="s-hear" onClick={() => say(item.model_en, 'en-IN')} aria-label="Hear it in English"><Speaker /></button>
          </div>
        )}

        {item.story && !finished && (
          <>
            <div className="s-lead" role="status">
              {item.verdict === 'story_partial'
                ? `${item.english_ok ? 'Good English! ' : ''}Half right. Ek aur cheez hai, kahani suno:`
                : 'Koi baat nahi. Kahani suno:'}
            </div>
            <div className="s-story">
              <LeafKitchen />
              <p>{item.story.text}{item.story.example && <> Ma'am ne kaha tha: <b>"{item.story.example}"</b></>}</p>
              <button onClick={() => say(told!)}><Speaker />{item.story.example ? "Play · Sharma Ma'am's example" : 'Play the story'}</button>
            </div>
          </>
        )}

        {asking && (
          <div className="s-answer grow">
            <VoiceInput theme="student" size={item.tries ? 'compact' : 'big'} lang="en-IN" sample={hw.sample} busy={busy}
              title="Answer in English" onSubmit={(answer) => act(`/homework/${session.day_id}/answer`, { answer })} />
          </div>
        )}
        {!finished && !asking && <button className="s-cta s-bottom" onClick={() => setRetrying(true)}>Try again in English</button>}

        {finished && (
          <>
            <div className="s-verdict" role="status">
              <div className={item.verdict === 'passed' ? 'tick' : 'tick soft'}>{item.verdict === 'passed' ? '✓' : '→'}</div>
              <h2>{item.verdict === 'passed' ? 'Ekdum sahi!' : 'Achhi koshish!'}</h2>
              {item.verdict === 'passed' ? <p>Idea ✓ · English ✓ · baton passed</p>
                : <p>Aise bol sakte ho: <b>"{item.model_en}"</b></p>}
            </div>
            <button className="s-cta blue s-bottom" disabled={busy} onClick={() => act(`/session/${session.day_id}/next`)}>
              {hw.index + 1 < hw.total ? 'Next →' : 'Leg 3 · Relay Run →'}
            </button>
          </>
        )}
      </main>
    </div>
  )
}

function LeafKitchen() {
  return (
    <div className="s-picture">
      <svg width="220" height="104" viewBox="0 0 220 104" role="img" aria-label="A leaf drawn as a kitchen giving out steam">
        <path d="M30 88 C30 30 100 12 150 20 C150 70 110 96 30 88 Z" fill="#2BB673" stroke="#1E2A3A" strokeWidth="3" />
        <path d="M34 86 L140 26" stroke="#1E2A3A" strokeWidth="2.5" fill="none" />
        <rect x="72" y="58" width="34" height="22" rx="4" fill="#FF6B5B" stroke="#1E2A3A" strokeWidth="2.5" />
        <path d="M80 54 q-6 -10 0 -18 M92 54 q-6 -10 0 -18" stroke="#1E2A3A" strokeWidth="2.5" fill="none" strokeLinecap="round" />
        <circle cx="170" cy="30" r="14" fill="#FFC93C" stroke="#1E2A3A" strokeWidth="2.5" />
        <circle cx="196" cy="58" r="10" fill="#FFFFFF" stroke="#1E2A3A" strokeWidth="2.5" />
        <circle cx="186" cy="84" r="7" fill="#FFFFFF" stroke="#1E2A3A" strokeWidth="2.5" />
      </svg>
    </div>
  )
}

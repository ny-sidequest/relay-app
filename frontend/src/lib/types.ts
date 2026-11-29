export interface Sync { version: number; clock: string; scenario: string; scene: number }
export interface Meta {
  ai_mode: boolean
  tts: 'browser' | 'sarvam'
  school: string
  teachers: { id: string; name: string; honorific: string; subject_id: string }[]
  students: { id: string; name: string; section: string; guardian_id: string; guardian: string }[]
}
export interface SectionView { id: string; number: string; title: string; short: string; pages: string | null; end_page: number | null }
export interface Task {
  section: string; period: number; start: string; last_stop: SectionView | null
  logged: boolean; no_class?: boolean; draft: boolean; homework: 'assigned' | 'none' | 'log_only' | null
}
export interface TeacherToday {
  teacher: { id: string; honorific: string; subject_id: string }
  date_label: string; tasks: Task[]; left: number
  results: { section: string; done: number; total: number; reteach: boolean; note: string; date: string }[]
  progress: { section: string; total: number; done: number; at: string | null; parts: boolean[] }[]
  chapter: { number: number; title: string }
}
export interface LogCard {
  id: number; status: string; transcript: string; pages: string | null; chapter_number: number
  sections: SectionView[]; gap_sections: SectionView[]
  activities: { number: string; title: string; type: string; what_happens: string }[]
  examples: string[]; continuity: 'continues' | 'revision' | 'gap'; continuity_line: string
}
export interface LogView {
  teacher: { id: string; honorific: string }; section: string; subject: 'science' | 'maths'
  ask: { before: string; bold: string; after: string }; sample: string; card: LogCard | null; locked: boolean
  sections: SectionView[]
}
export interface HomeworkQuestion {
  key: string; question_id: string; number: number; page: number; section_label: string; text: string
  ask_label: string; minutes: number; warning: string | null; selected: boolean
}
export interface HomeworkView {
  log_id: number; section: string; teacher: { honorific: string }; status: 'draft' | 'none' | 'assigned'; log_status: string
  questions: HomeworkQuestion[]; own: { text: string }[]; hidden: number[]; none: boolean; count: number
  minutes: number; families: number; sample_own: string
}
export interface Report {
  ready: boolean; section: string; log_id: number; choice: string | null; arrived: string; set_on: string
  chapter_number: number; reminded: boolean; sections: string[]; total: number; finished: number; average: number
  on_streak: number; bars: { concept_id: string; label: string; understood: number }[]
  misconceptions: { concept_id: string; belief: string; count: number }[]; unfinished: string[]
  suggestion: { kind: 'reteach' | 'move_on'; title: string; body: string; story: string; next_section: string | null } | null
}
export interface ClassPage {
  section: string; subject: string; students: number; done: number; classes: string[]
  chapter: { number: number; title: string; pages: { start: number; end: number | null } }
  map: (SectionView & { status: 'done' | 'next' | 'todo' | 'skipped'; when: string })[]
  recent: { day: string; what: string; tag: string; done: string }[]
  needs_word: { name: string; reason: string; weak: string[] }[]
}
export interface Notice { id: number; kind: string; text: string; link: string | null; created_at: string; played_at: string | null }

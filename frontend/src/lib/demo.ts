export const CLOCKS = [
  ['14:00', '2:00 PM'], ['16:00', '4:00 PM'], ['20:00', '8:00 PM'], ['21:00', '9:00 PM'], ['next', 'Next day 8:00 AM'],
] as const

export const SCENARIOS = [
  ['normal', 'Normal day'], ['skipped', 'Teacher skipped a section'], ['no_homework', 'No homework today'],
  ['struggling', 'Struggling student (Aman)'], ['no_response', "Parent didn't respond"], ['untaught', 'Untaught question assigned'],
] as const

export function clockKey(clock?: string) {
  if (!clock) return ''
  return clock.startsWith('2026-12-01') ? 'next' : clock.slice(11, 16)
}

export function clockLabel(clock?: string) {
  if (!clock) return ''
  const time = new Date(clock).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
  return clock.startsWith('2026-12-01') ? `Tue 1 Dec · ${time}` : `Mon 30 Nov · ${time}`
}

export const timeOf = (iso: string) => new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })

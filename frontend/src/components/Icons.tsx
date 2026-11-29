const base = { viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeLinecap: 'round' as const, 'aria-hidden': true }

export const Mic = ({ size = 18, stroke = 2.2, fill = 'none' }: { size?: number; stroke?: number; fill?: string }) => (
  <svg width={size} height={size} {...base} strokeWidth={stroke}>
    <rect x="9" y="3" width="6" height="11" rx="3" fill={fill} />
    <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
  </svg>
)

export const Speaker = ({ size = 16 }: { size?: number }) => (
  <svg width={size} height={size} {...base} strokeWidth={2.4}>
    <path d="M11 5 6 9H3v6h3l5 4zM15.5 8.5a5 5 0 0 1 0 7" />
  </svg>
)

export const Play = ({ size = 14 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4v16l13-8z" /></svg>
)

export const Pause = ({ size = 14 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 4h4v16H6zM14 4h4v16h-4z" /></svg>
)

export const Flame = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="#FFC93C" stroke="#1E2A3A" strokeWidth="2" strokeLinejoin="round" aria-hidden="true">
    <path d="M12 2c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-9z" />
  </svg>
)

export const Leaf = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" fill="#FFFFFF" stroke="#1E2A3A" strokeWidth="2" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 20C4 10 11 4 20 4c0 9-6 16-16 16zM4 20 14 10" />
  </svg>
)

export const Sliders = () => (
  <svg width="20" height="20" {...base} strokeWidth={2.2}>
    <path d="M4 7h10M18 7h2M4 17h2M10 17h10" /><circle cx="16" cy="7" r="2" /><circle cx="8" cy="17" r="2" />
  </svg>
)

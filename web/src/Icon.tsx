const PATHS = {
  select: 'M5 3l13 8-6 1-3 6z',
  wall: 'M3 8h18v8H3zM9 8v8M15 8v8',
  door: 'M5 21V3h11v18M5 21h14M13 12h.01',
  window: 'M4 5h16v14H4zM12 5v14M4 12h16',
  column: 'M8 4h8v16H8zM8 4l8 16M16 4L8 20',
  beam: 'M2 9h20v6H2zM2 12h20',
  stair: 'M3 20h5v-5h5v-5h5V5h3',
  rotate: 'M19 12a7 7 0 11-2-5M19 3v5h-5',
  mirror: 'M12 3v4M12 10v4M12 17v4M9 7l-6 10h6zM15 7l6 10h-6z',
  offset: 'M4 20L16 4M9 21L21 5',
  trim: 'M4 6h14v14M18 6h3M18 6V3',
  opening: 'M4 4h16v16H4zM8 8h8v8H8zM8 8l8 8M16 8l-8 8',
  axis: 'M12 3v12M12 15a3 3 0 100 6 3 3 0 000-6z',
  move: 'M12 3v18M3 12h18M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3M18 9l3 3-3 3',
  copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
  measure: 'M3 17L17 3l4 4L7 21zM8 12l2 2M11 9l2 2M14 6l2 2',
  redo: 'M15 7l5 5-5 5M20 12H10a6 6 0 00-6 6',
  trash: 'M5 7h14M10 4h4M7 7l1 13h8l1-13',
  undo: 'M9 7L4 12l5 5M4 12h10a6 6 0 016 6',
  export: 'M12 4v11M8 8l4-4 4 4M4 16v4h16v-4',
  import: 'M12 4v11M8 11l4 4 4-4M4 16v4h16v-4',
  fit: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
  cube: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9',
  plan: 'M4 4h16v16H4zM4 11h9v9M13 4v7h7',
  sun: 'M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  moon: 'M20 14A8 8 0 0110 4a8 8 0 1010 10z',
  plus: 'M12 5v14M5 12h14',
  send: 'M12 19V5M6 11l6-6 6 6',
  stop: 'M7 7h10v10H7z',
}

export type IconName = keyof typeof PATHS

export default function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  )
}

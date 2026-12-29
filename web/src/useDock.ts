import { useEffect, useState } from 'react'

export type DockMode = 'right' | 'left' | 'bottom' | 'float' | 'full'

export function useDock() {
  const [mode, setMode] = useState<DockMode>(() => (localStorage.getItem('axiom-dock') as DockMode) ?? 'right')
  const [size, setSize] = useState(() => Number(localStorage.getItem('axiom-dock-size')) || 390)
  useEffect(() => {
    localStorage.setItem('axiom-dock', mode)
    localStorage.setItem('axiom-dock-size', String(size))
  }, [mode, size])
  return { mode, setMode, size, setSize }
}


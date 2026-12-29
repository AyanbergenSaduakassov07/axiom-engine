export type Sizes = Record<'wall' | 'door' | 'window' | 'column' | 'beam' | 'stair' | 'offset', Record<string, number>>

export const SIZES: Sizes = {
  column: { width: 0.4, depth: 0.4 },
  beam: { width: 0.3, depth: 0.5 },
  stair: { width: 1.2 },
  offset: { distance: 1 },
  wall: { thickness: 0.2 }, // no height: the wall follows its level
  door: { width: 0.9, height: 2.1 },
  window: { width: 1.5, height: 1.5, sill: 0.9 },
}

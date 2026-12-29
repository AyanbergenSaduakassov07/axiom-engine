import type { Point } from './api'

export const RADIUS = 0.4

/** One axis bubble beyond each start point, pushed further along its axis until it covers no earlier one. */
export function bubbles(axes: [Point, Point][]): Point[] {
  const placed: Point[] = []
  for (const [[ax, ay], [bx, by]] of axes) {
    const length = Math.hypot(bx - ax, by - ay) || 1
    const [ux, uy] = [(ax - bx) / length, (ay - by) / length]
    let at: Point
    let out = RADIUS
    do {
      at = [ax + ux * out, ay + uy * out]
      out += 2 * RADIUS + 0.1
    } while (placed.some(([x, y]) => Math.hypot(x - at[0], y - at[1]) < 2 * RADIUS + 0.05))
    placed.push(at)
  }
  return placed
}

/** 0 is A, 25 is Z, 26 is AA. */
export function letters(index: number): string {
  return (index < 26 ? '' : letters(Math.floor(index / 26) - 1)) + String.fromCharCode(65 + (index % 26))
}

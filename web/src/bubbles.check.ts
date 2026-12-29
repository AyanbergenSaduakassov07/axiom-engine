// run: node src/bubbles.check.ts
import { bubbles, letters, RADIUS } from './bubbles.ts'

const [a, b, c] = bubbles([
  [[0, 0], [0, 5]],
  [[0.5, 0], [0.5, 5]],
  [[8, 0], [8, 5]],
])
if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 2 * RADIUS) throw new Error('bubbles overlap')
if (b[0] !== 0.5 || b[1] >= a[1]) throw new Error('the second bubble should move further out along its axis')
if (c[1] !== -RADIUS) throw new Error('a free bubble should not move')
if ([0, 25, 26, 27, 52].map(letters).join() !== 'A,Z,AA,AB,BA') throw new Error('axis letters')

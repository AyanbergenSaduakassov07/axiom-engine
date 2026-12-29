import type { Task } from './SwarmPlan'

export const needs = (t: Task, on: Task) => Boolean(on.id && t.depends_on?.includes(on.id))

/** Titles of the tasks `t` depends on that are not applied yet. */
export const waitsFor = (t: Task, plan: Task[]) => plan.filter((d) => d.status !== 'applied' && needs(t, d)).map((d) => d.title)

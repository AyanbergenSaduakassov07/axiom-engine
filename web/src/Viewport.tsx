import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import type { Diff, Element, Model } from './api'

export type View = 'iso' | 'top' | 'front' | 'right'
export type Nav = 'cad' | 'blender'
type Mark = 'added' | 'changed' | 'removed' | undefined

const COLOUR: Record<string, number> = { wall: 0xcfccc3, slab: 0x6f716b, roof: 0x55574f, door: 0x9a6a3a, window: 0x6fb7d9, space: 0x3b6b57, column: 0xb5b2a9, beam: 0xb5b2a9, stair: 0xa9a89f }
const MARK = { added: 0xff5b1f, changed: 0xffb224, removed: 0xf0483e }

/** Level id to its floor elevation; levels stack in creation order, as in the IFC export. */
function elevations(model: Model) {
  let z = 0
  const out = new Map<string, { z: number; height: number }>()
  for (const [id, el] of Object.entries(model.elements)) {
    if (el.type !== 'level') continue
    out.set(id, { z, height: el.height ?? 3 })
    z += el.height ?? 3
  }
  return out
}

/** A box along a wall from `from` to `to` metres of its length, between two heights. */
function along(wall: Element, from: number, to: number, z0: number, z1: number, thickness: number) {
  const [[ax, ay], [bx, by]] = [wall.start!, wall.end!]
  const angle = Math.atan2(by - ay, bx - ax)
  const mid = (from + to) / 2
  const geometry = new THREE.BoxGeometry(to - from, thickness, z1 - z0)
  geometry.rotateZ(angle)
  geometry.translate(ax + Math.cos(angle) * mid, ay + Math.sin(angle) * mid, (z0 + z1) / 2)
  return geometry
}

function shapes(id: string, el: Element, model: Model, levels: ReturnType<typeof elevations>): THREE.BufferGeometry[] {
  if (el.type === 'door' || el.type === 'window') {
    const wall = model.elements[el.wall!]
    const base = levels.get(wall.level!)!.z + (el.sill ?? 0)
    return [along(wall, el.offset!, el.offset! + el.width!, base, base + el.height!, (wall.thickness ?? 0.2) * 0.4)]
  }
  if (el.type === 'opening') return [] // drawn as a hole in its slab
  const level = levels.get(el.level!)!
  if (el.at) {
    const height = el.height ?? level.height
    const geometry = new THREE.BoxGeometry(el.width ?? 0.4, el.depth ?? 0.4, height)
    geometry.rotateZ(((el.angle ?? 0) * Math.PI) / 180)
    geometry.translate(el.at[0], el.at[1], level.z + height / 2)
    return [geometry]
  }
  if (el.points) {
    const shape = new THREE.Shape(el.points.map(([x, y]) => new THREE.Vector2(x, y)))
    for (const hole of Object.values(model.elements).filter((o) => o.slab === id)) {
      shape.holes.push(new THREE.Path(hole.points!.map(([x, y]) => new THREE.Vector2(x, y))))
    }
    const thickness = el.type === 'space' ? 0.01 : el.thickness!
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: thickness, bevelEnabled: false })
    geometry.translate(0, 0, el.type === 'roof' ? level.z + level.height - thickness : el.type === 'space' ? level.z : level.z - thickness)
    return [geometry]
  }
  const length = Math.hypot(el.end![0] - el.start![0], el.end![1] - el.start![1])
  if (el.type === 'beam') {
    const top = level.z + level.height
    return [along(el, 0, length, top - (el.depth ?? 0.5), top, el.width ?? 0.3)]
  }
  if (el.type === 'stair') {
    const risers = Math.ceil(level.height / 0.19 - 1e-9)
    const [going, rise] = [length / risers, level.height / risers]
    return Array.from({ length: risers }, (_, i) => along(el, i * going, (i + 1) * going, level.z + Math.max(0, i * rise - 0.2), level.z + (i + 1) * rise, el.width ?? 1.2))
  }
  const height = el.height ?? level.height
  const holes = Object.values(model.elements)
    .filter((o) => o.wall === id)
    .sort((a, b) => a.offset! - b.offset!)
  const parts: THREE.BufferGeometry[] = []
  const add = (from: number, to: number, z0: number, z1: number) => {
    if (to - from > 0.001 && z1 - z0 > 0.001) parts.push(along(el, from, to, level.z + z0, level.z + z1, el.thickness ?? 0.2))
  }
  let cursor = 0
  for (const hole of holes) {
    add(cursor, hole.offset!, 0, height)
    add(hole.offset!, hole.offset! + hole.width!, 0, hole.sill ?? 0)
    add(hole.offset!, hole.offset! + hole.width!, (hole.sill ?? 0) + hole.height!, height)
    cursor = hole.offset! + hole.width!
  }
  add(cursor, length, 0, height)
  return parts
}

type Props = {
  model: Model
  before?: Model
  diff?: Diff
  view: View
  fit: number
  nav: Nav
  theme: 'light' | 'dark'
  hidden: Set<string>
  selected: string
  onSelect: (id: string) => void
}

export default function Viewport({ model, before, diff, view, fit, nav, theme, hidden, selected, onSelect }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const state = useRef<{ scene: THREE.Scene; camera: THREE.PerspectiveCamera; controls: OrbitControls; content: THREE.Group; draw: () => void } | null>(null)
  const pick = useRef(onSelect)
  useEffect(() => {
    pick.current = onSelect
  }, [onSelect])

  useEffect(() => {
    const el = host.current!
    const renderer = new THREE.WebGLRenderer({ antialias: true })
    renderer.setPixelRatio(devicePixelRatio)
    el.append(renderer.domElement)
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0x161816)
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 2000)
    camera.up.set(0, 0, 1) // Z is up, as in AutoCAD, Revit and Blender
    const controls = new OrbitControls(camera, renderer.domElement)
    const content = new THREE.Group()
    const sun = new THREE.DirectionalLight(0xffffff, 1.6)
    sun.position.set(8, -12, 20)
    scene.add(new THREE.AxesHelper(1.5), new THREE.HemisphereLight(0xffffff, 0x333333, 1.4), sun, content)
    const draw = () => renderer.render(scene, camera)
    controls.addEventListener('change', draw)
    const resize = new ResizeObserver(() => {
      renderer.setSize(el.clientWidth, el.clientHeight)
      camera.aspect = el.clientWidth / Math.max(el.clientHeight, 1)
      camera.updateProjectionMatrix()
      draw()
    })
    resize.observe(el)
    let down = [0, 0]
    renderer.domElement.addEventListener('pointerdown', (e) => (down = [e.clientX, e.clientY]))
    renderer.domElement.addEventListener('pointerup', (e) => {
      if (e.button !== 0 || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return
      const box = renderer.domElement.getBoundingClientRect()
      const ray = new THREE.Raycaster()
      ray.setFromCamera(new THREE.Vector2(((e.clientX - box.left) / box.width) * 2 - 1, -((e.clientY - box.top) / box.height) * 2 + 1), camera)
      const hit = ray.intersectObjects(content.children).find((h) => h.object.userData.id)
      pick.current(hit?.object.userData.id ?? '')
    })
    state.current = { scene, camera, controls, content, draw }
    return () => {
      resize.disconnect()
      controls.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [])

  useEffect(() => {
    const { controls } = state.current!
    // Revit and AutoCAD pan with the middle button; Blender orbits with it. Shift swaps in both.
    controls.mouseButtons = {
      LEFT: THREE.MOUSE.ROTATE,
      MIDDLE: nav === 'cad' ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE,
      RIGHT: THREE.MOUSE.PAN,
    }
  }, [nav])

  useEffect(() => {
    const { scene, draw } = state.current!
    const dark = theme === 'dark'
    scene.background = new THREE.Color(dark ? 0x121412 : 0xffffff)
    const grid = new THREE.GridHelper(60, 60, dark ? 0x3a3e38 : 0xc5c3ba, dark ? 0x262925 : 0xe4e2db)
    grid.rotateX(Math.PI / 2)
    grid.position.z = -0.3
    scene.add(grid)
    draw()
    return () => {
      scene.remove(grid)
      grid.dispose()
    }
  }, [theme])

  const signature = JSON.stringify([model, diff, [...hidden], selected])
  useEffect(() => {
    const { content, draw } = state.current!
    for (const child of [...content.children]) {
      const mesh = child as THREE.Mesh
      mesh.geometry.dispose()
      ;(mesh.material as THREE.Material).dispose()
      content.remove(child)
    }
    const source = (id: string) => (diff?.removed.includes(id) ? before! : model)
    for (const id of [...Object.keys(model.elements), ...(diff?.removed ?? [])]) {
      const from = source(id)
      const el = from.elements[id]
      if (el.type === 'level' || el.type === 'grid' || hidden.has(el.type)) continue
      const mark: Mark = (['added', 'changed', 'removed'] as const).find((k) => diff?.[k].includes(id))
      for (const geometry of shapes(id, el, from, elevations(from))) {
        const ghost = el.type === 'space' || el.type === 'window' || mark === 'removed'
        const material = new THREE.MeshStandardMaterial({
          color: COLOUR[el.type],
          transparent: ghost,
          opacity: ghost ? 0.4 : 1,
          emissive: id === selected ? 0xff5b1f : 0x000000,
          emissiveIntensity: 0.55,
        })
        const mesh = new THREE.Mesh(geometry, material)
        mesh.userData.id = id
        const edges = new THREE.EdgesGeometry(geometry)
        const line = mark
          ? new THREE.LineSegments(edges, new THREE.LineDashedMaterial({ color: MARK[mark], dashSize: mark === 'added' ? 1000 : 0.15, gapSize: mark === 'added' ? 0 : 0.1 }))
          : new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: 0x0f1110 }))
        line.computeLineDistances()
        content.add(mesh, line)
      }
    }
    draw()
  }, [signature]) // eslint-disable-line react-hooks/exhaustive-deps

  const empty = !Object.values(model.elements).some((e) => e.type !== 'level')
  useEffect(() => {
    const { camera, controls, content, draw } = state.current!
    const box = new THREE.Box3().setFromObject(content)
    if (box.isEmpty()) box.set(new THREE.Vector3(0, 0, 0), new THREE.Vector3(8, 6, 3))
    const centre = box.getCenter(new THREE.Vector3())
    const distance = Math.max(box.getSize(new THREE.Vector3()).length(), 4) * 1.6
    const direction = { iso: [1, -1.3, 1], top: [0, -0.001, 1], front: [0, -1, 0], right: [1, 0, 0] }[view]
    camera.position.copy(centre).addScaledVector(new THREE.Vector3(...(direction as [number, number, number])).normalize(), distance)
    controls.target.copy(centre)
    controls.update()
    draw()
  }, [view, fit, empty])

  return <div ref={host} className="viewport" role="img" aria-label="3D view of the model; elements are also listed in the project browser" />
}

import type { FeatureCollection, Feature } from 'geojson'

export const layers = ['parks', 'libraries', 'city'] as const
export type Layer = typeof layers[number]
export type Pin = {lon: number, lat: number}
export type Question = {text: string, library?: string, point?: Pin}
export type Item = Feature & {properties: {
  id: string, name: string, address?: string, park_type?: string, owned_by?: string,
  area_ac?: number, distance_mi?: number
}}
export type Collection = Omit<FeatureCollection, 'features'> & {features: Item[]}
export type Catalog = {
  layers: Record<Layer, Collection>
  manifest: {
    acquired_utc: string, snapshot: string,
    registry: {license: string, vintage: string, layers: Record<Layer, {url: string, limitation: string}>}
    layers: Record<Layer, {kept: number, repaired: number, sha256: string}>
  }
}
export type Result = {
  layer: Layer, explanation: string, stats: {count: number, sum_ac?: number, nearest_mi?: number}
  results: Collection, buffer: FeatureCollection | null,
  plan: Record<string, unknown>, snapshot: string
}

export async function request(path: string, question?: Question) {
  const response = await fetch('/api/' + path, question ? {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(question)
  } : {})
  if (!response.ok) {
    const detail = (await response.json()).detail
    throw Error(typeof detail === 'string' ? detail : 'Check the query and choose a point in Dallas.')
  }
  return response
}

export function save(blob: Blob, ext: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = 'geoagent-dallas.' + ext
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1500)
}

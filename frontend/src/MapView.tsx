import { useEffect, useMemo, useRef, useState } from 'react'
import maplibregl, { type GeoJSONSource, LngLatBounds } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { Crosshair, LocateFixed, X } from 'lucide-react'
import { layers, type Catalog, type Result, type Item, type Layer, type Pin } from './model'
import type { FeatureCollection, Position } from 'geojson'

const empty: FeatureCollection = {type:'FeatureCollection', features:[]}
const labels = {city:'City limits', parks:'Parks', libraries:'Libraries'}
type Props = {
  catalog: Catalog, result?: Result, pin?: Pin, library?: string,
  selected?: Item, inspect: (item?: Item) => void, pick: (point: Pin) => void
}

function bounds(feature: Item) {
  const box = new LngLatBounds()
  function visit(coords: Position | Position[] | Position[][] | Position[][][]) {
    if (typeof coords[0] === 'number') box.extend(coords as [number,number])
    else for (const part of coords) if (Array.isArray(part)) visit(part)
  }
  if ('coordinates' in feature.geometry) visit(feature.geometry.coordinates)
  return box
}

export function MapView(props: Props) {
  const container = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const [ready, setReady] = useState(false)
  const [warning, setWarning] = useState('')
  const [visible, setVisible] = useState({city:true, parks:true, libraries:true})
  const [picking, setPicking] = useState(false)
  const { catalog, result, pin, selected, library } = props
  const home = useMemo(() => {
    const extent = new LngLatBounds()
    for (const feature of catalog.layers.city.features) extent.extend(bounds(feature))
    return extent
  }, [catalog])
  const current = useRef({props, picking})
  current.current = {props, picking}

  useEffect(() => {
    let m: maplibregl.Map
    try {
      m = new maplibregl.Map({
        container:container.current!, bounds:home, fitBoundsOptions:{padding:25},
        attributionControl:false, maxZoom:18, minZoom:8,
        style:{version:8,sources:{streets:{type:'raster',tileSize:256,maxzoom:19,
          tiles:['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
          attribution:'<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>'}},
          layers:[{id:'paper',type:'background',paint:{'background-color':'#e9eeea'}},
            {id:'base',type:'raster',source:'streets',paint:{'raster-saturation':-0.8,'raster-opacity':0.68}}]}
      })
    } catch {
      setWarning('WebGL unavailable. Use the table or enable hardware acceleration.')
      return
    }
    map.current = m
    m.addControl(new maplibregl.NavigationControl({showCompass:false}), 'top-right')
    m.addControl(new maplibregl.ScaleControl({unit:'imperial'}))
    m.on('error', () => setWarning('Some map content could not load. Analysis remains local.'))
    m.on('load', () => {
      for (const id of [...layers,'buffer','pin','selection','anchor']) {
        m.addSource(id,{type:'geojson',data:empty})
      }
      m.addLayer({id:'city',source:'city',type:'line',paint:{
        'line-color':'#456064','line-width':1.8,'line-dasharray':[4,2]}})
      m.addLayer({id:'buffer',source:'buffer',type:'fill',paint:{
        'fill-color':'#4689cd','fill-opacity':0.2,'fill-outline-color':'#2352a4'}})
      m.addLayer({id:'parks',source:'parks',type:'fill',paint:{
        'fill-color':'#30966b','fill-opacity':0.8,'fill-outline-color':'#176546'}})
      m.addLayer({id:'selection-fill',source:'selection',type:'fill',paint:{
        'fill-color':'#ffa733','fill-opacity':0.7}})
      for (const [id,color,radius] of [['libraries','#4057b9',5],['anchor','#122f36',8],
        ['selection','#ed8c1b',8],['pin','#d34936',7]] as const) {
        m.addLayer({id,source:id,type:'circle',filter:['==',['geometry-type'],'Point'],paint:{
          'circle-radius':radius,'circle-color':color,'circle-stroke-color':'white','circle-stroke-width':2}})
      }
      setReady(true)
    })
    m.on('click', e => {
      const {props:p,picking:placing} = current.current
      if (!m.getLayer('parks')) return
      const hit = m.queryRenderedFeatures(e.point,{layers:['parks','libraries','anchor']})[0]
      if (placing || !hit) {
        p.pick({lon:e.lngLat.lng,lat:e.lngLat.lat})
        setPicking(false)
      } else {
        const id = hit.properties.id
        p.inspect(p.result?.results.features.find(f => f.properties.id === id) ??
          p.catalog.layers[hit.layer.id === 'parks' ? 'parks':'libraries'].features.find(f=>f.properties.id===id))
      }
    })
    const observer = new ResizeObserver(() => m.resize())
    observer.observe(container.current!)
    return () => {observer.disconnect(); m.remove()}
  }, [home])

  useEffect(() => {
    const m = map.current
    if (!m || !ready) return
    function set(id:string, data:FeatureCollection) {
      m!.getSource<GeoJSONSource>(id)?.setData(data)
    }
    for (const key of layers) {
      set(key, result?.layer===key ? result.results : catalog.layers[key])
      m.setLayoutProperty(key,'visibility',visible[key]?'visible':'none')
    }
    set('buffer',result?.buffer ?? empty)
    set('pin',pin ? {type:'FeatureCollection',features:[{type:'Feature',properties:{},
      geometry:{type:'Point',coordinates:[pin.lon,pin.lat]}}]} : empty)
    set('anchor',{type:'FeatureCollection',features:catalog.layers.libraries.features.filter(
      f => f.properties.id === library && visible.libraries)})
    set('selection',selected && visible[selected.properties.id.split('-')[0] as Layer] ?
      {type:'FeatureCollection',features:[selected]} : empty)
  }, [catalog, ready, result, visible, selected, pin, library])

  useEffect(() => {
    if (selected && ready) map.current?.fitBounds(bounds(selected),{maxZoom:15,padding:75,duration:450})
  },[selected,ready])
  useEffect(() => {
    if (!result || !ready) return
    setVisible(v=>({...v,[result.layer]:true}))
    map.current?.fitBounds(home,{padding:25,duration:400})
  },[result,ready,home])

  const p = selected?.properties
  return <section className={'map '+(picking?'picking':'')} aria-label="Dallas map">
    <div className="canvas" ref={container}/>
    <div className="mapTools">
      <button aria-pressed={picking} onClick={()=>setPicking(!picking)}><Crosshair/>{picking?'Click on map':'Drop pin'}</button>
      <button title="Fit Dallas" aria-label="Fit Dallas" onClick={()=>map.current?.fitBounds(home,{padding:25})}><LocateFixed/></button>
    </div>
    {warning && <div className="warning" role="alert">{warning}</div>}
    <div className="legend">{layers.map(k=><label key={k}>
      <input type="checkbox" checked={visible[k]} onChange={()=>setVisible({...visible,[k]:!visible[k]})}/>
      <i className={k}/>{labels[k]}</label>)}
      {result?.buffer && <span>◯ Radius</span>}
    </div>
    {p && <aside className="feature"><button aria-label="Close inspection" onClick={()=>props.inspect()}><X/></button>
      <small>{p.id}</small><strong>{p.name}</strong>
      <div>{[p.address,p.park_type,p.owned_by].filter(Boolean).join(' · ')}</div>
      {p.area_ac!=null && <div>{p.area_ac.toFixed(2)} acres</div>}
      {p.distance_mi!=null && <div>{p.distance_mi.toFixed(3)} mi</div>}</aside>}
    <div className="attribution">City of Dallas GIS · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></div>
  </section>
}

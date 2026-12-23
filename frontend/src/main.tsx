import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowUpRight, Play, Trees, Library, Radius, ListOrdered, MapPin, Layers3, Download,
  Table2, BookOpen, ChevronRight, ScanLine } from 'lucide-react'
import { MapView } from './MapView'
import { layers, request, save, type Item, type Result, type Catalog, type Question, type Pin } from './model'
import './style.css'

const examples = [
  ['Display public parks in Dallas', Trees],
  ['Libraries within one mile of a park', Library],
  ['Parks within two miles of the selected library', Radius],
  ['Five nearest libraries to the map pin', MapPin],
  ['Count parks within Dallas', ListOrdered]
] as const

function Sources({catalog,result}:{catalog:Catalog,result:Result}) {
  const m = catalog.manifest
  return <article>
    <b>{result.explanation}</b>
    <p>Dallas covers each library point and each park’s interior point, including the boundary.
      Whole park polygons are retained. Acres sum individual records and may overlap.
      Distances use UTM 14N (EPSG:32614), 1 mi = 1,609.344 m.
      Inside a park or on its edge means zero distance. No walking routes or entrance checks.</p>
    <p>City of Dallas GIS · {m.acquired_utc.slice(0,10)} · {m.snapshot}. {m.registry.vintage} {m.registry.license}</p>
    {layers.map(k=><div key={k}><a href={m.registry.layers[k].url} target="_blank" rel="noreferrer">
      {k} ↗</a> · {m.layers[k].kept} retained, {m.layers[k].repaired} repaired.
      {' '}{m.registry.layers[k].limitation}</div>)}
    <p>Plan <code>{JSON.stringify(result.plan)}</code></p>
  </article>
}

function App() {
  const [catalog,setCatalog] = useState<Catalog>()
  const [text,setText] = useState<string>(examples[0][0])
  const [library,setLibrary] = useState('')
  const [pin,setPin] = useState<Pin>()
  const [selected,select] = useState<Item>()
  const [run,setRun] = useState<{question:Question,result:Result}>()
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [method,setMethod] = useState(false)
  const [filter,setFilter] = useState('')
  const result = run?.result

  async function analyze(input:string) {
    setBusy(true)
    setError('')
    const question = {text:input,library:library||undefined,point:pin}
    try {
      const data: Result = await (await request('query',question)).json()
      setRun({result:data,question})
      select(undefined)
      setFilter('')
      setMethod(false)
    } catch(e) {
      setError((e as Error).message)
      setRun(undefined)
    } finally { setBusy(false) }
  }

  useEffect(()=>{
    request('catalog').then(r=>r.json()).then((c:Catalog)=>{
      setCatalog(c)
      return analyze(examples[0][0])
    }).catch(()=>setError('Cannot load Dallas data. Run setup.ps1 -Refresh and restart.'))
  },[])

  function inspect(f?:Item) {
    select(f)
    if (f?.properties.id.startsWith('libraries-')) setLibrary(f.properties.id)
  }

  async function downloadCSV() {
    if (!run) return
    try {save(await (await request('csv',run.question)).blob(),'csv')}
    catch {setError('CSV export failed. Check the local server.')}
  }

  const rows = result?.results.features.filter(f=>f.properties.name.toLowerCase().includes(filter.toLowerCase()))
  const sites = catalog?.layers.libraries.features.slice().sort((a,b)=>a.properties.name.localeCompare(b.properties.name))
  const moved = run && ((result?.plan.op==='nearest' && run.question.point!==pin) ||
    (result?.plan.op==='parks_near_library' && run.question.library!==library))
  return <>
    <header><span className="brand"><Layers3/>GeoAgent</span><span className="place"><MapPin/>Dallas, TX</span>
      <span className="local"><i/>Local analysis</span></header>
    <main>
      <section className="panel">
        <div className="eyebrow"><ScanLine/> Query workspace</div>
        <h1>Explore Dallas</h1>
        <form onSubmit={e=>{e.preventDefault(); void analyze(text)}}>
          <textarea aria-label="Spatial question" required maxLength={180} value={text}
            onChange={e=>setText(e.target.value)}/>
          <button className="primary" disabled={!catalog||busy}><Play size={16}/>{busy?'Analyzing…':'Run analysis'}</button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
        <h2>Suggested queries</h2>
        {examples.map(([q,Icon])=><button key={q} className="example" disabled={!catalog||busy}
          onClick={()=>{setText(q);void analyze(q)}}><Icon/><span>{q}</span><ArrowUpRight/></button>)}
        <h2>Reference features</h2>
        <label htmlFor="library">Library</label>
        <select id="library" value={library} onChange={e=>{
          setLibrary(e.target.value);select(sites?.find(f=>f.properties.id===e.target.value))
        }}><option value="">Choose a library</option>
          {sites?.map(({properties:p})=><option key={p.id} value={p.id}>{p.name}</option>)}</select>
        <div className="coords"><MapPin/>{pin ? pin.lat.toFixed(5)+', '+pin.lon.toFixed(5) : 'Drop a pin to set a location'}</div>
        <p className="note">Distances are straight-line miles. Select a feature on the map or in the table to inspect it.</p>
      </section>
      <section className="work">
        {catalog ? <MapView catalog={catalog} result={result} selected={selected} inspect={inspect}
          pin={pin} library={library} pick={p=>{setPin(p);select(undefined)}}/> :
          <div className="pending">{error?'Data unavailable':'Loading Dallas layers…'}</div>}
        <section className="output" aria-live="polite">
          {result && run ? <>
            <div className="summary"><b>{result.stats.count} {result.layer}</b>
              {result.stats.sum_ac!=null && <span>{result.stats.sum_ac.toLocaleString()} total acres</span>}
              {result.stats.nearest_mi!=null && <span>{result.stats.nearest_mi.toFixed(3)} mi nearest</span>}
              <div className="downloads">
                <button onClick={()=>save(new Blob([JSON.stringify(result.results)],{type:'application/geo+json'}),'geojson')}><Download/>GeoJSON</button>
                <button onClick={downloadCSV}><Download/>CSV</button>
              </div>
            </div>
            <div className="caption">{moved?'Reference changed. Run again to update. ':''}{result.explanation}</div>
            <div className="tabs">
              <button aria-pressed={!method} onClick={()=>setMethod(false)}><Table2/>Results</button>
              <button aria-pressed={method} onClick={()=>setMethod(true)}><BookOpen/>Method & sources</button>
              {!method && <input placeholder="Filter rows…" aria-label="Filter rows" value={filter} onChange={e=>setFilter(e.target.value)}/>}
            </div>
            <div className="scroll">{method ? <Sources catalog={catalog!} result={result}/> :
              rows?.length ? <table><thead><tr><th>Feature</th><th>Address</th><th>Acres</th><th>Miles</th></tr></thead>
                <tbody>{rows.map(f=><tr key={f.properties.id} onClick={()=>inspect(f)}>
                  <td><button>{f.properties.name}<ChevronRight/></button></td><td>{f.properties.address||'—'}</td>
                  <td>{f.properties.area_ac?.toFixed(2)??'—'}</td><td>{f.properties.distance_mi?.toFixed(3)??'—'}</td>
                </tr>)}</tbody></table> : <p className="pending">No matching records. Try a different name or radius.</p>}</div>
          </> : <div className="pending">{busy?'Running analysis…':'Choose a supported query to see results.'}</div>}
        </section>
      </section>
    </main>
  </>
}

createRoot(document.getElementById('root')!).render(<App/>)

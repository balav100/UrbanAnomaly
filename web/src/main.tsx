import {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {
  Activity, ArrowDownToLine, ArrowRight, ArrowUpRight, CalendarDays, ChartNoAxesCombined,
  Crosshair, Database, FileUp, Info, Layers3, MapPin, RotateCcw, Waves,
} from 'lucide-react';
import {date, labels, number, run, type Result} from './api';
import {StationMap} from './StationMap';
import './style.css';

function Overview() {
  return <main className="shell overview" id="main">
    <div className="overview-intro">
      <div className="overview-copy">
      <span className="eyebrow"><Crosshair size={15} /> Urban sensor analysis</span>
      <h1>When the city<br />breaks its pattern<span>.</span></h1>
      <p>Align air quality, weather, traffic and mobility feeds, then find which locations and hours deviate from their earlier readings.</p>
      <a className="button primary" href="#workspace">Explore the workspace <ArrowRight size={18} /></a>
      </div>
      <a className="overview-preview" href="#workspace" aria-label="Open the UrbanAnomaly workspace"><img src="/workspace-preview.png" alt="UrbanAnomaly workspace showing the Beijing monitoring map and flagged readings" /></a>
    </div>
    <div className="overview-features">
      <section><Layers3/><h2>Align city feeds</h2><p>Join UTC hours by station and inspect coverage before interpreting signals.</p></section>
      <section><Activity/><h2>Score unusual readings</h2><p>Compare later observations with a chronological Isolation Forest baseline.</p></section>
      <section><MapPin/><h2>Follow the evidence</h2><p>Trace each flagged reading to its station, observed values and baseline medians.</p></section>
    </div>
  </main>;
}

function Results({result, sample}: {result: Result; sample: boolean}) {
  const [station, setStation] = useState('');
  const [tab, setTab] = useState<'events' | 'correlations' | 'quality'>('events');
  const selected = result.stations.find(item => item.name === station);
  const events = result.events.filter(item => !station || item.station === station);
  const max = Math.max(...result.timeline.map(day => day.alerts), 1);
  return <>
    <div className="metrics">
      {[
        {icon: MapPin, label: 'Monitoring locations', value: result.stations.length, note: sample ? 'Beijing, China' : 'Unique station identifiers'},
        {icon: Database, label: 'Aligned observations', value: result.quality.aligned_rows, note: `${number.format(result.scored_rows)} later readings scored`},
        {icon: Activity, label: 'Flagged observations', value: result.alert_count, note: `Score above ${result.threshold.toFixed(3)}`},
        {icon: Layers3, label: 'Measured variables', value: Object.keys(result.quality.coverage).length, note: 'Variables with recorded observations'},
      ].map(({icon: Icon, label, value, note}) => <section className="metric" key={label}>
        <div><Icon size={16}/><span>{label}</span></div><strong>{number.format(value)}</strong><small>{note}</small>
      </section>)}
    </div>
    <div className="panel-grid">
      <section className="panel map-panel">
        <div className="panel-head"><div><h2>Monitoring map</h2><p>{sample ? 'Approximate monitoring area locations' : 'Locations from the uploaded station coordinates'}</p></div><span className="legend"><i/> Flagged</span></div>
        <StationMap stations={result.stations} selected={station} onSelect={setStation}/>
        <div className="map-foot">
          <label htmlFor="station">Filter evidence by station</label>
          <select id="station" value={station} onChange={event => setStation(event.target.value)}>
            <option value="">All stations</option>
            {result.stations.map(item => <option key={item.name}>{item.name}</option>)}
          </select>
        </div>
      </section>
      <section className="panel timeline-panel">
        <div className="panel-head"><div><h2>Signal activity</h2><p>Flagged readings by UTC day</p></div><Waves size={20}/></div>
        <div className="bars" aria-label="Daily flagged readings">
          {result.timeline.map(day => <div className="bar-column" key={day.timestamp} title={`${date(day.timestamp)}: ${day.alerts} flagged of ${day.scored}`}>
            <span>{day.alerts}</span><div className="bar" style={{height: `${Math.max(day.alerts / max * 105, 3)}px`}}/><small>{date(day.timestamp).slice(0, 2).trim()}</small>
          </div>)}
        </div>
        <div className="timeline-details">
          <span><b>Earlier baseline</b>{number.format(result.baseline_rows)} observations</span>
          <span><b>Evaluation starts</b>{date(result.baseline_end, true)} UTC</span>
          <span><b>Later readings excluded</b>{number.format(result.excluded_later)}</span>
        </div>
      </section>
    </div>
    <section className="panel evidence">
      <div className="panel-head"><div><h2>Analysis evidence</h2><p>{selected ? `${selected.name} · ${selected.alerts} flagged of ${selected.scored} scored` : 'Readings, associations and coverage checks'}</p></div><ChartNoAxesCombined size={20}/></div>
      <div className="tabs" aria-label="Evidence views">
        <button type="button" aria-pressed={tab === 'events'} onClick={() => setTab('events')}>Flagged readings</button>
        <button type="button" aria-pressed={tab === 'correlations'} onClick={() => setTab('correlations')}>Associations</button>
        <button type="button" aria-pressed={tab === 'quality'} onClick={() => setTab('quality')}>Data quality</button>
      </div>
      {tab === 'events' && <>
        <p className="table-note">Top {number.format(events.length)} displayed. Deviations describe the readings relative to each station’s baseline, in robust scale units.</p>
        {events.length ? <div className="table-scroll"><table>
          <thead><tr><th>Station</th><th>Hour (UTC)</th><th>Score</th><th>Profile</th><th>Leading deviations · observed vs. baseline</th></tr></thead>
          <tbody>{events.map(item => <tr key={item.station + item.timestamp}>
            <th scope="row">{item.station}</th><td>{date(item.timestamp, true)}</td><td>{item.score.toFixed(3)}</td><td>{item.profile}</td>
            <td>{item.drivers.map(driver => `${labels[driver.metric]} ${driver.value} vs. ${driver.baseline} (${driver.deviation > 0 ? '+' : ''}${driver.deviation})`).join(' · ')}</td>
          </tr>)}</tbody>
        </table></div> : <p className="table-note">No displayed flagged readings match this selection.</p>}
      </>}
      {tab === 'correlations' && <>
        <p className="table-note">Pooled, station-centered Spearman associations across the later window. Paired observations may be temporally dependent. Associations support exploratory follow-up.</p>
        {result.correlations.length ? <div className="table-scroll"><table>
          <thead><tr><th>Variable pair</th><th>Spearman ρ</th><th>Paired readings</th></tr></thead>
          <tbody>{result.correlations.map(item => <tr key={item.left + item.right}><th scope="row">{labels[item.left]} / {labels[item.right]}</th><td>{item.rho}</td><td>{item.n}</td></tr>)}</tbody>
        </table></div> : <p className="table-note">No variable pairs have at least 20 valid overlapping readings with variation.</p>}
      </>}
      {tab === 'quality' && <>
        <p className="table-note">{number.format(result.quality.input_rows)} input rows · {number.format(result.quality.merged_rows)} merged at matching UTC hours · {number.format(result.quality.aligned_rows)} aligned.</p>
        <div className="table-scroll"><table><thead><tr><th>Variable</th><th>Observed</th><th>Missing</th></tr></thead>
          <tbody>{Object.entries(result.quality.coverage).map(([key, count]) => <tr key={key}><th scope="row">{labels[key]}</th><td>{number.format(count)}</td><td>{number.format(result.quality.aligned_rows - count)}</td></tr>)}</tbody>
        </table></div>
      </>}
    </section>
  </>;
}

function Workspace() {
  const [files, setFiles] = useState<File[]>([]);
  const [rate, setRate] = useState('0.05');
  const [result, setResult] = useState<Result>();
  const [sample, setSample] = useState(true);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  const controller = useRef<AbortController | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function load(selected: File[], sensitivity: string) {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setBusy(true);
    setError('');
    try {
      const output = await run(sensitivity, selected, current.signal);
      setResult(output);
      setSample(!selected.length);
      setVersion(previous => previous + 1);
    } catch (failure) {
      if (!current.signal.aborted) setError(failure instanceof Error ? failure.message : 'The analysis failed.');
    } finally {
      if (!current.signal.aborted) setBusy(false);
    }
  }

  useEffect(() => {
    void load([], '0.05');
    return () => controller.current?.abort();
  }, []);

  function reset() {
    setFiles([]);
    if (fileInput.current) fileInput.current.value = '';
    void load([], rate);
  }

  function download() {
    if (!result) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], {type: 'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'urbananomaly-analysis.json';
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <main className="shell" id="main">
    <header className="workspace-head">
      <div><div className="eyebrow"><Crosshair size={15}/> City monitoring workspace</div>
        <h1>Urban signals<span>.</span></h1>
        <p>Find unusual readings across aligned city sensor feeds.</p>
      </div>
      {result && <button className="button secondary" onClick={download}><ArrowDownToLine size={17}/> Export analysis</button>}
    </header>
    <section className="dataset" aria-label="Analysis settings">
      <div className="dataset-title"><div className="dataset-icon"><Layers3 size={22}/></div><div>
        <strong>{sample ? 'Beijing air & weather' : 'Uploaded observations'}</strong>
        <small>{result ? <><CalendarDays size={13}/> {date(result.observed_from)} – {date(result.observed_to)} · UTC</> : 'UCI Beijing Multi-Site Air Quality Data'}</small>
      </div></div>
      <div className="controls">
        <label className="sensitivity">Sensitivity <select value={rate} onChange={event => setRate(event.target.value)} disabled={busy}>
          <option value="0.01">Low</option><option value="0.05">Balanced</option><option value="0.12">High</option>
        </select></label>
        <button className="button secondary" disabled={busy} onClick={() => fileInput.current?.click()}><FileUp size={17}/> Add CSVs</button>
        <input ref={fileInput} type="file" className="sr-only" tabIndex={-1} aria-label="Choose CSV feeds" accept=".csv,text/csv" multiple onChange={event => setFiles(Array.from(event.target.files || []))}/>
        <button className="button primary" disabled={busy} onClick={() => void load(files, rate)}>Run analysis <ArrowRight size={16}/></button>
      </div>
    </section>
    <div className="data-links">
      <a href="/api/sample.csv">Download sample CSV <ArrowUpRight size={13}/></a>
      <a href="https://doi.org/10.24432/C5RK5G">Dataset source <ArrowUpRight size={13}/></a>
      {(!sample || files.length > 0) && <button onClick={reset} disabled={busy}><RotateCcw size={13}/> Restore sample</button>}
    </div>
    {files.length > 0 && <p role="status" className="message">Selected: {files.map(file => file.name).join(', ')}</p>}
    <details className="input-help"><summary><Info size={15}/> CSV format and model notes</summary>
      <p>Each feed needs <code>timestamp</code>, <code>station</code> and one or more of <code>pm25</code>, <code>temperature</code>, <code>wind</code>, <code>rain</code>, <code>traffic</code> or <code>mobility</code>. Use ISO timestamps with offsets and consistent units per metric. Supply optional <code>latitude</code> and <code>longitude</code> as a stable pair. The analyzer joins station-hour records in UTC and rejects conflicting values.</p>
      <p>Use at least 48 distinct hours and at most four files, 25,000 rows and 2 MB combined. Sensitivity sets the upper-tail fraction of baseline scores used to choose the flag threshold.</p>
    </details>
    {busy && <p role="status" className="message"><Activity size={17}/> Analyzing sensor readings…</p>}
    {error && <p role="alert" className="message error">{error}</p>}
    {result && <Results key={version} result={result} sample={sample}/>}
  </main>;
}

function App() {
  const [overview, setOverview] = useState(location.hash === '#overview');
  useEffect(() => {
    const sync = () => { setOverview(location.hash === '#overview'); window.scrollTo(0, 0); };
    window.addEventListener('hashchange', sync);
    return () => window.removeEventListener('hashchange', sync);
  }, []);
  return <>
    <a href="#main" className="skip">Skip to content</a>
    <nav className="nav"><div className="shell nav-inner">
      <a className="brand" href="#overview"><img src="/logo.svg" alt="" width="36" height="36"/>Urban<strong>Anomaly</strong></a>
      <div className="navigation"><a aria-current={overview ? 'page' : undefined} href="#overview">Overview</a>
        <a aria-current={!overview ? 'page' : undefined} href="#workspace">Workspace</a></div>
      <a className="api-link" href="/docs">API docs <ArrowUpRight size={14}/></a>
    </div></nav>
    {overview ? <Overview/> : <Workspace/>}
    <footer className="shell footer"><span>UrbanAnomaly</span><span>Hourly observations · UTC</span></footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<App/>);

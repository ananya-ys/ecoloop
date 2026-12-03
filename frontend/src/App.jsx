import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  BarChart3,
  Boxes,
  CheckCircle2,
  ClipboardList,
  ImageUp,
  Leaf,
  LogOut,
  PlusCircle,
  Recycle,
  RefreshCw,
  Route as RouteIcon,
  Truck,
  Users,
} from 'lucide-react';

const API_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8001').replace(/\/$/, '');
const API = `${API_BASE}/api/v1`;
const CATEGORIES = ['paper', 'cardboard', 'plastic', 'glass', 'metal', 'organic', 'trash'];
const canOperate = (role) => ['admin', 'operator'].includes(role);
const canForecast = (role) => ['admin', 'operator', 'analyst'].includes(role);
const canManageStakeholders = (role) => ['admin', 'operator', 'stakeholder'].includes(role);
const INITIAL_AUTH = { email: '', password: '', full_name: '', role: 'operator' };

function describeError(error) {
  const value = error?.message ?? 'An unknown request error occurred.';
  if (typeof value === 'string') return value;
  try { return JSON.stringify(value); } catch { return String(value); }
}

async function request(path, token, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(`${API}${path}`, { ...options, headers });
  } catch {
    throw new Error(`Cannot reach ECO-LOOP API at ${API_BASE}. Check that Docker services are running and open http://localhost:8001/health.`);
  }

  const data = await response.json().catch(() => ({ detail: `Server returned a non-JSON response (${response.status}).` }));
  if (!response.ok) {
    const detail = data?.detail;
    if (typeof detail === 'string') throw new Error(detail);
    if (detail) throw new Error(JSON.stringify(detail));
    throw new Error(`Request failed with HTTP ${response.status}.`);
  }
  return data;
}

function PanelHeading({ eyebrow, title, icon: Icon }) {
  return (
    <div className="panel-heading">
      <div><p className="eyebrow">{eyebrow}</p><h2>{title}</h2></div>
      <Icon size={20} aria-hidden="true" />
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('ecoloop_token') || '');
  const [user, setUser] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [records, setRecords] = useState([]);
  const [forecasts, setForecasts] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [points, setPoints] = useState([]);
  const [stakeholders, setStakeholders] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [recoveries, setRecoveries] = useState([]);
  const [authMode, setAuthMode] = useState('login');
  const [auth, setAuth] = useState(INITIAL_AUTH);
  const [scope, setScope] = useState('north');
  const [quantity, setQuantity] = useState('25');
  const [category, setCategory] = useState('cardboard');
  const [file, setFile] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [activeSection, setActiveSection] = useState('overview');
  const [pointForm, setPointForm] = useState({
    name: 'New Collection Point', latitude: '12.9716', longitude: '77.5946', capacity_kg: '300', service_minutes: '15',
  });
  const [stakeholderForm, setStakeholderForm] = useState({
    name: 'Local Cardboard Recycler', stakeholder_type: 'recycler', category: 'cardboard', capacity_kg: '1000', latitude: '12.955', longitude: '77.615',
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  function logout() {
    localStorage.removeItem('ecoloop_token');
    setToken('');
    setUser(null);
    setDashboard(null);
    setRecords([]);
    setForecasts([]);
    setSchedules([]);
    setPoints([]);
    setStakeholders([]);
    setRoutes([]);
    setRecoveries([]);
    setPrediction(null);
  }

  async function refresh() {
    if (!token) return;
    try {
      const [dashboardData, recordsData, forecastData, scheduleData, userData, pointsData, stakeholdersData, routesData, recoveriesData] = await Promise.all([
        request('/dashboard', token),
        request('/waste-records?limit=30', token),
        request('/forecasts?limit=100', token),
        request('/schedules', token),
        request('/auth/me', token),
        request('/collection-points', token),
        request('/stakeholders', token),
        request('/routes', token),
        request('/recovery', token),
      ]);
      setDashboard(dashboardData);
      setRecords(recordsData);
      setForecasts(forecastData);
      setSchedules(scheduleData);
      setUser(userData);
      setPoints(pointsData);
      setStakeholders(stakeholdersData);
      setRoutes(routesData);
      setRecoveries(recoveriesData);
      setError('');
    } catch (requestError) {
      setError(describeError(requestError));
      const detail = String(requestError?.message || '').toLowerCase();
      if (detail.includes('token') || detail.includes('unauthorized')) logout();
      throw requestError;
    }
  }

  useEffect(() => {
    if (token) refresh().catch(() => {});
  }, [token]); // Refresh after login and on a saved-session reload.

  async function run(action) {
    setBusy(true);
    setError('');
    setMessage('');
    try {
      await action();
      await refresh();
    } catch (requestError) {
      setError(describeError(requestError));
    } finally {
      setBusy(false);
    }
  }

  async function authenticate(event) {
    event.preventDefault();
    await run(async () => {
      const registering = authMode === 'register';
      const path = registering ? '/auth/register' : '/auth/login';
      const body = registering ? auth : { email: auth.email, password: auth.password };
      const data = await request(path, '', { method: 'POST', body: JSON.stringify(body) });
      if (registering) {
        setAuthMode('login');
        setMessage('Account created. Sign in with the same email and password.');
      } else {
        localStorage.setItem('ecoloop_token', data.access_token);
        setToken(data.access_token);
        setUser(data.user);
        setMessage('Signed in successfully.');
      }
    });
  }

  async function addRecord(event) {
    event.preventDefault();
    await run(async () => {
      await request('/waste-records', token, {
        method: 'POST',
        body: JSON.stringify({ scope, category, quantity_kg: Number(quantity) }),
      });
      setMessage('Waste observation saved to the database.');
    });
  }

  async function addPoint(event) {
    event.preventDefault();
    await run(async () => {
      const body = {
        ...pointForm,
        latitude: Number(pointForm.latitude),
        longitude: Number(pointForm.longitude),
        capacity_kg: Number(pointForm.capacity_kg),
        service_minutes: Number(pointForm.service_minutes),
      };
      await request('/collection-points', token, { method: 'POST', body: JSON.stringify(body) });
      setMessage('Collection point created.');
    });
  }

  async function addStakeholder(event) {
    event.preventDefault();
    await run(async () => {
      const body = {
        name: stakeholderForm.name,
        stakeholder_type: stakeholderForm.stakeholder_type,
        accepted_categories: [stakeholderForm.category],
        capacity_kg: Number(stakeholderForm.capacity_kg),
        latitude: stakeholderForm.latitude === '' ? null : Number(stakeholderForm.latitude),
        longitude: stakeholderForm.longitude === '' ? null : Number(stakeholderForm.longitude),
      };
      await request('/stakeholders', token, { method: 'POST', body: JSON.stringify(body) });
      setMessage('Recovery stakeholder added. This is a potential partner record, not a verified commercial commitment.');
    });
  }

  async function generateForecast() {
    await run(async () => {
      const data = await request('/forecasts', token, {
        method: 'POST',
        body: JSON.stringify({ scope, horizon_days: 7, category }),
      });
      setMessage(`${data.length} forecast day(s) generated and saved for ${scope}/${category}.`);
    });
  }

  async function createSchedule() {
    await run(async () => {
      const selected = forecasts
        .filter((item) => item.scope === scope && item.category === category)
        .sort((a, b) => new Date(a.target_date) - new Date(b.target_date))
        .slice(0, 7)
        .map((item) => item.id);
      if (!selected.length) throw new Error(`Generate a forecast for ${scope}/${category} first. No matching forecast rows are currently loaded.`);
      const data = await request('/schedules', token, {
        method: 'POST',
        body: JSON.stringify({ scope, forecast_ids: selected }),
      });
      setMessage(`${data.length} collection job(s) created. Review the planned quantities and capacities before use.`);
    });
  }

  async function optimizeRoute() {
    await run(async () => {
      const activePointIds = new Set(
  points
    .filter((point) => point.active !== false)
    .map((point) => Number(point.id))
);

const selected = schedules
  .filter(
    (item) =>
      item.status === 'planned' &&
      activePointIds.has(Number(item.collection_point_id))
  )
  .slice(0, 100)
  .map((item) => item.id);
      if (!selected.length) throw new Error('Create collection schedules first, then optimize their route.');
      const data = await request('/routes', token, {
        method: 'POST',
        body: JSON.stringify({ schedule_ids: selected, start_latitude: 12.9716, start_longitude: 77.5946 }),
      });
      setMessage(
        `Route ${data.id} created with ${data.stop_order.length} stop(s). ` +
        (data.distance_km == null
          ? 'OSRM road metrics are unavailable; fallback stop order was saved.'
          : `Estimated road distance ${data.distance_km} km and duration ${data.duration_minutes} minutes.`),
      );
    });
  }

  async function classifyImage() {
    if (!file) {
      setError('Choose a JPEG, PNG, or WebP image first.');
      return;
    }
    await run(async () => {
      const form = new FormData();
      form.append('file', file);
      form.append('scope', scope);
      form.append('quantity_kg', quantity);
      const data = await request(
        `/classification?scope=${encodeURIComponent(scope)}&quantity_kg=${encodeURIComponent(quantity)}`,
        token,
        { method: 'POST', body: form },
      );
      setPrediction(data);
      setMessage(`Prediction saved: ${data.category}. Check the score and review note before relying on it.`);
    });
  }

  async function createRecovery(recordId) {
    await run(async () => {
      const recommendation = await request(`/recovery/${recordId}`, token, { method: 'POST' });
      const matching = await request(`/matching/${recommendation.id}`, token, { method: 'POST' });
      setMessage(`Recovery pathway: ${recommendation.pathway}. Potential stakeholder matches: ${matching.matches.length}. No transaction is implied.`);
    });
  }

  function navigate(section) {
    setActiveSection(section);
    document.getElementById(section)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  if (!token) {
    return (
      <main className="auth-shell">
        <section className="auth-card">
          <div className="brand-mark"><Leaf size={30} /></div>
          <p className="eyebrow">SMART WASTE · CIRCULAR SYSTEMS</p>
          <h1>Make waste data <em>actionable.</em></h1>
          <p className="muted">ECO-LOOP connects waste observations, forecasts, collection planning, routing, and resource-recovery suggestions in one local workspace.</p>
          <form onSubmit={authenticate} className="stack">
            <h2>{authMode === 'login' ? 'Welcome back' : 'Create local account'}</h2>
            {authMode === 'register' && (
              <input required minLength="2" maxLength="120" placeholder="Full name" value={auth.full_name} onChange={(event) => setAuth({ ...auth, full_name: event.target.value })} />
            )}
            <input required type="email" placeholder="Email" value={auth.email} onChange={(event) => setAuth({ ...auth, email: event.target.value })} />
            <input required minLength="10" maxLength="72" type="password" placeholder="Password (10–72 characters)" value={auth.password} onChange={(event) => setAuth({ ...auth, password: event.target.value })} />
            {authMode === 'register' && (
              <select value={auth.role} onChange={(event) => setAuth({ ...auth, role: event.target.value })} aria-label="Account role">
                <option value="operator">Operator</option>
                <option value="analyst">Analyst</option>
                <option value="stakeholder">Stakeholder</option>
              </select>
            )}
            <button type="submit" disabled={busy}>{busy ? 'Working…' : authMode === 'login' ? 'Sign in' : 'Create account'}</button>
            <button type="button" className="link-button" onClick={() => { setAuthMode(authMode === 'login' ? 'register' : 'login'); setError(''); setMessage(''); }}>
              {authMode === 'login' ? 'Need an account? Register' : 'Already registered? Sign in'}
            </button>
            {error && <p className="error notice">{error}</p>}
            {message && <p className="success notice">{message}</p>}
          </form>
          <p className="tiny">Demo dataset is synthetic. Image classifications and forecasts require validation before operational use.</p>
        </section>
      </main>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark small"><Leaf size={22} /></div><div><strong>ECO-LOOP</strong><span>Circular operations</span></div></div>
        <div className="side-label">WORKSPACE</div>
        <button type="button" className={`nav ${activeSection === 'overview' ? 'active' : ''}`} onClick={() => navigate('overview')}><BarChart3 size={18} /> Overview</button>
        <button type="button" className={`nav ${activeSection === 'waste-intelligence' ? 'active' : ''}`} onClick={() => navigate('waste-intelligence')}><Recycle size={18} /> Waste intelligence</button>
        <button type="button" className={`nav ${activeSection === 'collection-planning' ? 'active' : ''}`} onClick={() => navigate('collection-planning')}><Truck size={18} /> Collection planning</button>
        <button type="button" className={`nav ${activeSection === 'routing-recovery' ? 'active' : ''}`} onClick={() => navigate('routing-recovery')}><RouteIcon size={18} /> Routing & recovery</button>
        <button type="button" className={`nav ${activeSection === 'partners' ? 'active' : ''}`} onClick={() => navigate('partners')}><Users size={18} /> Recovery partners</button>
        <div className="sidebar-bottom">
          <div className="user-chip"><div className="avatar">{user?.full_name?.[0] || 'E'}</div><div><strong>{user?.full_name || 'ECO-LOOP user'}</strong><span>{user?.role || 'Local workspace'}</span></div><button className="icon-button" onClick={logout} title="Sign out" aria-label="Sign out"><LogOut size={16} /></button></div>
          <p className="tiny">Local environment · No cloud deployment</p>
        </div>
      </aside>

      <main className="main">
        <header className="topbar" id="overview">
          <div><p className="eyebrow">OPERATIONS OVERVIEW</p><h1>Waste to resource, <em>step by step.</em></h1></div>
          <button type="button" className="secondary" onClick={() => run(async () => { setMessage('Data refreshed from the API.'); })} disabled={busy}><RefreshCw size={16} /> Refresh data</button>
        </header>

        {error && <div className="notice error" role="alert"><AlertTriangle size={17} /> <span>{error}</span><button className="close" onClick={() => setError('')} aria-label="Dismiss error">×</button></div>}
        {message && <div className="notice success" role="status"><CheckCircle2 size={17} /><span>{message}</span><button className="close" onClick={() => setMessage('')} aria-label="Dismiss message">×</button></div>}

        <section className="metric-grid">
          {[
            [Recycle, 'Waste observations', dashboard?.metrics?.waste_records ?? '—'],
            [Boxes, 'Observed waste', `${dashboard?.metrics?.observed_waste_kg ?? '—'} kg`],
            [BarChart3, 'Forecasts saved', dashboard?.metrics?.forecasts ?? '—'],
            [Truck, 'Planned collections', dashboard?.metrics?.planned_collections ?? '—'],
          ].map(([Icon, label, value]) => (
            <article className="metric" key={label}><div className="metric-icon"><Icon size={18} /></div><span>{label}</span><strong>{value}</strong><small>Computed from persisted records</small></article>
          ))}
        </section>

        <div className="content-grid">
          <section className="panel" id="waste-intelligence">
            <PanelHeading eyebrow="PHASE 2–4" title="Record waste & classify" icon={Recycle} />
            <form onSubmit={addRecord} className="form-grid">
              <label>Scope / area<input value={scope} onChange={(event) => setScope(event.target.value)} required maxLength="120" /></label>
              <label>Category<select value={category} onChange={(event) => setCategory(event.target.value)}>{CATEGORIES.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
              <label>Quantity (kg)<input type="number" min="0.01" max="1000000" step="0.01" value={quantity} onChange={(event) => setQuantity(event.target.value)} required /></label>
              <button type="submit" disabled={busy}><PlusCircle size={16} /> Save observation</button>
            </form>
            <div className="upload-box">
              <div className="upload-title"><ImageUp size={18} /><strong>Image classification</strong></div>
              <p>JPEG, PNG, or WebP · max 8 MB · TrashNet image-classification model. Image category is predicted independently of the manual category selector.</p>
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => setFile(event.target.files?.[0] || null)} aria-label="Select waste image" />
              <button type="button" className="secondary" disabled={busy || !file} onClick={classifyImage}>Classify image</button>
            </div>
            {prediction && (
              <div className="prediction-card">
                <div className="panel-heading"><div><p className="eyebrow">LATEST PREDICTION</p><h2>{prediction.category}</h2></div><span className="pill">Relative score {Number(prediction.confidence).toFixed(3)}</span></div>
                <p className="muted">{prediction.segregation_type}: {prediction.segregation_instructions}</p>
                <p className="tiny">{prediction.quality_note}</p>
                {prediction.category_scores && <div className="score-grid">{Object.entries(prediction.category_scores).map(([label, score]) => <div className="score-row" key={label}><span>{label}</span><strong>{Number(score).toFixed(3)}</strong></div>)}</div>}
              </div>
            )}
          </section>

          <section className="panel" id="collection-planning">
            <PanelHeading eyebrow="PHASE 5–6" title="Forecast & schedule" icon={Truck} />
            <p className="muted">Generate a seven-day forecast from stored observations, create capacity-aware collection jobs, and then plan a route.</p>
            <div className="mini-stat"><span>Forecast rows loaded</span><strong>{forecasts.length}</strong></div>
            <div className="mini-stat"><span>Collection jobs</span><strong>{schedules.length}</strong></div>
            <div className="mini-stat"><span>Active collection points</span><strong>{points.length}</strong></div>
            <div className="button-row">
              <button type="button" onClick={generateForecast} disabled={busy || !canForecast(user?.role)} title={!canForecast(user?.role) ? 'Forecast permission required' : undefined}>Generate forecast</button>
              <button type="button" className="secondary" onClick={createSchedule} disabled={busy || !canOperate(user?.role)} title={!canOperate(user?.role) ? 'Operator permission required' : undefined}>Create schedule</button>
              <button type="button" className="secondary" onClick={optimizeRoute} disabled={busy || !canOperate(user?.role)} title={!canOperate(user?.role) ? 'Operator permission required' : undefined}>Optimize route</button>
            </div>
            <p className="tiny">Scheduling requires historical records, a generated forecast, and at least one active collection point.</p>
          </section>
        </div>

        <section className="panel table-panel" id="routing-recovery">
          <PanelHeading eyebrow="LIVE DATA" title="Recent waste observations" icon={ClipboardList} />
          <div className="table-wrap"><table><thead><tr><th>Scope</th><th>Category</th><th>Quantity</th><th>Observed</th><th>Next action</th></tr></thead>
            <tbody>
              {records.map((record) => <tr key={record.id}><td>{record.scope}</td><td><span className="category-pill">{record.category}</span></td><td>{Number(record.quantity_kg).toFixed(2)} kg</td><td>{new Date(record.observed_at).toLocaleDateString()}</td><td><button type="button" className="text-action" onClick={() => createRecovery(record.id)} disabled={busy}>Recommend recovery →</button></td></tr>)}
              {records.length === 0 && <tr><td colSpan="5" className="empty">No observations yet. Seed demo data or add a record above.</td></tr>}
            </tbody>
          </table></div>
          <p className="tiny">Showing the latest {records.length} observation(s). Recovery pathways are rules-based suggestions, not certified or guaranteed outcomes.</p>
        </section>

        <section className="bottom-grid">
          <div className="panel">
            <PanelHeading eyebrow="PHASE 1–2" title="Add collection point" icon={Truck} />
            <form onSubmit={addPoint} className="form-grid two-col">
              <label>Name<input required minLength="2" maxLength="120" value={pointForm.name} onChange={(event) => setPointForm({ ...pointForm, name: event.target.value })} /></label>
              <label>Capacity (kg)<input required type="number" min="0.01" step="0.01" value={pointForm.capacity_kg} onChange={(event) => setPointForm({ ...pointForm, capacity_kg: event.target.value })} /></label>
              <label>Latitude<input required type="number" min="-90" max="90" step="any" value={pointForm.latitude} onChange={(event) => setPointForm({ ...pointForm, latitude: event.target.value })} /></label>
              <label>Longitude<input required type="number" min="-180" max="180" step="any" value={pointForm.longitude} onChange={(event) => setPointForm({ ...pointForm, longitude: event.target.value })} /></label>
              <label>Service minutes<input required type="number" min="1" max="600" value={pointForm.service_minutes} onChange={(event) => setPointForm({ ...pointForm, service_minutes: event.target.value })} /></label>
              <button type="submit" disabled={busy || !canOperate(user?.role)} title={!canOperate(user?.role) ? 'Operator permission required' : undefined}>Add collection point</button>
            </form>
          </div>
          <div className="panel">
            <PanelHeading eyebrow="OPERATIONAL SIGNALS" title="Alerts & limitations" icon={AlertTriangle} />
            {(dashboard?.alerts || []).length ? dashboard.alerts.map((alert, index) => <div className="alert-item" key={`${alert.severity}-${index}`}><AlertTriangle size={16} /><span>{alert.message}</span></div>) : <p className="muted">No current alerts based on persisted data.</p>}
            <p className="tiny">OSRM availability is external. If road metrics cannot be retrieved, a fallback stop order is saved without invented distance/time. Synthetic data is for testing only.</p>
          </div>
        </section>

        <section className="content-grid" id="partners">
          <div className="panel">
            <PanelHeading eyebrow="PHASE 8" title="Add recovery stakeholder" icon={Users} />
            <form onSubmit={addStakeholder} className="form-grid">
              <label>Name<input required minLength="2" maxLength="150" value={stakeholderForm.name} onChange={(event) => setStakeholderForm({ ...stakeholderForm, name: event.target.value })} /></label>
              <label>Type<select value={stakeholderForm.stakeholder_type} onChange={(event) => setStakeholderForm({ ...stakeholderForm, stakeholder_type: event.target.value })}><option value="recycler">Recycler</option><option value="aggregator">Aggregator</option><option value="processor">Processor</option><option value="resource_user">Resource user</option></select></label>
              <label>Accepted category<select value={stakeholderForm.category} onChange={(event) => setStakeholderForm({ ...stakeholderForm, category: event.target.value })}>{CATEGORIES.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
              <label>Capacity (kg)<input required type="number" min="0.01" max="10000000" step="0.01" value={stakeholderForm.capacity_kg} onChange={(event) => setStakeholderForm({ ...stakeholderForm, capacity_kg: event.target.value })} /></label>
              <label>Latitude (optional)<input type="number" min="-90" max="90" step="any" value={stakeholderForm.latitude} onChange={(event) => setStakeholderForm({ ...stakeholderForm, latitude: event.target.value })} /></label>
              <label>Longitude (optional)<input type="number" min="-180" max="180" step="any" value={stakeholderForm.longitude} onChange={(event) => setStakeholderForm({ ...stakeholderForm, longitude: event.target.value })} /></label>
              <button type="submit" disabled={busy || !canManageStakeholders(user?.role)} title={!canManageStakeholders(user?.role) ? 'Stakeholder management permission required' : undefined}>Add stakeholder</button>
            </form>
          </div>
          <div className="panel">
            <PanelHeading eyebrow="RESOURCE RECOVERY" title={`Potential partners (${stakeholders.length})`} icon={Recycle} />
            {stakeholders.slice(0, 8).map((partner) => <div className="mini-stat" key={partner.id}><span>{partner.name}<br /><small>{(partner.accepted_categories || []).join(', ')}</small></span><strong>{partner.capacity_kg} kg</strong></div>)}
            {!stakeholders.length && <p className="muted">No partners yet. Add one or run the demo seed script.</p>}
            <p className="tiny">Partner identities and capacities in the demo seed are synthetic examples, not verified real organizations.</p>
          </div>
        </section>

        <section className="content-grid">
          <div className="panel">
            <PanelHeading eyebrow="COLLECTION PLANNING" title={`Saved routes (${routes.length})`} icon={RouteIcon} />
            {routes.slice(0, 5).map((route) => <div className="mini-stat" key={route.id}><span>Route #{route.id}<br /><small>{route.stop_order?.length || 0} stop(s) · {route.provider}</small></span><strong>{route.distance_km == null ? 'Metrics N/A' : `${route.distance_km} km`}</strong></div>)}
            {!routes.length && <p className="muted">No routes yet. Generate forecasts, create collection jobs, then optimize a route.</p>}
          </div>
          <div className="panel">
            <PanelHeading eyebrow="RESOURCE RECOVERY" title={`Recovery recommendations (${recoveries.length})`} icon={Recycle} />
            {recoveries.slice(0, 5).map((item) => <div className="mini-stat" key={item.id}><span>{item.category}<br /><small>{item.pathway}</small></span><strong>{item.recoverability}</strong></div>)}
            {!recoveries.length && <p className="muted">Use “Recommend recovery” from an observation to build a recovery recommendation and potential matches.</p>}
          </div>
        </section>

        <footer>Local project evaluation · ECO-LOOP · Image classifications, forecasts, routes, and recovery suggestions must be validated before operational use.</footer>
      </main>
    </div>
  );
}

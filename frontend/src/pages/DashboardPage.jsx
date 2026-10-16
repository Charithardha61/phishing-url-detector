import React, { useState, useEffect } from 'react';
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts';

/* ── test URLs for the live demo scan ─────────────────────────────────────── */
const DEMO_URLS = [
  'https://www.google.com',
  'https://accounts.google.com/signin',
  'https://github.com',
  'https://www.amazon.com/deals',
  'https://stackoverflow.com/questions',
  'http://secure-login.example.xyz/verify?id=1',
  'http://paypal-account-verify.free-login.tk/update',
  'http://bit.ly/3xfake',
  'http://192.168.1.100/login',
  'http://login-bank-upi-kyc.xyz/verify?token=abcd1234',
];

const PIE_COLORS = { safe: '#4ade80', suspicious: '#facc15', phishing: '#f87171' };

export default function DashboardPage() {
  const [data,    setData]    = useState(null);
  const [health,  setHealth]  = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  useEffect(() => { fetchAll(); }, []);

  async function fetchAll() {
    setLoading(true);
    setError('');
    try {
      const [batchRes, healthRes] = await Promise.all([
        fetch('/batch', {
          method:  'POST',
          headers: { 'Content-Type': 'application/json' },
          body:    JSON.stringify({ urls: DEMO_URLS }),
        }),
        fetch('/health'),
      ]);
      setData(await batchRes.json());
      setHealth(await healthRes.json());
    } catch (e) {
      setError('Could not reach the API. Make sure it is running on port 8000.');
    } finally {
      setLoading(false);
    }
  }

  /* ── loading / error states ─────────────────────────────────────────────── */

  if (loading) return (
    <div style={{ textAlign: 'center', marginTop: 80, color: '#94a3b8' }}>
      Loading dashboard...
    </div>
  );

  if (error || !data) return (
    <div style={{ textAlign: 'center', marginTop: 80, color: '#f87171' }}>
      ⚠️ {error || 'No data received.'}
    </div>
  );

  /* ── chart data ──────────────────────────────────────────────────────────── */

  const pieData = [
    { name: 'Safe',       value: data.summary.safe,       color: PIE_COLORS.safe       },
    { name: 'Suspicious', value: data.summary.suspicious, color: PIE_COLORS.suspicious },
    { name: 'Phishing',   value: data.summary.phishing,   color: PIE_COLORS.phishing   },
  ].filter(d => d.value > 0);

  const barData = data.results.map(r => ({
    name:  r.url.length > 30 ? r.url.slice(0, 27) + '...' : r.url,
    score: Math.round((r.score || 0) * 100),
    fill:  PIE_COLORS[r.verdict] || '#64748b',
  }));

  const metrics = health?.metrics || {};

  /* ── render ──────────────────────────────────────────────────────────────── */

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <h1 style={{ fontSize: '1.8rem', fontWeight: 700, marginBottom: 4 }}>Dashboard</h1>
          <p style={{ color: '#94a3b8', fontSize: '.88rem' }}>
            Live scan of {DEMO_URLS.length} demo URLs &nbsp;·&nbsp;
            Model: <b style={{ color: '#818cf8' }}>{health?.model || '—'}</b>
          </p>
        </div>
        <button
          onClick={fetchAll}
          style={{ padding: '8px 16px', borderRadius: 8, border: 'none',
            background: '#334155', color: '#e2e8f0', cursor: 'pointer', fontSize: '.85rem' }}>
          ↻ Refresh
        </button>
      </div>

      {/* KPI cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(130px,1fr))',
        gap: 12, marginBottom: 32 }}>
        <KPI label="Safe"       value={data.summary.safe}       color="#4ade80" />
        <KPI label="Suspicious" value={data.summary.suspicious} color="#facc15" />
        <KPI label="Phishing"   value={data.summary.phishing}   color="#f87171" />
        <KPI label="Total URLs" value={data.summary.total}      color="#818cf8" />
        {metrics.f1      && <KPI label="Model F1"  value={pct(metrics.f1)}      color="#38bdf8" />}
        {metrics.roc_auc && <KPI label="ROC-AUC"   value={pct(metrics.roc_auc)} color="#a78bfa" />}
      </div>

      {/* Charts row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginBottom: 28 }}>

        {/* Pie */}
        <ChartCard title="Verdict Distribution">
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                {pieData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Bar */}
        <ChartCard title="Phishing Score per URL (%)">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={barData} layout="vertical" margin={{ left: 0, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" horizontal={false} />
              <XAxis type="number" domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis type="category" dataKey="name" width={95} tick={{ fill: '#94a3b8', fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} formatter={v => [v + '%', 'Score']} />
              <Bar dataKey="score">
                {barData.map((d, i) => <Cell key={i} fill={d.fill} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Model metrics */}
      {Object.keys(metrics).length > 1 && (
        <ChartCard title="Model Performance Metrics">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(140px,1fr))', gap: 10 }}>
            {Object.entries(metrics)
              .filter(([k]) => k !== 'model')
              .map(([k, v]) => (
                <div key={k} style={{ background: '#0f172a', borderRadius: 8, padding: '10px 14px' }}>
                  <div style={{ fontSize: '.72rem', color: '#64748b', textTransform: 'uppercase',
                    letterSpacing: .5 }}>
                    {k.replace(/_/g, ' ')}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: '1.05rem', marginTop: 4 }}>
                    {typeof v === 'number'
                      ? (v > 1 ? v.toFixed(2) : (v * 100).toFixed(1) + '%')
                      : String(v)}
                  </div>
                </div>
              ))}
          </div>
        </ChartCard>
      )}
    </div>
  );
}

/* ── helper components ────────────────────────────────────────────────────── */

function KPI({ label, value, color }) {
  return (
    <div style={{ background: '#1e293b', borderRadius: 10, padding: '16px 20px', textAlign: 'center' }}>
      <div style={{ fontSize: '1.8rem', fontWeight: 700, color }}>{value}</div>
      <div style={{ fontSize: '.76rem', color: '#94a3b8', marginTop: 4 }}>{label}</div>
    </div>
  );
}

function ChartCard({ title, children }) {
  return (
    <div style={{ background: '#1e293b', borderRadius: 12, padding: 20 }}>
      <div style={{ fontWeight: 600, color: '#cbd5e1', marginBottom: 14, fontSize: '.9rem' }}>{title}</div>
      {children}
    </div>
  );
}

const tooltipStyle = { background: '#0f172a', border: '1px solid #334155', borderRadius: 8 };
const pct = v => (v * 100).toFixed(1) + '%';

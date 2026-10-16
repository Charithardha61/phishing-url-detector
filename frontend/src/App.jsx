import React, { useState } from 'react';
import CheckerPage   from './pages/CheckerPage';
import BatchPage     from './pages/BatchPage';
import DashboardPage from './pages/DashboardPage';

const TABS = [
  { label: '🔍  Check URL',    id: 'check'     },
  { label: '📋  Batch Check',  id: 'batch'     },
  { label: '📊  Dashboard',    id: 'dashboard' },
];

export default function App() {
  const [active, setActive] = useState('check');

  return (
    <div style={{ minHeight: '100vh', background: '#0f172a' }}>

      {/* ── Top bar ── */}
      <header style={{
        background: '#1e293b',
        borderBottom: '1px solid #334155',
        padding: '0 32px',
        display: 'flex',
        alignItems: 'center',
        gap: 32,
        height: 56,
      }}>
        <span style={{ fontWeight: 700, fontSize: '1.05rem', color: '#f8fafc', marginRight: 8 }}>
          🛡️ Phishing URL Detector
        </span>
        <span style={{ fontSize: '.75rem', color: '#475569', marginRight: 'auto' }}>
          M.Sc. Cyber Security &amp; Cyber Law · 05CS2401
        </span>
        {TABS.map(t => (
          <button
            key={t.id}
            onClick={() => setActive(t.id)}
            style={{
              background: 'none',
              border: 'none',
              color: active === t.id ? '#818cf8' : '#94a3b8',
              fontWeight: active === t.id ? 700 : 400,
              fontSize: '.93rem',
              cursor: 'pointer',
              paddingBottom: 2,
              borderBottom: active === t.id ? '2px solid #818cf8' : '2px solid transparent',
              transition: 'color .15s',
            }}
          >
            {t.label}
          </button>
        ))}
      </header>

      {/* ── Page content ── */}
      <main style={{ padding: '40px 32px', maxWidth: 900, margin: '0 auto' }}>
        {active === 'check'     && <CheckerPage />}
        {active === 'batch'     && <BatchPage />}
        {active === 'dashboard' && <DashboardPage />}
      </main>

    </div>
  );
}

import React, { useState } from 'react';

/* ── verdict colour map ──────────────────────────────────────────────────── */
const V = {
  safe:       { bg: '#052e16', border: '#16a34a', label: '#4ade80' },
  suspicious: { bg: '#1c1500', border: '#ca8a04', label: '#facc15' },
  phishing:   { bg: '#200000', border: '#dc2626', label: '#f87171' },
};

export default function CheckerPage() {
  const [url,     setUrl]     = useState('');
  const [result,  setResult]  = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  async function check() {
    const trimmed = url.trim();
    if (!trimmed) return;
    setLoading(true);
    setError('');
    setResult(null);

    try {
      const res = await fetch('/check', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ url: trimmed }),
      });
      if (!res.ok) throw new Error(`API returned ${res.status}`);
      setResult(await res.json());
    } catch (e) {
      setError(e.message + ' — make sure the API is running on port 8000.');
    } finally {
      setLoading(false);
    }
  }

  const s   = result ? (V[result.verdict] || V.safe) : null;
  const pct = result ? Math.round(result.score * 100) : 0;

  return (
    <div>
      <h1 style={styles.h1}>Check a URL</h1>
      <p style={styles.sub}>Paste any URL and press Check. The model returns a verdict, score, and top reasons.</p>

      {/* Input row */}
      <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
        <input
          value={url}
          onChange={e => setUrl(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && check()}
          placeholder="https://secure-login.example.xyz/verify?id=1234"
          style={styles.input}
        />
        <button onClick={check} disabled={loading} style={styles.btn(loading)}>
          {loading ? 'Checking…' : 'Check URL'}
        </button>
      </div>

      {/* Error */}
      {error && <div style={styles.errBox}>⚠️ {error}</div>}

      {/* Result card */}
      {result && s && (
        <>
          <div style={{
            background: s.bg, border: `1px solid ${s.border}`,
            borderRadius: 12, padding: '20px 24px', marginBottom: 20,
          }}>
            {/* Verdict label */}
            <div style={{ fontSize: '1.6rem', fontWeight: 700, textTransform: 'uppercase',
              letterSpacing: 2, color: s.label }}>
              {result.verdict}
            </div>

            {/* Score bar */}
            <div style={{ margin: '12px 0 4px' }}>
              <div style={{ background: '#1e293b', borderRadius: 99, height: 8, overflow: 'hidden' }}>
                <div style={{ width: `${pct}%`, height: '100%', borderRadius: 99,
                  background: s.label, transition: 'width .6s ease' }} />
              </div>
              <div style={{ fontSize: '.8rem', color: '#94a3b8', marginTop: 4 }}>
                Phishing probability: {pct}%
              </div>
            </div>

            <div style={{ fontSize: '.8rem', color: '#64748b', wordBreak: 'break-all', marginTop: 8 }}>
              {result.url}
            </div>
          </div>

          {/* SHAP reasons */}
          {result.reasons?.length > 0 && (
            <>
              <SectionTitle>Top Reasons (SHAP)</SectionTitle>
              {result.reasons.map((r, i) => <ReasonRow key={i} r={r} />)}
            </>
          )}

          {/* All 18 features (collapsible) */}
          <details style={{ marginTop: 20 }}>
            <summary style={{ cursor: 'pointer', color: '#64748b', fontSize: '.85rem', userSelect: 'none' }}>
              View all 18 extracted features
            </summary>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(190px,1fr))',
              gap: 8, marginTop: 12 }}>
              {Object.entries(result.features || {}).map(([k, v]) => (
                <div key={k} style={{ background: '#1e293b', borderRadius: 6, padding: '8px 12px' }}>
                  <div style={{ fontSize: '.73rem', color: '#64748b' }}>{k}</div>
                  <div style={{ fontWeight: 600, fontSize: '.9rem' }}>{String(v)}</div>
                </div>
              ))}
            </div>
          </details>
        </>
      )}
    </div>
  );
}

/* ── sub-components ──────────────────────────────────────────────────────── */

function SectionTitle({ children }) {
  return (
    <div style={{ fontWeight: 600, color: '#cbd5e1', fontSize: '.78rem',
      textTransform: 'uppercase', letterSpacing: 1, margin: '20px 0 10px' }}>
      {children}
    </div>
  );
}

function ReasonRow({ r }) {
  const pos = r.impact > 0;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12,
      background: '#1e293b', borderRadius: 8, padding: '10px 14px', marginBottom: 8 }}>
      <div style={{ flex: 1 }}>
        <div style={{ fontWeight: 600, fontSize: '.88rem' }}>{r.feature}</div>
        <div style={{ fontSize: '.74rem', color: '#64748b', marginTop: 2 }}>{r.description}</div>
      </div>
      <div style={{ fontSize: '.79rem', color: '#94a3b8', whiteSpace: 'nowrap' }}>
        value: <b>{r.value}</b>
      </div>
      <div style={{ fontWeight: 700, fontSize: '.84rem', color: pos ? '#f87171' : '#4ade80', whiteSpace: 'nowrap' }}>
        {pos ? '+' : ''}{r.impact.toFixed(3)}
      </div>
    </div>
  );
}

/* ── styles ──────────────────────────────────────────────────────────────── */

const styles = {
  h1:  { fontSize: '1.8rem', fontWeight: 700, marginBottom: 6 },
  sub: { color: '#94a3b8', marginBottom: 28, fontSize: '.93rem' },
  input: {
    flex: 1, padding: '12px 16px', borderRadius: 8,
    border: '1px solid #334155', background: '#1e293b',
    color: '#f1f5f9', fontSize: '1rem', outline: 'none',
  },
  btn: (disabled) => ({
    padding: '12px 24px', borderRadius: 8, border: 'none',
    background: disabled ? '#475569' : '#6366f1',
    color: '#fff', fontWeight: 600, fontSize: '1rem',
    cursor: disabled ? 'not-allowed' : 'pointer', whiteSpace: 'nowrap',
  }),
  errBox: {
    background: '#200000', border: '1px solid #dc2626',
    borderRadius: 8, padding: '12px 16px',
    color: '#f87171', marginBottom: 16, fontSize: '.9rem',
  },
};

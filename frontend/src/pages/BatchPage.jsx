import React, { useState } from 'react';

const BADGE_STYLE = {
  safe:       { bg: '#14532d', color: '#4ade80' },
  suspicious: { bg: '#422006', color: '#facc15' },
  phishing:   { bg: '#450a0a', color: '#f87171' },
};

export default function BatchPage() {
  const [text,    setText]    = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  async function run() {
    const urls = text.split('\n').map(s => s.trim()).filter(Boolean);
    if (!urls.length) return;
    setLoading(true);
    setError('');
    setResults(null);

    try {
      const res = await fetch('/batch', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ urls }),
      });
      if (!res.ok) throw new Error(`API returned ${res.status}`);
      setResults(await res.json());
    } catch (e) {
      setError(e.message + ' — make sure the API is running on port 8000.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: '1.8rem', fontWeight: 700, marginBottom: 6 }}>Batch Check</h1>
      <p style={{ color: '#94a3b8', marginBottom: 24, fontSize: '.93rem' }}>
        Paste one URL per line (max 100). All are classified in a single API call.
      </p>

      <textarea
        value={text}
        onChange={e => setText(e.target.value)}
        placeholder={"https://google.com\nhttp://login-paypal.tk/verify\nhttps://github.com"}
        style={{
          width: '100%', padding: '12px 16px', borderRadius: 8,
          border: '1px solid #334155', background: '#1e293b',
          color: '#f1f5f9', fontSize: '.9rem',
          resize: 'vertical', minHeight: 130, outline: 'none',
          fontFamily: 'monospace',
        }}
      />

      <button
        onClick={run}
        disabled={loading}
        style={{
          marginTop: 12, padding: '10px 24px', borderRadius: 8, border: 'none',
          background: loading ? '#475569' : '#6366f1',
          color: '#fff', fontWeight: 600, fontSize: '.95rem',
          cursor: loading ? 'not-allowed' : 'pointer',
        }}
      >
        {loading ? 'Checking…' : 'Check All URLs'}
      </button>

      {/* Error */}
      {error && (
        <div style={{ background: '#200000', border: '1px solid #dc2626',
          borderRadius: 8, padding: '12px 16px', color: '#f87171', marginTop: 16 }}>
          ⚠️ {error}
        </div>
      )}

      {/* Results */}
      {results && (
        <div style={{ marginTop: 28 }}>

          {/* Summary KPIs */}
          <div style={{ display: 'flex', gap: 12, marginBottom: 18, flexWrap: 'wrap' }}>
            {[
              { label: 'Safe',       val: results.summary.safe,       color: '#4ade80' },
              { label: 'Suspicious', val: results.summary.suspicious, color: '#facc15' },
              { label: 'Phishing',   val: results.summary.phishing,   color: '#f87171' },
              { label: 'Total',      val: results.summary.total,      color: '#818cf8' },
            ].map(({ label, val, color }) => (
              <div key={label} style={{ background: '#1e293b', borderRadius: 8,
                padding: '12px 20px', textAlign: 'center', minWidth: 90 }}>
                <div style={{ fontSize: '1.6rem', fontWeight: 700, color }}>{val}</div>
                <div style={{ fontSize: '.78rem', color: '#94a3b8' }}>{label}</div>
              </div>
            ))}
          </div>

          {/* Results table */}
          <div style={{ border: '1px solid #1e293b', borderRadius: 10, overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '.84rem' }}>
              <thead>
                <tr style={{ background: '#1e293b' }}>
                  {['#', 'Verdict', 'Score', 'URL'].map(h => (
                    <th key={h} style={{ padding: '10px 14px', textAlign: 'left',
                      color: '#94a3b8', fontWeight: 600 }}>
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {results.results.map((r, i) => {
                  const b   = BADGE_STYLE[r.verdict] || BADGE_STYLE.safe;
                  const pct = r.score != null ? Math.round(r.score * 100) : '?';
                  return (
                    <tr key={i} style={{ borderTop: '1px solid #1e293b' }}>
                      <td style={{ padding: '8px 14px', color: '#475569' }}>{i + 1}</td>
                      <td style={{ padding: '8px 14px' }}>
                        <span style={{ background: b.bg, color: b.color,
                          padding: '2px 10px', borderRadius: 99,
                          fontWeight: 700, fontSize: '.72rem', textTransform: 'uppercase' }}>
                          {r.verdict || 'error'}
                        </span>
                      </td>
                      <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{pct}%</td>
                      <td style={{ padding: '8px 14px', color: '#cbd5e1',
                        maxWidth: 380, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                        title={r.url}>
                        {r.url}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

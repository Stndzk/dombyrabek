// components/WarningBanner.jsx
// Displays high-fret and coverage warnings

import React from 'react'

export default function WarningBanner({ warnings = [], coverage = null }) {
  const all = [...warnings]

  if (coverage && coverage.ratio < 0.7) {
    const pct = Math.round(coverage.ratio * 100)
    all.unshift(`Only ${pct}% of notes are playable on standard tuning — consider transposing.`)
  }

  if (all.length === 0) return null

  return (
    <div style={{
      border: '1px solid rgba(192,57,43,0.4)',
      background: 'rgba(192,57,43,0.06)',
      borderRadius: 6,
      padding: '12px 16px',
      display: 'flex', flexDirection: 'column', gap: 6,
    }}>
      {all.map((w, i) => (
        <div key={i} style={{
          display: 'flex', gap: 10, alignItems: 'flex-start',
          fontFamily: 'var(--tab-font)', fontSize: 12, color: '#e74c3c',
        }}>
          <span style={{ flexShrink: 0, marginTop: 1 }}>⚠</span>
          <span>{w}</span>
        </div>
      ))}
    </div>
  )
}

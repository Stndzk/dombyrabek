// components/TransposeControl.jsx
// Manual ± semitone transpose control + BPM

import React from 'react'

export default function TransposeControl({
  transpose, onTransposeChange,
  bpm, onBpmChange,
  autoTransposeApplied = 0,
}) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Transpose */}
      <div>
        <label>Transpose</label>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <button
            onClick={() => onTransposeChange(Math.max(-24, transpose - 1))}
            className="btn btn-ghost"
            style={{ padding: '6px 14px', fontSize: 16 }}
          >
            −
          </button>
          <div style={{
            flex: 1, textAlign: 'center',
            fontFamily: 'var(--tab-font)', fontSize: 18,
            color: transpose !== 0 ? 'var(--amber)' : 'var(--text-secondary)',
          }}>
            {transpose > 0 ? `+${transpose}` : transpose} <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>st</span>
          </div>
          <button
            onClick={() => onTransposeChange(Math.min(24, transpose + 1))}
            className="btn btn-ghost"
            style={{ padding: '6px 14px', fontSize: 16 }}
          >
            +
          </button>
        </div>

        {autoTransposeApplied !== 0 && (
          <div style={{
            marginTop: 6, padding: '6px 10px',
            background: 'rgba(212,168,67,0.08)', borderRadius: 4,
            fontSize: 11, color: 'var(--amber)', fontFamily: 'var(--tab-font)',
          }}>
            ↳ Auto-transposed {autoTransposeApplied > 0 ? '+' : ''}{autoTransposeApplied} st for best coverage
          </div>
        )}
      </div>

      {/* BPM */}
      <div>
        <label>BPM (for tab grid)</label>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <input
            type="range"
            min="40" max="240" step="1"
            value={bpm}
            onChange={e => onBpmChange(Number(e.target.value))}
            style={{ flex: 1, height: 3, cursor: 'pointer', padding: 0, border: 'none',
              appearance: 'none',
              background: `linear-gradient(to right, var(--amber) ${((bpm - 40) / 200) * 100}%, var(--bg-elevated) ${((bpm - 40) / 200) * 100}%)`,
              borderRadius: 2,
            }}
          />
          <div style={{
            fontFamily: 'var(--tab-font)', fontSize: 14,
            color: 'var(--text-primary)', minWidth: 52, textAlign: 'right',
          }}>
            {bpm} <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>BPM</span>
          </div>
        </div>
      </div>
    </div>
  )
}

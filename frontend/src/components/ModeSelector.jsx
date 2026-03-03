// components/ModeSelector.jsx
// Instrument + Mode selection controls

import React from 'react'

const INSTRUMENTS = [
  { value: 'vocals', label: 'Vocals', icon: '🎤' },
  { value: 'guitar', label: 'Guitar', icon: '🎸' },
  { value: 'piano',  label: 'Piano',  icon: '🎹' },
  { value: 'bass',   label: 'Bass',   icon: '🎵' },
  { value: 'other',  label: 'Other',  icon: '🎶' },
]

const MODES = [
  {
    value: 'solo',
    label: 'Solo Melody',
    desc: 'Single string, highest melody faithfulness',
  },
  {
    value: 'beginner',
    label: 'Beginner',
    desc: 'Minimize shifts, prefer open strings',
  },
  {
    value: 'traditional',
    label: 'Traditional',
    desc: 'Bias toward lower string (dombyra style)',
  },
  {
    value: 'full',
    label: 'Full Transcription',
    desc: 'Allow chords on both strings',
  },
]

export default function ModeSelector({ instrument, mode, onInstrumentChange, onModeChange }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Instrument */}
      <div>
        <label>Instrument to extract</label>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {INSTRUMENTS.map(inst => (
            <button
              key={inst.value}
              onClick={() => onInstrumentChange(inst.value)}
              style={{
                display: 'flex', alignItems: 'center', gap: 6,
                padding: '7px 13px',
                borderRadius: 4,
                border: `1px solid ${instrument === inst.value ? 'var(--amber)' : 'var(--border)'}`,
                background: instrument === inst.value ? 'rgba(212,168,67,0.12)' : 'transparent',
                color: instrument === inst.value ? 'var(--amber)' : 'var(--text-secondary)',
                fontFamily: 'var(--tab-font)', fontSize: 11,
                letterSpacing: '0.06em', textTransform: 'uppercase',
                cursor: 'pointer', transition: 'all 0.15s ease',
              }}
            >
              <span>{inst.icon}</span>
              {inst.label}
            </button>
          ))}
        </div>
      </div>

      {/* Mode */}
      <div>
        <label>Arrangement mode</label>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {MODES.map(m => (
            <button
              key={m.value}
              onClick={() => onModeChange(m.value)}
              style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                padding: '10px 14px',
                borderRadius: 4,
                border: `1px solid ${mode === m.value ? 'var(--amber)' : 'var(--border)'}`,
                background: mode === m.value ? 'rgba(212,168,67,0.08)' : 'var(--bg-elevated)',
                cursor: 'pointer', transition: 'all 0.15s ease',
                textAlign: 'left',
              }}
            >
              <div>
                <div style={{
                  fontFamily: 'var(--tab-font)', fontSize: 11,
                  letterSpacing: '0.08em', textTransform: 'uppercase',
                  color: mode === m.value ? 'var(--amber)' : 'var(--text-primary)',
                  marginBottom: 2,
                }}>
                  {m.label}
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--body-font)' }}>
                  {m.desc}
                </div>
              </div>
              <div style={{
                width: 12, height: 12, borderRadius: '50%',
                border: `2px solid ${mode === m.value ? 'var(--amber)' : 'var(--border-accent)'}`,
                background: mode === m.value ? 'var(--amber)' : 'transparent',
                flexShrink: 0, marginLeft: 12,
                transition: 'all 0.15s ease',
              }} />
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

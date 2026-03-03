// components/TabDisplay.jsx
// Renders dombyra tablature lines with playback position highlighting

import React, { useMemo } from 'react'

export default function TabDisplay({ tabData, currentTime = 0, playbackActive = false }) {
  if (!tabData || !tabData.lines || tabData.lines.length === 0) {
    return (
      <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--tab-font)', fontSize: 13, padding: '16px 0' }}>
        No tablature loaded yet.
      </div>
    )
  }

  const { lines, upperLabel = 'G', lowerLabel = 'D' } = tabData

  const activeLineIdx = useMemo(() => {
    if (!playbackActive) return -1
    for (let i = 0; i < lines.length; i++) {
      if (currentTime >= lines[i].startTime && currentTime < lines[i].endTime) {
        return i
      }
    }
    return -1
  }, [lines, currentTime, playbackActive])

  return (
    <div style={{ fontFamily: 'var(--tab-font)', fontSize: 13, lineHeight: 1.8 }}>
      {lines.map((line, i) => {
        const isActive = i === activeLineIdx
        return (
          <div
            key={i}
            style={{
              marginBottom: 14,
              padding: '8px 12px',
              borderRadius: 4,
              borderLeft: `3px solid ${isActive ? 'var(--amber)' : 'transparent'}`,
              background: isActive ? 'rgba(212,168,67,0.06)' : 'transparent',
              transition: 'all 0.2s ease',
            }}
          >
            <pre style={{
              margin: 0,
              color: isActive ? 'var(--amber-light)' : 'var(--text-primary)',
              whiteSpace: 'pre',
              overflowX: 'auto',
              letterSpacing: '0.02em',
            }}>
              {line.upper}
            </pre>
            <pre style={{
              margin: 0,
              color: isActive ? 'var(--amber-light)' : 'var(--text-secondary)',
              whiteSpace: 'pre',
              overflowX: 'auto',
              letterSpacing: '0.02em',
            }}>
              {line.lower}
            </pre>
          </div>
        )
      })}
    </div>
  )
}

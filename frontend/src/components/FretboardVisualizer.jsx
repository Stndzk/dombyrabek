// components/FretboardVisualizer.jsx
// SVG-based dombyra fretboard with animated playback position

import React, { useMemo } from 'react'

const FRET_COUNT = 19
const STRING_COUNT = 2
const HIGH_FRET = 15

// Layout constants (SVG units)
const LEFT_PAD = 48
const RIGHT_PAD = 24
const TOP_PAD = 36
const BOTTOM_PAD = 36
const STRING_SPACING = 42
const TOTAL_WIDTH = 720
const TOTAL_HEIGHT = TOP_PAD + STRING_SPACING * (STRING_COUNT - 1) + BOTTOM_PAD + 40

function getFretX(fret, width) {
  const usable = width - LEFT_PAD - RIGHT_PAD
  // Guitar-style fret spacing (slightly narrower toward nut)
  return LEFT_PAD + (fret / FRET_COUNT) * usable
}

function getStringY(stringIndex) {
  // 0 = upper string (D3), 1 = lower string (G3)
  return TOP_PAD + stringIndex * STRING_SPACING
}

export default function FretboardVisualizer({ tabData, currentTime = 0, playbackActive = false }) {
  const notes = tabData?.notes || []
  const width = TOTAL_WIDTH

  // Which notes are "currently active" based on playback time
  const activeNotes = useMemo(() => {
    if (!playbackActive) return []
    return notes.filter(n => n.onset <= currentTime && n.offset > currentTime)
  }, [notes, currentTime, playbackActive])

  // Build fret markers to display (last N notes up to current time)
  const visibleNotes = useMemo(() => {
    if (!playbackActive) return notes.slice(0, 80) // Show all when not playing
    const window = 4 // Show notes within 4 second window
    return notes.filter(n =>
      n.onset <= currentTime + window && n.offset >= currentTime - 0.5
    )
  }, [notes, currentTime, playbackActive])

  return (
    <div style={{ overflow: 'auto', borderRadius: 8 }}>
      <svg
        viewBox={`0 0 ${width} ${TOTAL_HEIGHT}`}
        width="100%"
        style={{ display: 'block', maxWidth: width }}
        fontFamily="'JetBrains Mono', monospace"
      >
        {/* Background */}
        <rect width={width} height={TOTAL_HEIGHT} fill="#141416" rx="8" />

        {/* Fretboard body */}
        <rect
          x={LEFT_PAD}
          y={TOP_PAD - 10}
          width={width - LEFT_PAD - RIGHT_PAD}
          height={STRING_SPACING + 20}
          fill="#1e1508"
          rx="3"
        />

        {/* Fret lines */}
        {Array.from({ length: FRET_COUNT + 1 }, (_, i) => {
          const x = getFretX(i, width)
          const isHigh = i >= HIGH_FRET
          const isNut = i === 0
          return (
            <g key={i}>
              <line
                x1={x} y1={TOP_PAD - 12}
                x2={x} y2={TOP_PAD + STRING_SPACING + 12}
                stroke={isNut ? '#c8a84b' : isHigh ? '#4a2020' : '#2a2010'}
                strokeWidth={isNut ? 4 : isHigh ? 1.5 : 1}
              />
              {/* Fret number */}
              {i > 0 && i % 2 === 1 && (
                <text
                  x={getFretX(i - 0.5, width)}
                  y={TOTAL_HEIGHT - 8}
                  textAnchor="middle"
                  fill={isHigh ? '#7a3030' : '#443a28'}
                  fontSize="10"
                >
                  {i}
                </text>
              )}
            </g>
          )
        })}

        {/* High-fret zone shading */}
        <rect
          x={getFretX(HIGH_FRET, width)}
          y={TOP_PAD - 12}
          width={getFretX(FRET_COUNT, width) - getFretX(HIGH_FRET, width)}
          height={STRING_SPACING + 24}
          fill="rgba(192,57,43,0.06)"
        />
        <text
          x={getFretX(HIGH_FRET + 2, width)}
          y={TOP_PAD - 16}
          fill="#7a3030"
          fontSize="9"
          letterSpacing="0.08em"
        >
          HIGH FRET ZONE
        </text>

        {/* Position dots (3, 5, 7, 9, 12, 15, 17) */}
        {[2, 5, 7, 10, 12, 14, 17].map(fret => {
          const x = getFretX(fret - 0.5, width)
          const y = TOP_PAD + STRING_SPACING / 2
          return (
            <circle
              key={fret}
              cx={x} cy={y}
              r={fret === 12 ? 5 : 3.5}
              fill={fret >= HIGH_FRET ? '#4a2020' : '#2a2010'}
            />
          )
        })}

        {/* String lines */}
        {[0, 1].map(si => {
          const y = getStringY(si)
          const label = si === 0 ? 'D3' : 'G3'
          const stringLabel = si === 0 ? 'G' : 'D'
          return (
            <g key={si}>
              {/* String label */}
              <text x={LEFT_PAD - 8} y={y + 1} textAnchor="end" dominantBaseline="middle"
                fill="#d4a843" fontSize="13" fontWeight="600">
                {stringLabel}
              </text>
              <text x={LEFT_PAD - 8} y={y + 14} textAnchor="end" dominantBaseline="middle"
                fill="#55534d" fontSize="9">
                {label}
              </text>

              {/* String */}
              <line
                x1={LEFT_PAD} y1={y}
                x2={width - RIGHT_PAD} y2={y}
                stroke={si === 0 ? '#c8a84b' : '#a08030'}
                strokeWidth={si === 0 ? 1.5 : 2}
              />
            </g>
          )
        })}

        {/* Note markers */}
        {visibleNotes.map((note, idx) => {
          const stringIdx = note.string === 'upper' ? 0 : 1
          const x = getFretX(note.fret === 0 ? 0 : note.fret - 0.5, width)
          const y = getStringY(stringIdx)
          const isActive = activeNotes.includes(note)
          const isHighFret = note.fret >= HIGH_FRET
          const radius = note.fret === 0 ? 10 : 12
          const opacity = playbackActive
            ? (note.onset <= currentTime + 2 && note.offset >= currentTime - 0.3 ? 1 : 0.2)
            : 1

          return (
            <g key={`${note.onset}-${idx}`} opacity={opacity}>
              <circle
                cx={note.fret === 0 ? LEFT_PAD - 18 : x}
                cy={y}
                r={radius}
                fill={isActive ? '#d4a843' : isHighFret ? '#7a2020' : '#1c3a5c'}
                stroke={isActive ? '#f0c060' : isHighFret ? '#c0392b' : '#2a5a8c'}
                strokeWidth={isActive ? 2 : 1}
              />
              <text
                x={note.fret === 0 ? LEFT_PAD - 18 : x}
                y={y}
                textAnchor="middle"
                dominantBaseline="middle"
                fill={isActive ? '#0d0d0f' : '#e8e6df'}
                fontSize={note.fret >= 10 ? '10' : '11'}
                fontWeight="600"
              >
                {note.fret}
              </text>
            </g>
          )
        })}

        {/* Playback cursor */}
        {playbackActive && notes.length > 0 && (() => {
          const totalDur = Math.max(...notes.map(n => n.offset))
          const ratio = Math.min(currentTime / totalDur, 1)
          const usable = width - LEFT_PAD - RIGHT_PAD
          const cursorX = LEFT_PAD + ratio * usable

          return (
            <line
              x1={cursorX} y1={TOP_PAD - 14}
              x2={cursorX} y2={TOP_PAD + STRING_SPACING + 14}
              stroke="rgba(212,168,67,0.7)"
              strokeWidth="2"
              strokeDasharray="4 2"
            />
          )
        })()}
      </svg>
    </div>
  )
}

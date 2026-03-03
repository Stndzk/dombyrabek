// components/PlaybackControls.jsx
// Play/pause/stop controls wired to the WebAudio engine

import React, { useState, useCallback } from 'react'
import { audioEngine } from '../utils/audioEngine.js'

export default function PlaybackControls({ tabData, onTimeUpdate }) {
  const [isPlaying, setIsPlaying] = useState(false)
  const [volume, setVolume] = useState(0.7)
  const [currentTime, setCurrentTime] = useState(0)

  const notes = tabData?.notes || []
  const duration = notes.length > 0 ? Math.max(...notes.map(n => n.offset)) : 0

  const handlePlay = useCallback(() => {
    if (notes.length === 0) return

    // Unlock AudioContext on user gesture (required by browsers)
    const AudioContextClass = window.AudioContext || window.webkitAudioContext
    if (AudioContextClass) {
      const tmpCtx = new AudioContextClass()
      tmpCtx.resume().then(() => tmpCtx.close())
    }

    setIsPlaying(true)
    audioEngine.play(notes, (t) => {
      setCurrentTime(t)
      onTimeUpdate && onTimeUpdate(t)
      if (t >= duration) {
        setIsPlaying(false)
        setCurrentTime(0)
        onTimeUpdate && onTimeUpdate(0)
      }
    })
  }, [notes, duration, onTimeUpdate])

  const handleStop = useCallback(() => {
    audioEngine.stop()
    setIsPlaying(false)
    setCurrentTime(0)
    onTimeUpdate && onTimeUpdate(0)
  }, [onTimeUpdate])

  const handleVolumeChange = useCallback((e) => {
    const v = parseFloat(e.target.value)
    setVolume(v)
    audioEngine.setVolume(v)
  }, [])

  const progress = duration > 0 ? (currentTime / duration) * 100 : 0
  const formatTime = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {/* Progress bar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span style={{ fontFamily: 'var(--tab-font)', fontSize: 11, color: 'var(--text-muted)', minWidth: 36 }}>
          {formatTime(currentTime)}
        </span>
        <div style={{ flex: 1, height: 3, background: 'var(--bg-elevated)', borderRadius: 2, overflow: 'hidden' }}>
          <div style={{
            height: '100%',
            width: `${progress}%`,
            background: 'var(--amber)',
            transition: 'width 0.1s linear',
            borderRadius: 2
          }} />
        </div>
        <span style={{ fontFamily: 'var(--tab-font)', fontSize: 11, color: 'var(--text-muted)', minWidth: 36, textAlign: 'right' }}>
          {formatTime(duration)}
        </span>
      </div>

      {/* Controls row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        {/* Stop */}
        <button
          onClick={handleStop}
          className="btn btn-ghost"
          style={{ padding: '8px 14px' }}
          disabled={!isPlaying && currentTime === 0}
          title="Stop"
        >
          ◼
        </button>

        {/* Play / Pause */}
        <button
          onClick={isPlaying ? handleStop : handlePlay}
          className="btn btn-primary"
          style={{ padding: '8px 20px', minWidth: 88 }}
          disabled={notes.length === 0}
        >
          {isPlaying ? '⏸ Pause' : '▶ Play'}
        </button>

        {/* Volume */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginLeft: 'auto' }}>
          <span style={{ fontSize: 14 }}>
            {volume === 0 ? '🔇' : volume < 0.4 ? '🔈' : '🔊'}
          </span>
          <input
            type="range"
            min="0" max="1" step="0.05"
            value={volume}
            onChange={handleVolumeChange}
            style={{
              width: 80, height: 3,
              appearance: 'none',
              background: `linear-gradient(to right, var(--amber) ${volume * 100}%, var(--bg-elevated) ${volume * 100}%)`,
              borderRadius: 2,
              cursor: 'pointer',
              padding: 0,
              border: 'none',
            }}
          />
        </div>

        {notes.length === 0 && (
          <span style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--tab-font)' }}>
            Load a song to enable playback
          </span>
        )}
      </div>
    </div>
  )
}
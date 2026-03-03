// components/SongLibrary.jsx
// Local song library panel

import React, { useState, useEffect, useCallback } from 'react'
import { getLibrary, deleteSong, pdfUrl, txtUrl } from '../utils/api.js'

export default function SongLibrary({ onLoadSong, currentSongId }) {
  const [songs, setSongs] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getLibrary()
      setSongs(data.songs || [])
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { refresh() }, [refresh])

  const handleDelete = async (songId, e) => {
    e.stopPropagation()
    if (!confirm('Delete this song from library?')) return
    try {
      await deleteSong(songId)
      setSongs(prev => prev.filter(s => s.id !== songId))
    } catch (e) {
      alert('Delete failed: ' + e.message)
    }
  }

  const formatDuration = (s) => {
    if (!s) return '--'
    return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`
  }

  const modeLabel = { solo: 'Solo', beginner: 'Beginner', traditional: 'Trad.', full: 'Full' }
  const instIcon = { vocals: '🎤', guitar: '🎸', piano: '🎹', bass: '🎵', other: '🎶' }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontFamily: 'var(--tab-font)', fontSize: 11, color: 'var(--text-muted)', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
          {songs.length} song{songs.length !== 1 ? 's' : ''}
        </span>
        <button onClick={refresh} className="btn btn-ghost" style={{ padding: '4px 10px' }}>
          ↻ Refresh
        </button>
      </div>

      {loading && <div style={{ color: 'var(--text-muted)', fontSize: 13, textAlign: 'center', padding: 16 }}>Loading...</div>}
      {error && <div style={{ color: 'var(--red)', fontSize: 12, fontFamily: 'var(--tab-font)' }}>Error: {error}</div>}

      {!loading && songs.length === 0 && (
        <div style={{ textAlign: 'center', padding: '24px 0', color: 'var(--text-muted)', fontFamily: 'var(--body-font)', fontSize: 14 }}>
          No songs yet. Upload a track to get started.
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 420, overflowY: 'auto' }}>
        {songs.map(song => {
          const isActive = song.id === currentSongId
          return (
            <div
              key={song.id}
              onClick={() => onLoadSong(song.id)}
              style={{
                padding: '12px 14px',
                borderRadius: 6,
                border: `1px solid ${isActive ? 'var(--amber)' : 'var(--border)'}`,
                background: isActive ? 'rgba(212,168,67,0.06)' : 'var(--bg-elevated)',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={e => !isActive && (e.currentTarget.style.borderColor = 'var(--border-accent)')}
              onMouseLeave={e => !isActive && (e.currentTarget.style.borderColor = 'var(--border)')}
            >
              {/* Top row */}
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{
                    fontFamily: 'var(--body-font)', fontSize: 14,
                    color: isActive ? 'var(--amber)' : 'var(--text-primary)',
                    fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
                  }}>
                    {song.title || 'Untitled'}
                  </div>
                  {song.artist && (
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', fontStyle: 'italic' }}>
                      {song.artist}
                    </div>
                  )}
                </div>
                <div style={{ display: 'flex', gap: 4, alignItems: 'flex-start', marginLeft: 8 }}>
                  {/* PDF download */}
                  <a
                    href={pdfUrl(song.id)}
                    target="_blank"
                    onClick={e => e.stopPropagation()}
                    style={{ color: 'var(--text-muted)', fontSize: 12, textDecoration: 'none', padding: '2px 6px' }}
                    title="Download PDF"
                  >
                    PDF
                  </a>
                  {/* TXT download */}
                  <a
                    href={txtUrl(song.id)}
                    target="_blank"
                    onClick={e => e.stopPropagation()}
                    style={{ color: 'var(--text-muted)', fontSize: 12, textDecoration: 'none', padding: '2px 6px' }}
                    title="Download TXT"
                  >
                    TXT
                  </a>
                  {/* Delete */}
                  <button
                    onClick={e => handleDelete(song.id, e)}
                    style={{ padding: '2px 6px', fontSize: 12, color: 'var(--text-muted)', background: 'none', border: 'none', cursor: 'pointer' }}
                    title="Delete"
                  >
                    ✕
                  </button>
                </div>
              </div>

              {/* Meta row */}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 4 }}>
                <span className="badge badge-gray">{instIcon[song.instrument] || '🎵'} {song.instrument}</span>
                <span className="badge badge-gray">{modeLabel[song.mode] || song.mode}</span>
                <span className="badge badge-gray">{song.note_count} notes</span>
                <span className="badge badge-gray">{formatDuration(song.duration_seconds)}</span>
                {song.high_fret_count > 0 && (
                  <span className="badge badge-red">⚠ {song.high_fret_count} high frets</span>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

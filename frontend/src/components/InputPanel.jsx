// components/InputPanel.jsx
// Handles file upload (MP3/MIDI) and YouTube URL submission

import React, { useState, useRef, useCallback } from 'react'

export default function InputPanel({ onSubmitFile, onSubmitYouTube, isProcessing }) {
  const [mode, setMode] = useState('file')   // 'file' | 'youtube'
  const [dragging, setDragging] = useState(false)
  const [youtubeUrl, setYoutubeUrl] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const fileInputRef = useRef()

  const handleFileSelect = (file) => {
    if (!file) return
    const ext = file.name.split('.').pop().toLowerCase()
    const allowed = ['mp3', 'wav', 'flac', 'ogg', 'm4a', 'mid', 'midi']
    if (!allowed.includes(ext)) {
      alert(`Unsupported file type: .${ext}\nAllowed: ${allowed.join(', ')}`)
      return
    }
    setSelectedFile(file)
  }

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFileSelect(file)
  }, [])

  const handleDragOver = (e) => { e.preventDefault(); setDragging(true) }
  const handleDragLeave = () => setDragging(false)

  const submitFile = () => {
    if (selectedFile && onSubmitFile) onSubmitFile(selectedFile)
  }

  const submitYouTube = () => {
    if (youtubeUrl.trim() && onSubmitYouTube) onSubmitYouTube(youtubeUrl.trim())
  }

  const isMidi = selectedFile && /\.(mid|midi)$/i.test(selectedFile.name)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Tab switcher */}
      <div style={{ display: 'flex', gap: 0, borderRadius: 4, overflow: 'hidden', border: '1px solid var(--border)' }}>
        {[['file', '📁 File'], ['youtube', '▶ YouTube']].map(([id, label]) => (
          <button
            key={id}
            onClick={() => setMode(id)}
            style={{
              flex: 1, padding: '9px 0',
              background: mode === id ? 'var(--amber)' : 'var(--bg-elevated)',
              color: mode === id ? '#0d0d0f' : 'var(--text-secondary)',
              fontFamily: 'var(--tab-font)', fontSize: 11,
              letterSpacing: '0.08em', textTransform: 'uppercase',
              fontWeight: mode === id ? 600 : 400,
              border: 'none', cursor: 'pointer',
              transition: 'all 0.15s ease',
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {mode === 'file' ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {/* Drop zone */}
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            style={{
              border: `2px dashed ${dragging ? 'var(--amber)' : selectedFile ? 'var(--green)' : 'var(--border-accent)'}`,
              borderRadius: 8,
              padding: '28px 20px',
              textAlign: 'center',
              cursor: 'pointer',
              background: dragging ? 'rgba(212,168,67,0.05)' : 'transparent',
              transition: 'all 0.15s ease',
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".mp3,.wav,.flac,.ogg,.m4a,.mid,.midi"
              style={{ display: 'none' }}
              onChange={(e) => handleFileSelect(e.target.files[0])}
            />
            <div style={{ fontSize: 28, marginBottom: 8 }}>
              {selectedFile ? '✅' : '🎵'}
            </div>
            {selectedFile ? (
              <div>
                <div style={{ fontFamily: 'var(--tab-font)', fontSize: 13, color: 'var(--text-primary)', marginBottom: 4 }}>
                  {selectedFile.name}
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--tab-font)' }}>
                  {(selectedFile.size / (1024 * 1024)).toFixed(1)} MB
                  {isMidi && <span style={{ color: 'var(--amber)', marginLeft: 8 }}>MIDI — no separation needed</span>}
                </div>
              </div>
            ) : (
              <div>
                <div style={{ fontFamily: 'var(--body-font)', fontSize: 14, color: 'var(--text-secondary)', marginBottom: 4 }}>
                  Drop MP3, MIDI, WAV, or FLAC here
                </div>
                <div style={{ fontFamily: 'var(--tab-font)', fontSize: 10, color: 'var(--text-muted)', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                  or click to browse
                </div>
              </div>
            )}
          </div>

          <button
            onClick={submitFile}
            disabled={!selectedFile || isProcessing}
            className="btn btn-primary"
            style={{ width: '100%', justifyContent: 'center' }}
          >
            {isProcessing ? <><span className="spinner" /> Processing...</> : '→ Generate Tab'}
          </button>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div>
            <label>YouTube URL</label>
            <input
              type="url"
              placeholder="https://youtube.com/watch?v=..."
              value={youtubeUrl}
              onChange={e => setYoutubeUrl(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && submitYouTube()}
            />
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--tab-font)' }}>
            yt-dlp downloads audio automatically. Requires internet access.
          </div>
          <button
            onClick={submitYouTube}
            disabled={!youtubeUrl.trim() || isProcessing}
            className="btn btn-primary"
            style={{ width: '100%', justifyContent: 'center' }}
          >
            {isProcessing ? <><span className="spinner" /> Processing...</> : '↓ Download & Transcribe'}
          </button>
        </div>
      )}
    </div>
  )
}

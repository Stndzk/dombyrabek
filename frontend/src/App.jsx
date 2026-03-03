// App.jsx — Main application shell
// Layout: left sidebar (controls + library) | right main area (fretboard + tab)

import React, { useState, useCallback, useEffect } from 'react'
import InputPanel from './components/InputPanel.jsx'
import FretboardVisualizer from './components/FretboardVisualizer.jsx'
import TabDisplay from './components/TabDisplay.jsx'
import PlaybackControls from './components/PlaybackControls.jsx'
import TransposeControl from './components/TransposeControl.jsx'
import ModeSelector from './components/ModeSelector.jsx'
import SongLibrary from './components/SongLibrary.jsx'
import WarningBanner from './components/WarningBanner.jsx'
import { useProcessing } from './hooks/useProcessing.js'
import { checkHealth, pdfUrl, txtUrl } from './utils/api.js'

const PANEL_TABS = ['Input', 'Settings', 'Library']

export default function App() {
  // ── Pipeline state ──────────────────────────────────────────────────────
  const {
    phase, progress, message, error,
    tabData, songId,
    processAudioFile, processYouTubeUrl, loadFromLibrary, reset,
  } = useProcessing()

  // ── UI state ────────────────────────────────────────────────────────────
  const [leftTab, setLeftTab] = useState('Input')
  const [rightTab, setRightTab] = useState('Fretboard')
  const [instrument, setInstrument] = useState('vocals')
  const [mode, setMode] = useState('full')
  const [transpose, setTranspose] = useState(0)
  const [bpm, setBpm] = useState(120)
  const [currentTime, setCurrentTime] = useState(0)
  const [playbackActive, setPlaybackActive] = useState(false)
  const [health, setHealth] = useState(null)

  // ── Health check on mount ──────────────────────────────────────────────
  useEffect(() => {
    checkHealth().then(setHealth)
  }, [])

  // ── Handlers ────────────────────────────────────────────────────────────
  const handleFileSubmit = useCallback((file) => {
    setLeftTab('Input')
    processAudioFile(file, { instrument, mode, transpose, bpm })
  }, [processAudioFile, instrument, mode, transpose, bpm])

  const handleYouTubeSubmit = useCallback((url) => {
    setLeftTab('Input')
    processYouTubeUrl(url, { instrument, mode })
  }, [processYouTubeUrl, instrument, mode])

  const handleLoadFromLibrary = useCallback((id) => {
    loadFromLibrary(id)
    setLeftTab('Input')
    setRightTab('Fretboard')
  }, [loadFromLibrary])

  const handleTimeUpdate = useCallback((t) => {
    setCurrentTime(t)
    setPlaybackActive(t > 0 && t < (tabData?.notes ? Math.max(...tabData.notes.map(n => n.offset)) : 0))
  }, [tabData])

  const isProcessing = phase === 'uploading' || phase === 'processing'
  const isDone = phase === 'done'
  const isError = phase === 'error'

  const warnings = tabData?.warnings || []

  return (
    <div style={{
      display: 'flex', height: '100vh', overflow: 'hidden',
      background: 'var(--bg-deep)',
    }}>
      {/* ── Left Sidebar ─────────────────────────────────────────────────── */}
      <aside style={{
        width: 320, minWidth: 280, maxWidth: 360,
        borderRight: '1px solid var(--border)',
        display: 'flex', flexDirection: 'column',
        overflow: 'hidden',
      }}>
        {/* Header */}
        <div style={{
          padding: '20px 20px 0',
          borderBottom: '1px solid var(--border)',
          paddingBottom: 16,
        }}>
          <div style={{
            fontFamily: 'var(--display-font)',
            fontSize: 28, letterSpacing: '0.12em',
            color: 'var(--amber)',
            lineHeight: 1,
            marginBottom: 2,
          }}>
            DOMBYRA
          </div>
          <div style={{
            fontFamily: 'var(--body-font)',
            fontSize: 13, fontStyle: 'italic',
            color: 'var(--text-muted)',
            marginBottom: 12,
          }}>
            Tablature Generator
          </div>

          {/* Health status */}
          {health && (
            <div style={{ display: 'flex', gap: 8, marginBottom: 4 }}>
              <span style={{
                fontSize: 10, fontFamily: 'var(--tab-font)', letterSpacing: '0.08em',
                color: health.status === 'ok' ? 'var(--green)' : 'var(--red)',
              }}>
                {health.status === 'ok' ? '● API Connected' : '○ API Offline'}
              </span>
              {health.demucs_available === false && (
                <span style={{ fontSize: 10, fontFamily: 'var(--tab-font)', color: 'var(--amber)' }}>
                  ⚠ Demucs missing
                </span>
              )}
            </div>
          )}

          {/* Left panel tabs */}
          <div style={{ display: 'flex', gap: 0, marginTop: 8 }}>
            {PANEL_TABS.map(tab => (
              <button
                key={tab}
                onClick={() => setLeftTab(tab)}
                style={{
                  flex: 1,
                  padding: '7px 0',
                  background: 'none', border: 'none',
                  borderBottom: `2px solid ${leftTab === tab ? 'var(--amber)' : 'transparent'}`,
                  color: leftTab === tab ? 'var(--amber)' : 'var(--text-muted)',
                  fontFamily: 'var(--tab-font)', fontSize: 10,
                  letterSpacing: '0.1em', textTransform: 'uppercase',
                  cursor: 'pointer', transition: 'all 0.15s ease',
                }}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {/* Left panel content */}
        <div style={{ flex: 1, overflowY: 'auto', padding: 20 }}>
          {leftTab === 'Input' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              <InputPanel
                onSubmitFile={handleFileSubmit}
                onSubmitYouTube={handleYouTubeSubmit}
                isProcessing={isProcessing}
              />

              {/* Processing status */}
              {isProcessing && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontFamily: 'var(--tab-font)', fontSize: 11, color: 'var(--text-secondary)' }}>
                      {message}
                    </span>
                    <span style={{ fontFamily: 'var(--tab-font)', fontSize: 11, color: 'var(--amber)' }}>
                      {progress}%
                    </span>
                  </div>
                  <div className="progress-bar-track">
                    <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
                  </div>
                  <button onClick={reset} className="btn btn-ghost" style={{ fontSize: 11, padding: '6px 12px' }}>
                    Cancel
                  </button>
                </div>
              )}

              {/* Error */}
              {isError && (
                <div style={{
                  padding: 12, borderRadius: 6,
                  border: '1px solid var(--red)', background: 'rgba(192,57,43,0.08)',
                  fontFamily: 'var(--tab-font)', fontSize: 12, color: 'var(--red-light)',
                }}>
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>Processing failed</div>
                  <div style={{ color: 'var(--text-secondary)' }}>{error}</div>
                  <button onClick={reset} className="btn btn-ghost" style={{ marginTop: 10, fontSize: 11, padding: '4px 10px' }}>
                    Try again
                  </button>
                </div>
              )}

              {/* Success stats */}
              {isDone && tabData && (
                <div style={{
                  padding: 12, borderRadius: 6,
                  border: '1px solid rgba(39,174,96,0.3)', background: 'rgba(39,174,96,0.05)',
                  display: 'flex', flexDirection: 'column', gap: 8,
                }}>
                  <div style={{ fontFamily: 'var(--tab-font)', fontSize: 10, color: 'var(--green)', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                    ✓ Tab Generated
                  </div>
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    <span className="badge badge-gray">{tabData.notes?.length || 0} notes</span>
                    <span className="badge badge-gray">{tabData.lines?.length || 0} lines</span>
                    {tabData.warnings?.length > 0 && (
                      <span className="badge badge-red">{tabData.warnings.length} warning{tabData.warnings.length > 1 ? 's' : ''}</span>
                    )}
                  </div>
                  {/* Exports */}
                  {songId && (
                    <div style={{ display: 'flex', gap: 8 }}>
                      <a href={pdfUrl(songId)} target="_blank" className="btn btn-ghost" style={{ flex: 1, justifyContent: 'center', fontSize: 11, padding: '6px 0', textDecoration: 'none' }}>
                        ↓ PDF
                      </a>
                      <a href={txtUrl(songId)} target="_blank" className="btn btn-ghost" style={{ flex: 1, justifyContent: 'center', fontSize: 11, padding: '6px 0', textDecoration: 'none' }}>
                        ↓ TXT
                      </a>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {leftTab === 'Settings' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              <ModeSelector
                instrument={instrument}
                mode={mode}
                onInstrumentChange={setInstrument}
                onModeChange={setMode}
              />
              <div className="divider" />
              <TransposeControl
                transpose={transpose}
                onTransposeChange={setTranspose}
                bpm={bpm}
                onBpmChange={setBpm}
              />
            </div>
          )}

          {leftTab === 'Library' && (
            <SongLibrary
              onLoadSong={handleLoadFromLibrary}
              currentSongId={songId}
            />
          )}
        </div>
      </aside>

      {/* ── Main content area ─────────────────────────────────────────────── */}
      <main style={{
        flex: 1, display: 'flex', flexDirection: 'column',
        overflow: 'hidden',
        minWidth: 0,
      }}>
        {/* Main header */}
        <div style={{
          padding: '16px 24px',
          borderBottom: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          flexShrink: 0,
        }}>
          <div>
            {tabData ? (
              <div>
                <div style={{ fontFamily: 'var(--body-font)', fontSize: 18, fontWeight: 600, color: 'var(--text-primary)' }}>
                  {tabData.title || 'Untitled Track'}
                </div>
                {tabData.artist && (
                  <div style={{ fontSize: 13, color: 'var(--text-muted)', fontStyle: 'italic' }}>
                    {tabData.artist}
                  </div>
                )}
              </div>
            ) : (
              <div style={{ fontFamily: 'var(--body-font)', fontSize: 16, color: 'var(--text-muted)', fontStyle: 'italic' }}>
                Upload a track or select from library...
              </div>
            )}
          </div>

          {/* Right tab switcher */}
          <div style={{ display: 'flex', gap: 0 }}>
            {['Fretboard', 'Tab'].map(tab => (
              <button
                key={tab}
                onClick={() => setRightTab(tab)}
                style={{
                  padding: '8px 18px',
                  background: rightTab === tab ? 'var(--amber)' : 'var(--bg-elevated)',
                  color: rightTab === tab ? '#0d0d0f' : 'var(--text-secondary)',
                  border: '1px solid var(--border)',
                  fontFamily: 'var(--tab-font)', fontSize: 11,
                  letterSpacing: '0.08em', textTransform: 'uppercase',
                  cursor: 'pointer', transition: 'all 0.15s ease',
                  borderRadius: tab === 'Fretboard' ? '4px 0 0 4px' : '0 4px 4px 0',
                  marginLeft: tab === 'Tab' ? -1 : 0,
                }}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {/* Warnings */}
        {warnings.length > 0 && (
          <div style={{ padding: '12px 24px 0' }}>
            <WarningBanner warnings={warnings} />
          </div>
        )}

        {/* Main visualization area */}
        <div style={{ flex: 1, overflow: 'auto', padding: 24 }}>
          {!tabData && !isProcessing && (
            <div style={{
              height: '100%', display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center', gap: 16,
            }}>
              {/* Decorative dombyra strings */}
              <svg width="280" height="120" viewBox="0 0 280 120">
                <line x1="20" y1="40" x2="260" y2="40" stroke="#2a2010" strokeWidth="2" />
                <line x1="20" y1="70" x2="260" y2="70" stroke="#2a2010" strokeWidth="3" />
                {[60, 100, 140, 180, 220].map((x, i) => (
                  <g key={i}>
                    <line x1={x} y1="28" x2={x} y2="82" stroke="#1c1508" strokeWidth="1" />
                    <circle cx={x} cy={40} r="5" fill="#1c3a5c" />
                    <circle cx={x} cy={70} r="5" fill="#1c2a40" />
                  </g>
                ))}
                <rect x="20" y="32" width="6" height="44" fill="#c8a84b" rx="2" />
                <text x="140" y="104" textAnchor="middle" fill="#2a2010" fontSize="11" fontFamily="'JetBrains Mono'" letterSpacing="0.15em">
                  G | - - - - - - - - - -
                </text>
                <text x="140" y="118" textAnchor="middle" fill="#1c1508" fontSize="11" fontFamily="'JetBrains Mono'" letterSpacing="0.15em">
                  D | - - - - - - - - - -
                </text>
              </svg>
              <div style={{ fontFamily: 'var(--body-font)', fontSize: 16, color: 'var(--text-muted)', fontStyle: 'italic', textAlign: 'center' }}>
                Upload a track or select from the library<br />
                to generate dombyra tablature
              </div>
            </div>
          )}

          {tabData && (
            <div className="fade-in">
              {rightTab === 'Fretboard' ? (
                <FretboardVisualizer
                  tabData={tabData}
                  currentTime={currentTime}
                  playbackActive={playbackActive}
                />
              ) : (
                <TabDisplay
                  tabData={tabData}
                  currentTime={currentTime}
                  playbackActive={playbackActive}
                />
              )}
            </div>
          )}
        </div>

        {/* Playback bar (pinned to bottom) */}
        <div style={{
          borderTop: '1px solid var(--border)',
          padding: '16px 24px',
          background: 'var(--bg-panel)',
          flexShrink: 0,
        }}>
          <PlaybackControls
            tabData={tabData}
            onTimeUpdate={handleTimeUpdate}
          />
        </div>
      </main>
    </div>
  )
}

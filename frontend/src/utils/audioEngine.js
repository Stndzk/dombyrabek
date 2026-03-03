// utils/audioEngine.js — WebAudio API-based dombyra playback engine
//
// Synthesizes dombyra-like tones using the Web Audio API.
// Plucked string simulation using bandpass filter to approximate dombyra timbre.

const MIDI_NOTE_TO_HZ = (midi) => 440 * Math.pow(2, (midi - 69) / 12)

class DombyraAudioEngine {
  constructor() {
    this.ctx = null
    this.masterGain = null
    this.isPlaying = false
    this.scheduledSources = []
    this.startTime = 0
    this._onTimeUpdate = null
    this._animFrameId = null
  }

  _ensureContext() {
    if (!this.ctx || this.ctx.state === 'closed') {
      const AudioContext = window.AudioContext || window.webkitAudioContext
      this.ctx = new AudioContext()
      this.masterGain = this.ctx.createGain()
      this.masterGain.gain.value = 0.7
      this.masterGain.connect(this.ctx.destination)
    }
    // Always resume — browser suspends AudioContext until user gesture
    if (this.ctx.state === 'suspended') {
      this.ctx.resume()
    }
  }

  /**
   * Synthesize a plucked string tone at a given frequency.
   * Uses filtered sawtooth + triangle oscillator pair with exponential decay.
   */
  _playNote(frequency, startTime, duration, velocity = 0.8) {
    const ctx = this.ctx

    const gain = ctx.createGain()
    gain.connect(this.masterGain)

    // Decay envelope — plucked string dies quickly
    const amp = Math.min(1, velocity * 0.6)
    gain.gain.setValueAtTime(0.001, startTime)
    gain.gain.linearRampToValueAtTime(amp, startTime + 0.005) // fast attack
    gain.gain.exponentialRampToValueAtTime(0.001, startTime + Math.min(duration * 2.5, 3.5))

    // Oscillator 1: fundamental (sawtooth for brightness)
    const osc1 = ctx.createOscillator()
    osc1.type = 'sawtooth'
    osc1.frequency.value = frequency

    // Oscillator 2: slight detune for warmth
    const osc2 = ctx.createOscillator()
    osc2.type = 'triangle'
    osc2.frequency.value = frequency * 1.0025

    // Bandpass filter centered around 2x fundamental — dombyra timbre is mid-forward
    const bandpass = ctx.createBiquadFilter()
    bandpass.type = 'bandpass'
    bandpass.frequency.value = frequency * 2.2
    bandpass.Q.value = 1.5

    // Low-pass to remove harsh high frequencies
    const lowpass = ctx.createBiquadFilter()
    lowpass.type = 'lowpass'
    lowpass.frequency.value = Math.min(frequency * 6, 5000)
    lowpass.Q.value = 0.8

    // Chain: oscs → bandpass → lowpass → gain → master
    osc1.connect(bandpass)
    osc2.connect(bandpass)
    bandpass.connect(lowpass)
    lowpass.connect(gain)

    const stopTime = startTime + Math.min(duration * 3, 4.0)
    osc1.start(startTime)
    osc2.start(startTime)
    osc1.stop(stopTime)
    osc2.stop(stopTime)

    return { osc1, osc2, gain }
  }

  /**
   * Play back a sequence of note events.
   * Must be called from a user gesture (click) for AudioContext to work.
   *
   * @param {Array} notes - Array of {pitch, onset, offset, velocity} objects
   * @param {Function} onTimeUpdate - Called with current playback time in seconds
   */
  play(notes, onTimeUpdate) {
    if (!notes || notes.length === 0) return

    // Always create fresh context on play to avoid stale suspended state
    this._ensureContext()

    // Stop any previous playback
    this.stop()

    this.isPlaying = true
    this._onTimeUpdate = onTimeUpdate
    this.scheduledSources = []

    // Wait for context to actually resume before scheduling
    const startWhenReady = () => {
      if (this.ctx.state === 'suspended') {
        this.ctx.resume().then(startWhenReady)
        return
      }

      // Small offset to give browser time to schedule
      this.startTime = this.ctx.currentTime + 0.15

      // Schedule all notes
      for (const note of notes) {
        const freq = MIDI_NOTE_TO_HZ(note.pitch)
        const onset = this.startTime + note.onset
        const duration = Math.max(0.05, note.offset - note.onset)
        const vel = (note.velocity || 64) / 127

        const sources = this._playNote(freq, onset, duration, vel)
        this.scheduledSources.push(sources)
      }

      const totalDuration = Math.max(...notes.map(n => n.offset))

      // Animation loop to report playback position
      const animate = () => {
        if (!this.isPlaying) return

        const elapsed = this.ctx.currentTime - this.startTime

        if (elapsed >= totalDuration) {
          this.isPlaying = false
          onTimeUpdate && onTimeUpdate(totalDuration)
          return
        }

        onTimeUpdate && onTimeUpdate(Math.max(0, elapsed))
        this._animFrameId = requestAnimationFrame(animate)
      }

      this._animFrameId = requestAnimationFrame(animate)
    }

    // Kick off resume + scheduling
    this.ctx.resume().then(startWhenReady).catch(err => {
      console.error('AudioContext resume failed:', err)
    })
  }

  stop() {
    this.isPlaying = false

    if (this._animFrameId) {
      cancelAnimationFrame(this._animFrameId)
      this._animFrameId = null
    }

    for (const sources of this.scheduledSources) {
      try { sources.osc1.stop() } catch {}
      try { sources.osc2.stop() } catch {}
    }
    this.scheduledSources = []
  }

  setVolume(v) {
    if (this.masterGain) {
      this.masterGain.gain.value = Math.max(0, Math.min(1, v))
    }
  }
}

// Singleton instance
export const audioEngine = new DombyraAudioEngine()
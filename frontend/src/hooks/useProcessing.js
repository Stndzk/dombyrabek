// hooks/useProcessing.js — React hook for managing the processing pipeline

import { useState, useCallback, useRef } from 'react'
import {
  uploadFile, processFile, processYouTube,
  pollStatus, getSong,
} from '../utils/api.js'

const INITIAL_STATE = {
  phase: 'idle',        // idle | uploading | processing | done | error
  progress: 0,
  message: '',
  error: null,
  tabData: null,
  songId: null,
}

export function useProcessing() {
  const [state, setState] = useState(INITIAL_STATE)
  const abortRef = useRef(false)

  const update = (patch) => setState(prev => ({ ...prev, ...patch }))

  const reset = useCallback(() => {
    abortRef.current = true
    setState(INITIAL_STATE)
  }, [])

  /**
   * Process an uploaded file through the full pipeline.
   */
  const processAudioFile = useCallback(async (file, options = {}) => {
    abortRef.current = false
    update({ phase: 'uploading', progress: 5, message: 'Uploading file...', error: null })

    try {
      // Step 1: Upload
      const uploaded = await uploadFile(file)
      if (abortRef.current) return

      update({ phase: 'processing', progress: 15, message: 'Starting pipeline...' })

      // Step 2: Kick off processing
      const job = await processFile({
        file_id: uploaded.file_id,
        instrument: options.instrument || 'vocals',
        mode: options.mode || 'full',
        transpose: options.transpose || 0,
        upper_tuning: options.upperTuning || 50,
        lower_tuning: options.lowerTuning || 55,
        bpm: options.bpm || 120,
        title: options.title || file.name.replace(/\.[^.]+$/, ''),
        artist: options.artist || '',
        save_to_library: true,
      })

      // Step 3: Poll for completion
      const result = await pollStatus(job.job_id, (statusData) => {
        if (abortRef.current) return
        const phaseMsg = getPhaseMessage(statusData.progress)
        update({ progress: statusData.progress, message: phaseMsg })
      })

      if (abortRef.current) return

      update({
        phase: 'done',
        progress: 100,
        message: 'Complete!',
        tabData: result.tab,
        songId: result.song_id,
      })
    } catch (err) {
      if (!abortRef.current) {
        update({ phase: 'error', error: err.message, message: '' })
      }
    }
  }, [])

  /**
   * Process a YouTube URL.
   */
  const processYouTubeUrl = useCallback(async (url, options = {}) => {
    abortRef.current = false
    update({ phase: 'processing', progress: 5, message: 'Queuing YouTube download...', error: null })

    try {
      const job = await processYouTube({
        url,
        instrument: options.instrument || 'vocals',
        mode: options.mode || 'full',
        title: options.title || '',
        artist: options.artist || '',
        save_to_library: true,
      })

      const result = await pollStatus(job.job_id, (statusData) => {
        if (abortRef.current) return
        const phaseMsg = statusData.progress < 15
          ? 'Downloading from YouTube...'
          : getPhaseMessage(statusData.progress)
        update({ progress: statusData.progress, message: phaseMsg })
      })

      if (abortRef.current) return

      update({
        phase: 'done',
        progress: 100,
        message: 'Complete!',
        tabData: result.tab,
        songId: result.song_id,
      })
    } catch (err) {
      if (!abortRef.current) {
        update({ phase: 'error', error: err.message, message: '' })
      }
    }
  }, [])

  /**
   * Load a song from the library.
   */
  const loadFromLibrary = useCallback(async (songId) => {
    update({ phase: 'processing', progress: 50, message: 'Loading from library...' })
    try {
      const data = await getSong(songId)
      update({
        phase: 'done',
        progress: 100,
        tabData: data.tab,
        songId,
        message: '',
      })
    } catch (err) {
      update({ phase: 'error', error: err.message })
    }
  }, [])

  return {
    ...state,
    processAudioFile,
    processYouTubeUrl,
    loadFromLibrary,
    reset,
  }
}

function getPhaseMessage(progress) {
  if (progress < 20) return 'Preparing audio...'
  if (progress < 35) return 'Separating stems with Demucs...'
  if (progress < 55) return 'Transcribing pitches with Basic Pitch...'
  if (progress < 65) return 'Quantizing notes...'
  if (progress < 75) return 'Mapping to dombyra positions...'
  if (progress < 85) return 'Optimizing fingering (DP)...'
  if (progress < 95) return 'Rendering tablature...'
  return 'Saving to library...'
}

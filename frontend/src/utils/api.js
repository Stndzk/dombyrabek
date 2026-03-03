// utils/api.js — API client helpers

const BASE = '/api'

async function handleResponse(res) {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function uploadFile(file) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/upload`, { method: 'POST', body: form })
  return handleResponse(res)
}

export async function processFile(params) {
  const res = await fetch(`${BASE}/process`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  })
  return handleResponse(res)
}

export async function processYouTube(params) {
  const res = await fetch(`${BASE}/youtube`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  })
  return handleResponse(res)
}

export async function pollStatus(jobId, onProgress, intervalMs = 1500) {
  return new Promise((resolve, reject) => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${BASE}/status/${jobId}`)
        const data = await handleResponse(res)
        onProgress(data)
        if (data.status === 'done') {
          clearInterval(interval)
          resolve(data.result)
        } else if (data.status === 'error') {
          clearInterval(interval)
          reject(new Error(data.error))
        }
      } catch (e) {
        clearInterval(interval)
        reject(e)
      }
    }, intervalMs)
  })
}

export async function getLibrary() {
  const res = await fetch(`${BASE}/library`)
  return handleResponse(res)
}

export async function getSong(songId) {
  const res = await fetch(`${BASE}/library/${songId}`)
  return handleResponse(res)
}

export async function deleteSong(songId) {
  const res = await fetch(`${BASE}/library/${songId}`, { method: 'DELETE' })
  return handleResponse(res)
}

export function pdfUrl(songId) {
  return `${BASE}/export/pdf/${songId}`
}

export function txtUrl(songId) {
  return `${BASE}/export/txt/${songId}`
}

export async function checkHealth() {
  try {
    const res = await fetch(`${BASE}/health`)
    return handleResponse(res)
  } catch {
    return { status: 'offline' }
  }
}

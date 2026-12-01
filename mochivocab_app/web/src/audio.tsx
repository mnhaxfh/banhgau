import { useEffect, useRef, useState } from 'react'
import { LoaderCircle, Turtle, Volume2 } from 'lucide-react'
import { api, apiFetch, audioUrl, hasApiToken } from './api'

let stopCurrent: (() => void) | null = null

type Props = {
  word?: string; source?: string; speechPath?: string; autoPlay?: boolean; compact?: boolean
  onPlaying?: () => void; onFailure?: () => void
}

export function Pronunciation({ word, source, speechPath, autoPlay, compact, onPlaying, onFailure }: Props) {
  const [status, setStatus] = useState<'idle' | 'loading' | 'playing' | 'error' | 'blocked'>('idle')
  const callbacks = useRef({ onPlaying, onFailure })
  callbacks.current = { onPlaying, onFailure }
  const stop = useRef<(() => void) | null>(null)
  const url = source ?? (word ? audioUrl(word) : '')

  function play(rate: number) {
    if (!url) return
    stopCurrent?.()
    const authenticated = hasApiToken()
    const audio = new Audio(authenticated ? undefined : url)
    audio.playbackRate = rate
    const request = new AbortController()
    let usingSpeech = false
    let active = true
    let timer: number | undefined
    let fallbackStarted = false
    let objectUrl: string | undefined
    const speech = window.speechSynthesis

    function finish() {
      if (!active) return
      cancel()
      setStatus('idle')
    }
    function cancel() {
      active = false
      request.abort()
      window.clearTimeout(timer)
      audio.onplaying = audio.onended = audio.onerror = null
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
      if (usingSpeech) speech.cancel()
      if (stopCurrent === interrupt) stopCurrent = null
      if (stop.current === cancel) stop.current = null
    }
    function interrupt() { cancel(); setStatus('idle') }
    function fail(blocked = false) {
      if (!active) return
      cancel()
      setStatus(blocked ? 'blocked' : 'error')
      if (!blocked) callbacks.current.onFailure?.()
    }
    function playing() {
      if (!active) return
      window.clearTimeout(timer)
      setStatus('playing')
      callbacks.current.onPlaying?.()
    }
    async function fallback(error?: unknown) {
      if (!active || fallbackStarted) return
      if (error instanceof DOMException && error.name === 'NotAllowedError') { fail(true); return }
      fallbackStarted = true
      window.clearTimeout(timer)
      audio.onplaying = audio.onended = audio.onerror = null
      audio.pause()
      const voices = speech?.getVoices().filter(voice => /^en(?:-|$)/i.test(voice.lang)) ?? []
      if (!voices.length) { fail(); return }
      timer = window.setTimeout(() => fail(), 6000)
      try {
        const text = word || (speechPath && (await api<{ word: string }>(speechPath, { signal: request.signal })).word)
        if (!active) return
        if (!text) { fail(); return }
        const utterance = new SpeechSynthesisUtterance(text)
        utterance.voice = voices.find(voice => voice.localService && voice.lang.startsWith('en-US')) ?? voices[0]
        utterance.lang = utterance.voice.lang
        utterance.rate = rate
        utterance.onstart = playing
        utterance.onend = finish
        utterance.onerror = () => fail()
        usingSpeech = true
        speech.speak(utterance)
      } catch { fail() }
    }

    stop.current = cancel
    stopCurrent = interrupt
    setStatus('loading')
    audio.onplaying = playing
    audio.onended = finish
    audio.onerror = () => void fallback()
    timer = window.setTimeout(() => void fallback(), 16000)
    if (authenticated) {
      apiFetch(url, { signal: request.signal }).then(async response => {
        if (!response.ok) throw new Error('Audio unavailable')
        const bytes = await response.blob()
        if (!active || fallbackStarted) return
        objectUrl = URL.createObjectURL(bytes)
        audio.src = objectUrl
        await audio.play()
      }).catch(fallback)
    } else {
      audio.play().catch(fallback)
    }
  }

  useEffect(() => {
    setStatus('idle')
    const timer = autoPlay ? window.setTimeout(() => play(1), 120) : undefined
    return () => { window.clearTimeout(timer); stop.current?.() }
  }, [url, autoPlay])

  const loading = status === 'loading'
  return <div className={`pronunciation ${compact ? 'pronunciation--compact' : ''}`}>
    <div className="sound-actions">
      <button className="sound-button" onClick={() => play(1)} disabled={loading} aria-label="Nghe phát âm chuẩn" type="button">
        {loading ? <LoaderCircle className="spin" size={19} /> : <Volume2 size={19} />}{!compact && 'Chuẩn · 1×'}
      </button>
      {!compact && <button className="sound-button" onClick={() => play(.7)} disabled={loading} aria-label="Nghe phát âm chậm" type="button"><Turtle size={19} /> Chậm · 0,7×</button>}
    </div>
    {status === 'error' && <p className="audio-error" role="alert">Chưa phát được âm thanh. Hãy thử lại.</p>}
    {status === 'blocked' && <p className="audio-error" role="status">Bấm nút nghe để phát âm thanh.</p>}
  </div>
}

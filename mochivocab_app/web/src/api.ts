import { useEffect, useState } from 'react'

export interface Word { word: string; phonetic: string; pos: string; meaning_vi: string }
export interface Entry extends Word { entry_id: number; saved: boolean }
export interface Vocabulary extends Word {
  id: number; word_id: number; stage: number; next_review_at: string; due: boolean
  review_count: number; correct_count: number; wrong_count: number
}
export interface NotebookData { words: Vocabulary[]; due_count: number; wait_message: string; next_at: string | null }
export interface Overall {
  total_vocab: number; words_due_today: number; words_learned: number; words_mastered: number
  stage_counts: Record<number, number>; stage_due_counts: Record<number, number>
  learning_streak_days: number; total_reviews_count: number; overall_accuracy: number
  avg_response_time: number; reviews_today: number
}
export interface Dashboard { stats: Overall; next_at: string | null; wait_message: string }
export interface Statistics {
  overall: Overall
  activity: { day_str: string; day_label: string; review_count: number; correct_count: number }[]
  question_types: { question_type: string; total_count: number; correct_count: number; accuracy: number }[]
  hardest_words: Vocabulary[]
}
export type IntervalUnit = 'minute' | 'hour' | 'day'
export interface ReviewInterval { value: number; unit: IntervalUnit }
export interface Preferences {
  downgrade_policy: 'step_down' | 'reset'; theme: 'light' | 'dark'; auto_play_audio: boolean
  stage_intervals: ReviewInterval[]
}
export type QuestionType = 'flashcard' | 'typing' | 'listening' | 'context' | 'active_recall'
export type TypingSlot = { kind: 'letter'; hint?: string } | { kind: 'separator'; text: string }
export interface Question {
  id: string; type: QuestionType; stage: number; prompt: string; subtitle: string; hint: string
  options: string[]; audio_word: string; listening_ready: boolean; index: number; total: number
  typing_slots?: TypingSlot[]
}
export interface Feedback { correct: boolean | null; submitted: string; stage_before: number; stage_after: number | null }
export interface Summary {
  total_words: number; reviewed_count: number; correct_count: number; wrong_count: number; skipped_count: number
  accuracy: number; words_up: number; words_down: number; avg_response_time: number; needs_practice: Vocabulary[]
}
export interface Session {
  id: string; phase: 'question' | 'revealed' | 'feedback' | 'complete' | 'closed'; auto_play: boolean
  question?: Question; feedback?: Feedback; summary?: Summary; has_more?: boolean; wait_message?: string
  details?: Word & { illustration: boolean; example: string; correct_answer: string }
}
export type Action = 'reveal' | 'heard' | 'audio_error' | 'answer' | 'skip' | 'next' | 'exit' | 'more'

export class ApiError extends Error {
  constructor(readonly status: number, message: string) { super(message) }
}

let accessToken: string | null = null
export function setApiToken(token: string | null) { accessToken = token }
export function hasApiToken() { return accessToken !== null }

export function apiFetch(path: string, options?: RequestInit) {
  const headers = new Headers(options?.headers)
  if (options?.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  if (accessToken && path.startsWith('/api/') && path !== '/api/config') headers.set('Authorization', `Bearer ${accessToken}`)
  return fetch(path, { ...options, headers })
}

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await apiFetch(`/api${path}`, options)
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    const message = typeof error?.detail === 'string' ? error.detail : 'Chưa thực hiện được yêu cầu. Hãy thử lại.'
    throw new ApiError(response.status, message)
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

export function useResource<T>(path: string, revision = 0) {
  const [state, setState] = useState<{ path: string; data: T | null; error: string }>({ path, data: null, error: '' })
  const [reload, setReload] = useState(0)
  useEffect(() => {
    const request = new AbortController()
    api<T>(path, { signal: request.signal })
      .then(data => { if (!request.signal.aborted) setState({ path, data, error: '' }) })
      .catch(error => { if (!request.signal.aborted) setState({ path, data: null, error: error.message }) })
    return () => request.abort()
  }, [path, revision, reload])
  return { data: state.path === path ? state.data : null, error: state.path === path ? state.error : '', retry: () => setReload(x => x + 1) }
}

export function useDebounced(value: string, delay = 180) {
  const [result, setResult] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setResult(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return result
}

export const number = (value: number) => new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 }).format(value)
export function dateTime(value: string) {
  const date = new Date(value.replace(' ', 'T'))
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'short', timeStyle: 'short',
  }).format(date)
}
export const audioUrl = (word: string) => `/api/audio?word=${encodeURIComponent(word)}`

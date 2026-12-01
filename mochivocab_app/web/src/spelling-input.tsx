import { useId, useLayoutEffect, useRef, useState, type RefObject } from 'react'
import type { TypingSlot } from './api'

type Props = {
  slots: TypingSlot[]; value: string; disabled: boolean
  inputRef: RefObject<HTMLInputElement | null>; onChange: (value: string) => void
}

export function SpellingInput({ slots, value, disabled, inputRef, onChange }: Props) {
  const inputId = useId()
  const descriptionId = useId()
  const viewport = useRef<HTMLDivElement>(null)
  const caretMarker = useRef<HTMLSpanElement>(null)
  const [caret, setCaret] = useState(0)

  // Match the word layout while leaving the native input value intact for grading and editing.
  const occupied = Array.from(value.trimStart().replace(/\s+/gu, ' ').normalize('NFC')).length
  const remaining = slots.slice(occupied)
  let letterNumber = 0
  const hints: string[] = []
  for (const slot of slots) {
    if (slot.kind !== 'letter') continue
    letterNumber += 1
    if (slot.hint) hints.push(`Chữ ${letterNumber} là ${slot.hint}.`)
  }

  function syncCaret(input: HTMLInputElement) {
    setCaret((input.selectionDirection === 'backward' ? input.selectionStart : input.selectionEnd) ?? 0)
  }

  useLayoutEffect(() => {
    const scroll = viewport.current
    const marker = caretMarker.current
    if (!scroll || !marker || document.activeElement !== inputRef.current) return
    if (caret === 0) {
      scroll.scrollLeft = 0
      return
    }
    const bounds = scroll.getBoundingClientRect()
    const x = marker.getBoundingClientRect().left
    const inset = 12
    if (x > bounds.right - inset) scroll.scrollLeft += x - bounds.right + inset
    else if (x < bounds.left + inset) scroll.scrollLeft += x - bounds.left - inset
  }, [value, caret, inputRef])

  return <div className="spelling-answer">
    <label htmlFor={inputId}>Từ hoặc cụm từ tiếng Anh</label>
    <span id={descriptionId} className="spelling-description">{letterNumber} chữ. {hints.join(' ')}</span>
    <div className="spelling-viewport" ref={viewport}>
      <div className="spelling-track">
        <span id="spelling-hint" className="spelling-slots" aria-hidden="true">
          <span className="spelling-entered">{value.slice(0, caret)}</span>
          <span className="spelling-caret-marker" ref={caretMarker} />
          <span className="spelling-entered">{value.slice(caret)}</span>
          {remaining.map((slot, index) => slot.kind === 'separator'
            ? <span className="spelling-ghost" key={occupied + index}>{slot.text}</span>
            : <span className={slot.hint ? 'spelling-ghost' : 'spelling-blank'} key={occupied + index}>{slot.hint ?? '_'}</span>)}
        </span>
        <input id={inputId} ref={inputRef} lang="en" aria-describedby={descriptionId} value={value}
          maxLength={512} autoComplete="off" autoCapitalize="off" spellCheck={false} disabled={disabled}
          onFocus={event => syncCaret(event.currentTarget)} onSelect={event => syncCaret(event.currentTarget)}
          onChange={event => { onChange(event.currentTarget.value); syncCaret(event.currentTarget) }} />
      </div>
    </div>
  </div>
}

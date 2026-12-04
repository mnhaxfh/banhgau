import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Check, CircleAlert, Clock3, Layers, RotateCcw, Target, X } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, api, number, useResource, type Action, type Question, type Session, type Summary } from './api'
import { Pronunciation } from './audio'
import { Bear } from './mascot'
import { useApp } from './shell'
import { SpellingInput } from './spelling-input'
import { Button, ButtonLink, Confirm, Empty, Notice, ResourceState, StageBadge, stages } from './ui'

type Dispatch = (action: Action, answer?: string) => Promise<void>

function Example({ sentence, answer }: { sentence: string; answer: string }) {
  const index = sentence.toLowerCase().indexOf(answer.toLowerCase())
  if (!sentence) return null
  return <p className="example" lang="en">{index === -1 ? sentence : <>
    {sentence.slice(0, index)}<strong>{sentence.slice(index, index + answer.length)}</strong>{sentence.slice(index + answer.length)}
  </>}</p>
}

function Detail({ data }: { data: NonNullable<Session['details']> }) {
  return <div className="study-detail">
    {data.illustration && <img src={`/api/illustration?word=${encodeURIComponent(data.word)}`} alt={`Minh họa từ ${data.word}`} />}
    <div className="definition">{data.pos && <span className="pill">{data.pos}</span>}<p>{data.meaning_vi}</p></div>
    <Example sentence={data.example} answer={data.correct_answer} />
  </div>
}

function StudySummary({ summary, session, dispatch, pending, error }: {
  summary: Summary; session: Session; dispatch: Dispatch; pending: boolean; error: string
}) {
  return <main className="study-completion page">
    <Bear mood="celebrate" className="completion-bear" />
    <h1>Hoàn thành phiên ôn!</h1>
    <p>{summary.correct_count} đúng · {summary.wrong_count} sai · {summary.skipped_count} bỏ qua</p>
    <div className="completion-metrics">
      <div className="card tone-orange"><Layers /><span>Đã ôn</span><strong>{summary.reviewed_count} từ</strong></div>
      <div className="card tone-blue"><Target /><span>Độ chính xác</span><strong>{summary.reviewed_count ? `${number(summary.accuracy)}%` : '—'}</strong></div>
      <div className="card tone-green"><Clock3 /><span>Phản hồi TB</span><strong>{summary.reviewed_count ? `${number(summary.avg_response_time)} giây` : '—'}</strong></div>
    </div>
    <div className="completion-stages"><span>Thăng mốc <strong>{summary.words_up}</strong></span><span>Giảm mốc <strong>{summary.words_down}</strong></span></div>
    {summary.needs_practice.length > 0 && <section className="practice card"><h2>Từ cần ôn lại</h2><ul>{summary.needs_practice.map(word => <li className="pill" key={word.id}>{word.word}</li>)}</ul></section>}
    {!session.has_more && session.wait_message && <p className="wait-message">{session.wait_message}</p>}
    <Notice>{error}</Notice>
    <div className="actions completion-actions">
      {session.has_more ? <><ButtonLink to="/on-tap" variant="secondary">Hoàn tất</ButtonLink>
        <Button onClick={() => dispatch('more')} disabled={pending}><RotateCcw size={18} /> Ôn thêm</Button></> : <ButtonLink to="/on-tap">Hoàn tất</ButtonLink>}
    </div>
  </main>
}

function StudyQuestion({ session, question, dispatch, pending, error, exit }: {
  session: Session; question: Question; dispatch: Dispatch; pending: boolean; error: string; exit: () => void
}) {
  const [typed, setTyped] = useState('')
  const [selected, setSelected] = useState('')
  const [audioFailure, setAudioFailure] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const primaryRef = useRef<HTMLDivElement>(null)
  const focusMain = () => primaryRef.current?.querySelector<HTMLButtonElement>('button')?.focus()
  const phase = session.phase
  const feedback = session.feedback
  const details = session.details
  const stage = stages[question.stage - 1]
  const flashcard = question.type === 'flashcard'
  const listening = question.type === 'listening'
  const writing = !flashcard && !listening
  const spellingSlots = question.type === 'typing' ? question.typing_slots : undefined
  const inadequate = listening && question.options.length < 2
  const listeningPath = `/reviews/${session.id}`
  const ready = question.listening_ready && !audioFailure
  const showOptions = listening && !inadequate
  const canAnswer = writing ? /[^\s!"#$%&'()*+,\-./:;<=>?@[\]\\^_`{|}~]/.test(typed) : !!selected && ready

  function selectOption(option: string) {
    setSelected(option)
    window.requestAnimationFrame(focusMain)
  }

  useEffect(() => {
    if (writing && phase === 'question') inputRef.current?.focus()
    else if (phase === 'feedback' || flashcard) focusMain()
  }, [phase, flashcard, writing])

  useEffect(() => {
    if (!listening || phase !== 'question' || !ready || pending) return
    function hotkey(event: KeyboardEvent) {
      if (event.defaultPrevented || event.repeat || event.altKey || event.ctrlKey || event.metaKey || document.querySelector('dialog[open]')) return
      if (/^[1-4]$/.test(event.key)) {
        const option = question.options[Number(event.key) - 1]
        if (!option) return
        event.preventDefault()
        selectOption(option)
      }
    }
    window.addEventListener('keydown', hotkey)
    return () => window.removeEventListener('keydown', hotkey)
  }, [listening, phase, ready, pending, question.options])

  function submit(event: FormEvent) {
    event.preventDefault()
    if (phase === 'question' && canAnswer) void dispatch('answer', writing ? typed : selected)
  }

  let action: ReactNode
  if (phase === 'feedback') {
    action = <Button variant={feedback?.correct === false ? 'danger' : 'primary'} disabled={pending} onClick={() => dispatch('next')}>Tiếp tục</Button>
  } else if (flashcard) {
    action = <Button disabled={pending} onClick={() => dispatch(phase === 'revealed' ? 'answer' : 'reveal', phase === 'revealed' ? 'remembered' : '')}>
      {phase === 'revealed' ? 'Đã nhớ' : 'Lật thẻ'}</Button>
  } else if (inadequate || audioFailure) {
    action = <Button disabled={pending} variant="info" onClick={() => dispatch('skip')}>Bỏ qua câu này</Button>
  } else {
    action = <Button type="submit" form="study-answer" disabled={!canAnswer || pending}>Kiểm tra</Button>
  }

  const prompt = phase === 'feedback' && details ? details.word : question.prompt
  const subtitle = details ? details.phonetic : question.subtitle
  const reviewAudio = details?.word || question.audio_word
  const tone = feedback?.correct === true ? 'correct' : feedback?.correct === false ? 'wrong' : 'neutral'
  const showPrompt = !listening || phase !== 'question'
  const ExerciseLabel = showPrompt ? 'span' : 'h1'

  return <div className="study-frame">
    <header className="study-header"><button className="icon-button" aria-label="Dừng phiên ôn" onClick={exit}><X size={23} /></button>
      <progress max={question.total} value={question.index} aria-label="Tiến độ phiên ôn" />
      <span className="study-count">{question.index} / {question.total}</span><StageBadge stage={question.stage} /></header>
    <main className={`study-content${showOptions ? ' study-content--wide' : ''}`}>
      <ExerciseLabel className={`study-tag stage-${stage.id}`}><stage.Icon size={19} /> {stage.exercise}</ExerciseLabel>
      {showPrompt && <h1 className="study-prompt" lang={flashcard || phase === 'feedback' ? 'en' : undefined}>{prompt}</h1>}
      {question.hint && !spellingSlots && phase === 'question' && <p className="spelling-hint" id="spelling-hint">{question.hint}</p>}
      {subtitle && <p className="study-subtitle">{subtitle}</p>}
      {reviewAudio && <Pronunciation key={`${question.id}:${phase === 'feedback'}`} word={reviewAudio}
        autoPlay={session.auto_play && (phase === 'question' || (writing && feedback?.correct === true))} />}
      {listening && phase === 'question' && !inadequate && <>
        <Pronunciation source={`/api${listeningPath}/audio/${question.id}`} speechPath={`${listeningPath}/speech/${question.id}`} autoPlay={session.auto_play}
          onPlaying={() => { setAudioFailure(false); if (!question.listening_ready) void dispatch('heard') }}
          onFailure={() => { setAudioFailure(true); setSelected(''); if (question.listening_ready) void dispatch('audio_error') }} />
        {!ready && !audioFailure && <p className="study-subtitle">Phát âm trước khi chọn đáp án.</p>}
      </>}
      {inadequate && phase === 'question' && <p className="study-subtitle">Chưa có đủ từ để tạo lựa chọn.</p>}
      {details && <Detail data={details} />}
      <form id="study-answer" onSubmit={submit}>
        {showOptions && <fieldset className="option-grid" aria-label="Đáp án">
          {question.options.map((option, index) => {
            const marking = phase === 'feedback' ? option === details?.correct_answer ? 'correct' : option === feedback?.submitted ? 'wrong' : '' : ''
            return <button type="button" key={option} className={`option ${marking}`} aria-pressed={selected === option}
              disabled={!ready || pending || phase !== 'question'} onClick={() => selectOption(option)}>
              <span lang="en">{option}</span>{marking ? marking === 'correct' ? <Check size={21} /> : <X size={21} /> : <kbd>{index + 1}</kbd>}
            </button>
          })}
        </fieldset>}
        {writing && phase === 'question' && (spellingSlots
          ? <SpellingInput slots={spellingSlots} value={typed} inputRef={inputRef} onChange={setTyped} disabled={pending} />
          : <label className="study-input"><span>Từ hoặc cụm từ tiếng Anh</span>
            <input ref={inputRef} lang="en" aria-describedby={question.hint ? 'spelling-hint' : undefined} value={typed}
              maxLength={512} autoComplete="off" autoCapitalize="off" spellCheck={false} placeholder="Gõ từ tiếng Anh…"
              onChange={event => setTyped(event.target.value)} disabled={pending} /></label>)}
      </form>
    </main>
    <footer className={`study-footer ${feedback ? `feedback--${tone}` : ''}`}>
      <div className="study-footer-inner">
        <div className="study-feedback" aria-live="polite" aria-atomic="true">
          {feedback && <><span className="feedback-icon">{tone === 'correct' ? <Check /> : tone === 'wrong' ? <X /> : <CircleAlert />}</span>
            <div><h2>{tone === 'neutral' ? 'Đã bỏ qua câu này' : flashcard ? feedback.correct ? 'Đã nhớ' : 'Sẽ ôn lại từ này' : feedback.correct ? 'Chính xác!' : 'Chưa đúng'}</h2>
              {tone === 'neutral' ? <p>Lịch ôn của từ đã thay đổi.</p> : <>
                {!feedback.correct && !flashcard && details && <p>Đáp án đúng: <strong lang="en">{details.correct_answer}</strong></p>}
                <p>{feedback.stage_before === feedback.stage_after ? `Duy trì Mốc ${feedback.stage_after}` : `Mốc ${feedback.stage_before} → Mốc ${feedback.stage_after}`}</p></>}
            </div></>}
          {!feedback && flashcard && phase === 'revealed' && <Button variant="secondary" disabled={pending} onClick={() => dispatch('answer', 'forgotten')}>Chưa nhớ</Button>}
        </div>
        <Notice>{error}</Notice><div className="study-primary" ref={primaryRef}>{action}</div>
      </div>
    </footer>
  </div>
}

function StudySession({ id }: { id: string }) {
  const resource = useResource<Session>(`/reviews/${id}`)
  const [updated, setUpdated] = useState<Session | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [exit, setExit] = useState(false)
  const inFlight = useRef(false)
  const { refresh } = useApp()
  const navigate = useNavigate()
  const session = updated ?? resource.data
  const activePhase = useRef(session?.phase)
  activePhase.current = session?.phase

  useEffect(() => {
    function escape(event: KeyboardEvent) {
      const phase = activePhase.current
      if (event.key !== 'Escape' || !phase || phase === 'complete' || phase === 'closed'
        || event.defaultPrevented || document.querySelector('dialog[open]')) return
      event.preventDefault()
      setExit(true)
    }
    window.addEventListener('keydown', escape)
    return () => window.removeEventListener('keydown', escape)
  }, [])
  useEffect(() => {
    if (session?.phase !== 'complete') return
    const timer = window.setInterval(() => {
      if (inFlight.current) return
      api<Session>(`/reviews/${id}`).then(value => {
        if (!inFlight.current && value.phase === 'complete') setUpdated(value)
      }).catch(() => {})
    }, 15000)
    return () => window.clearInterval(timer)
  }, [id, session?.phase])

  async function dispatch(action: Action, answer = '') {
    if (inFlight.current || !session) return
    inFlight.current = true
    setPending(true); setError('')
    try {
      const value = await api<Session>(`/reviews/${id}`, {
        method: 'POST', body: JSON.stringify({ action, answer, question_id: session.question?.id }),
      })
      setUpdated(value)
      if (action === 'answer' || action === 'skip' || value.phase === 'complete') refresh()
      if (action === 'exit') { refresh(); navigate('/on-tap', { replace: true }) }
    } catch (reason) {
      setError((reason as Error).message)
      if (action === 'exit') setExit(false)
      if (reason instanceof ApiError && reason.status === 409) {
        await api<Session>(`/reviews/${id}`).then(setUpdated).catch(() => {})
      }
    } finally { inFlight.current = false; setPending(false) }
  }

  if (!session) return <main className="page">
    {resource.error ? <Empty title="Chưa mở được phiên ôn" text={resource.error} mood="sad"><ButtonLink to="/on-tap">Về Ôn tập</ButtonLink></Empty> : <ResourceState {...resource} />}
  </main>
  if (session.phase === 'closed') return <main className="page">
    <Empty title="Phiên ôn đã kết thúc"><ButtonLink to="/on-tap">Về Ôn tập</ButtonLink></Empty>
  </main>
  if (session.summary) return <StudySummary summary={session.summary} session={session} dispatch={dispatch} pending={pending} error={error} />
  if (!session.question) return <main className="page"><Link to="/on-tap">Về Ôn tập</Link></main>
  return <>
    <StudyQuestion key={session.question.id} session={session} question={session.question}
      dispatch={dispatch} pending={pending} error={error} exit={() => setExit(true)} />
    {exit && <Confirm title="Dừng phiên ôn tập?" confirm="Dừng phiên" cancel="Ôn tiếp" busy={pending}
      onCancel={() => setExit(false)} onConfirm={() => dispatch('exit')}>Kết quả của các câu đã chấm sẽ được giữ lại.</Confirm>}
  </>
}

export function StudyPage() {
  const { id = '' } = useParams()
  return <StudySession key={id} id={id} />
}

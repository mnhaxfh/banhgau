import { useState } from 'react'
import { ArrowLeft, BookMarked, BookOpen, Check, Clock3, Plus, Search, Trash2, Zap } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { api, dateTime, number, useDebounced, useResource, type Entry, type NotebookData, type Vocabulary } from './api'
import { Pronunciation } from './audio'
import { useHostedAccount } from './auth'
import { useApp, useStartReview } from './shell'
import { Button, ButtonLink, Confirm, Empty, NotFound, Notice, PageHeading, ResourceState, StageBadge, stages } from './ui'

export function DictionaryPage() {
  const hosted = useHostedAccount()
  const { revision, refresh } = useApp()
  const [query, setQuery] = useState('')
  const search = useDebounced(query.trim())
  const results = useResource<Entry[]>(`/dictionary?q=${encodeURIComponent(search)}`, revision)
  const [selected, setSelected] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [savedWord, setSavedWord] = useState('')
  const [error, setError] = useState('')
  const entry = results.data?.find(item => item.entry_id === selected) ?? results.data?.[0]

  async function save({ word, entry_id }: Entry) {
    setBusy(true); setError('')
    try {
      await api('/notebook', { method: 'POST', body: JSON.stringify({ word, entry_id }) })
      setSavedWord(word); refresh()
    } catch (reason) { setError((reason as Error).message); refresh() }
    finally { setBusy(false) }
  }

  return <>
    <PageHeading title="Tra từ" description="Tìm từ tiếng Anh, nghe phát âm và lưu vào sổ tay." icon={<BookOpen />} />
    <label className="search-field"><Search size={21} /><input type="search" value={query} maxLength={160}
      onChange={event => { setQuery(event.target.value); setSelected(null); setError('') }}
      placeholder="Tìm một từ hoặc cụm từ tiếng Anh…" aria-label="Tìm một từ hoặc cụm từ tiếng Anh" /></label>
    {!results.data ? <ResourceState {...results} /> : !entry ?
      <Empty title="Chưa tìm thấy từ này" text="Thử nhập một cách viết khác hoặc vài chữ cái đầu." mood="thinking" /> :
      <div className="dictionary-layout">
        <section className="card result-list" aria-label="Kết quả tra từ"><h2>{search ? `${results.data.length} kết quả` : 'Từ gợi ý'}</h2>
          <ul>{results.data.map(result => <li key={result.entry_id}>
            <button className="result-item" aria-pressed={result.entry_id === entry.entry_id} onClick={() => { setSelected(result.entry_id); setError('') }}>
              <span>{result.word}{result.pos && <small>{result.pos}</small>}</span>{result.saved && <Check size={17} aria-label="Đã lưu" />}
            </button></li>)}</ul>
        </section>
        <section className="card word-detail" aria-label="Chi tiết từ">
          <div className="definition-header"><div><h2>{entry.word}</h2>{entry.phonetic && <p className="phonetic">/{entry.phonetic}/</p>}</div>
            <Pronunciation key={entry.word} word={entry.word} compact /></div>
          <div className="definition-body">{entry.pos && <span className="pill">{entry.pos}</span>}<p>{entry.meaning_vi || 'Chưa có nghĩa tiếng Việt.'}</p>
            {hosted && <a className="quiet-link" href={`https://vi.wiktionary.org/wiki/${encodeURIComponent(entry.word)}`} target="_blank" rel="noreferrer">Nguồn: Wiktionary · CC BY-SA 4.0</a>}
          </div>
          <Button onClick={() => save(entry)} disabled={busy || entry.saved || entry.word === savedWord}>
            {entry.saved || entry.word === savedWord ? <><Check size={18} /> Đã có trong sổ tay</> : <><Plus size={18} /> Thêm vào sổ tay</>}
          </Button>
          {entry.word === savedWord && <Notice success>Đã lưu vào Mốc 1. Bạn có thể ôn ngay.</Notice>}
          <Notice>{error}</Notice>
        </section>
      </div>}
  </>
}

type Filter = 'all' | 'due' | number
const filters: { value: Filter; label: string }[] = [
  {value: 'all', label: 'Tất cả'}, {value: 'due', label: 'Đến hạn'},
  ...stages.map(stage => ({value: stage.id, label: `Mốc ${stage.id}`})),
]

function VocabularyCard({ word, onRemove }: { word: Vocabulary; onRemove: () => void }) {
  const accuracy = word.review_count ? `${number(100 * word.correct_count / word.review_count)}% đúng` : 'Chưa ôn'
  return <article className="card vocab-card">
    <div className="vocab-main"><div className="vocab-title"><h2>{word.word}</h2><Link to={`/moc/${word.stage}`}><StageBadge stage={word.stage} /></Link></div>
      <p className="word-sub">{[word.phonetic && `/${word.phonetic}/`, word.pos].filter(Boolean).join(' · ')}</p>
      <p className="word-meaning">{word.meaning_vi}</p></div>
    <div className="vocab-meta"><span className={word.due ? 'due-text' : ''}><Clock3 size={16} />
      {word.due ? 'Đến hạn ôn' : dateTime(word.next_review_at)}</span><small>{accuracy}</small></div>
    <div className="vocab-actions"><Pronunciation word={word.word} compact />
      <button className="icon-button delete-word" aria-label={`Xóa ${word.word} khỏi sổ tay`} onClick={onRemove}><Trash2 size={19} /></button></div>
  </article>
}

function WordCollection({ stage }: { stage?: number }) {
  const { revision, refresh } = useApp()
  const [filter, setFilter] = useState<Filter>('all')
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('due')
  const [remove, setRemove] = useState<Vocabulary | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const { start, busy, error: reviewError } = useStartReview()
  const search = useDebounced(query.trim())
  const params = new URLSearchParams({ q: search, sort, due: String(filter === 'due') })
  if (stage || typeof filter === 'number') params.set('stage', String(stage ?? filter))
  const results = useResource<NotebookData>(`/notebook?${params}`, revision)
  const stageInfo = stage ? stages[stage - 1] : null

  async function removeWord() {
    if (!remove || deleting) return
    setDeleting(true); setError('')
    try { await api(`/notebook/${remove.word_id}`, { method: 'DELETE' }); setRemove(null); refresh() }
    catch (reason) { setError((reason as Error).message); setRemove(null) }
    finally { setDeleting(false) }
  }

  return <>
    {stageInfo && <Link className="back-link" to="/on-tap"><ArrowLeft size={18} /> Ôn tập</Link>}
    <PageHeading title={stageInfo ? `Mốc ${stageInfo.id} · ${stageInfo.name}` : 'Sổ tay'}
      description={stageInfo?.description ?? 'Tìm và quản lý những từ bạn đang học.'}
      icon={stageInfo ? <stageInfo.Icon /> : <BookMarked />} />
    {stageInfo && results.data && <section className={`stage-banner card stage-${stageInfo.id}`}>
      <div><h2>{results.data.due_count ? `${results.data.due_count} từ đến hạn` : 'Chưa có từ đến hạn'}</h2>
        <p>{results.data.due_count ? stageInfo.exercise : results.data.wait_message}</p></div>
      {results.data.due_count > 0 && <Button disabled={busy} onClick={() => start(stage)}><Zap size={18} /> Ôn mốc {stage}</Button>}
    </section>}
    <Notice>{error || reviewError}</Notice>
    {!stageInfo && <div className="filters" aria-label="Lọc sổ tay">{filters.map(option => (
      <button className="filter" key={option.value} aria-pressed={filter === option.value} onClick={() => setFilter(option.value)}>{option.label}</button>
    ))}</div>}
    <div className="search-sort">
      <label className="search-field"><Search size={20} /><input type="search" value={query} maxLength={160}
        onChange={event => setQuery(event.target.value)} placeholder="Tìm từ hoặc nghĩa…" aria-label="Tìm từ hoặc nghĩa" /></label>
      <label className="sort-field"><span>Sắp xếp</span><select value={sort} onChange={event => setSort(event.target.value)}>
        <option value="due">Hạn ôn</option><option value="word">Từ A–Z</option><option value="accuracy">Tỷ lệ đúng</option>
        <option value="recent">Mới thêm</option>{!stageInfo && <option value="stage">Theo mốc</option>}
      </select></label>
    </div>
    {!results.data ? <ResourceState {...results} /> : results.data.words.length ?
      <div className="vocab-list">{results.data.words.map(word => <VocabularyCard key={word.id} word={word} onRemove={() => setRemove(word)} />)}</div> :
      <Empty title={search ? 'Không có từ phù hợp' : filter === 'due' ? 'Chưa có từ đến hạn' : 'Chưa có từ ở đây'}
        text={filter === 'due' ? results.data.wait_message : search ? 'Thử tìm một từ hoặc nghĩa khác.' : 'Các từ bạn thêm từ từ điển sẽ xuất hiện trong sổ tay.'}>
        {!search && filter !== 'due' && !stageInfo && <ButtonLink to="/tu-dien">Tra từ điển</ButtonLink>}
      </Empty>}
    {remove && <Confirm title={`Xóa ${remove.word}?`} confirm="Xóa từ" cancel="Giữ lại" busy={deleting}
      onConfirm={removeWord} onCancel={() => setRemove(null)}>Lịch ôn và lịch sử của từ này sẽ bị xóa khỏi sổ tay web.</Confirm>}
  </>
}

export function NotebookPage() { return <WordCollection /> }
export function StagePage() {
  const { stage } = useParams()
  if (!stage || !/^[1-5]$/.test(stage)) return <NotFound />
  return <WordCollection key={stage} stage={Number(stage)} />
}

import { useEffect, useState, type FormEvent } from 'react'
import { CalendarDays, ChartNoAxesColumn, FlaskConical, Settings2 } from 'lucide-react'
import { api, number, useResource, type IntervalUnit, type Preferences, type ReviewInterval, type Statistics } from './api'
import { useHostedAccount } from './auth'
import { PolicyLinks } from './policies'
import { useApp } from './shell'
import { Button, Notice, PageHeading, ResourceState, StageBadge, StageProgress, stages } from './ui'

const exerciseNames: Record<string, string> = {
  flashcard: 'Lật thẻ', typing: 'Điền theo nghĩa', listening: 'Nghe và chọn', context: 'Điền trong câu',
  active_recall: 'Tự nhớ', multiple_choice: 'Trắc nghiệm', audio: 'Nghe và chọn',
}

export function StatsPage() {
  const { revision } = useApp()
  const resource = useResource<Statistics>('/stats', revision)
  if (!resource.data) return <ResourceState {...resource} />
  const { overall, activity, question_types, hardest_words } = resource.data
  const max = Math.max(1, ...activity.map(day => day.review_count))
  return <>
    <PageHeading title="Thống kê" description="Xem tiến độ và những từ cần luyện thêm." icon={<ChartNoAxesColumn />} />
    <section className="stats-overview" aria-label="Tổng quan">
      <div className="card"><span>Lượt ôn</span><strong>{number(overall.total_reviews_count)}</strong></div>
      <div className="card"><span>Độ chính xác</span><strong>{number(overall.overall_accuracy)}%</strong></div>
      <div className="card"><span>Chuỗi học</span><strong>{number(overall.learning_streak_days)} ngày</strong></div>
    </section>
    <div className="stats-grid">
      <section className="card stat-panel"><h2>Hoạt động 7 ngày</h2>
        <ul className="activity-chart" aria-label="Lượt ôn theo ngày">{activity.map(day => (
          <li key={day.day_str} aria-label={`${day.day_label}: ${day.review_count} lượt, ${day.correct_count} đúng`}>
            <strong>{day.review_count}</strong><div className="activity-track" aria-hidden="true"><span style={{height: `${100 * day.review_count / max}%`}} /></div>
            <small>{day.day_label}</small>
          </li>))}</ul>
      </section>
      <section className="card stat-panel"><h2>Phân bố mốc ghi nhớ</h2><StageProgress stats={overall} />
        <ul className="stage-legend">{stages.map(stage => <li key={stage.id}><StageBadge stage={stage.id} /><span>{stage.name}</span>
          <strong>{overall.stage_counts[stage.id]} từ</strong></li>)}</ul>
      </section>
      <section className="card stat-panel"><h2>Độ chính xác từng dạng bài</h2>
        {question_types.length ? <ul className="stat-list">{question_types.map(item => <li key={item.question_type}>
          <div><strong>{exerciseNames[item.question_type] ?? item.question_type}</strong><small>{item.correct_count}/{item.total_count} câu đúng</small></div>
          <strong>{number(item.accuracy)}%</strong></li>)}</ul> : <p>Hoàn thành một phiên ôn để xem kết quả.</p>}
      </section>
      <section className="card stat-panel"><h2>Từ hay trả lời sai</h2>
        {hardest_words.length ? <ul className="stat-list">{hardest_words.map(word => <li key={word.id}>
          <div><strong>{word.word}</strong><small>{word.meaning_vi}</small></div><span>{word.wrong_count} lần sai</span></li>)}</ul> : <p>Chưa có từ nào trong danh sách này.</p>}
      </section>
    </div>
  </>
}

const stageMaxDays = [1, 30, 60, 120, 365]
const intervalUnits = {
  minute: { label: 'phút', perDay: 1440 },
  hour: { label: 'giờ', perDay: 24 },
  day: { label: 'ngày', perDay: 1 },
}

function SettingsForm({ preferences }: { preferences: Preferences }) {
  const { savePreferences, refresh } = useApp()
  const [draft, setDraft] = useState(preferences)
  const [busy, setBusy] = useState(false)
  const [seeding, setSeeding] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  useEffect(() => { setDraft(preferences) }, [preferences])

  function editInterval(index: number, edit: Partial<ReviewInterval>) {
    setDraft(current => ({
      ...current,
      stage_intervals: current.stage_intervals.map((interval, position) =>
        position === index ? { ...interval, ...edit } : interval),
    }))
  }

  async function save(event: FormEvent) {
    event.preventDefault()
    setBusy(true); setError(''); setMessage('')
    try { await savePreferences(draft); refresh(); setMessage('Đã lưu cài đặt.') }
    catch (reason) { setError((reason as Error).message) }
    finally { setBusy(false) }
  }

  async function seed() {
    setSeeding(true); setError(''); setMessage('')
    try {
      const { added } = await api<{added: number}>('/settings/samples', { method: 'POST' })
      refresh(); setMessage(added ? `Đã thêm ${added} từ mẫu vào sổ tay.` : 'Sổ tay đã có các từ mẫu.')
    } catch (reason) { setError((reason as Error).message) }
    finally { setSeeding(false) }
  }

  return <>
    <form className="settings-layout" onSubmit={save}>
      <section className="card settings-panel"><h2><CalendarDays size={20} /> Chu kỳ ôn tập</h2>
        <p>Chu kỳ áp dụng theo mốc sau khi chấm. Khi lưu chu kỳ mới, lịch đang chờ của mốc đó được tính lại.</p>
        {draft.stage_intervals.map(({value, unit}, index) => <div className="setting-row" key={stages[index].id}>
          <label htmlFor={`stage-interval-${index + 1}`}>Mốc {index + 1} · {stages[index].name}</label>
          <div className="interval-controls">
            <input id={`stage-interval-${index + 1}`} type="number" required min={1} step={1}
              max={stageMaxDays[index] * intervalUnits[unit].perDay} value={Number.isNaN(value) ? '' : value}
              onChange={event => editInterval(index, { value: event.target.valueAsNumber })} />
            <select aria-label={`Đơn vị Mốc ${index + 1}`} value={unit}
              onChange={event => editInterval(index, { unit: event.target.value as IntervalUnit })}>
              {Object.entries(intervalUnits).map(([key, option]) => <option key={key} value={key}>{option.label}</option>)}
            </select>
          </div>
        </div>)}
      </section>
      <section className="card settings-panel"><h2>Trải nghiệm học</h2>
        <label className="setting-field"><span>Khi trả lời sai</span><select value={draft.downgrade_policy}
          onChange={event => setDraft({...draft, downgrade_policy: event.target.value as Preferences['downgrade_policy']})}>
          <option value="step_down">Giảm một mốc</option><option value="reset">Về Mốc 1</option>
        </select></label>
        <label className="toggle-row"><span>Tự động phát âm</span><input type="checkbox" checked={draft.auto_play_audio}
          onChange={event => setDraft({...draft, auto_play_audio: event.target.checked})} /></label>
        <label className="setting-field"><span>Giao diện</span><select value={draft.theme}
          onChange={event => setDraft({...draft, theme: event.target.value as Preferences['theme']})}>
          <option value="light">Sáng</option><option value="dark">Tối</option>
        </select></label>
      </section>
      <div className="settings-save"><Button type="submit" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu cài đặt'}</Button></div>
    </form>
    <Notice success>{message}</Notice><Notice>{error}</Notice>
    <section className="card sample-panel"><span className="heading-icon"><FlaskConical size={24} /></span>
      <div><h2>Dữ liệu học thử</h2><p>Thêm các từ mẫu còn thiếu ở cả 5 mốc.</p></div>
      <Button variant="secondary" onClick={seed} disabled={seeding}>{seeding ? 'Đang nạp…' : 'Nạp từ mẫu'}</Button></section>
  </>
}

export function SettingsPage() {
  const { preferences, settingsError, reloadSettings } = useApp()
  const hosted = useHostedAccount()
  return <><PageHeading title="Cài đặt" description="Điều chỉnh lịch ôn, phát âm và giao diện." icon={<Settings2 />} />
    {preferences ? <SettingsForm preferences={preferences} /> : <ResourceState error={settingsError} retry={reloadSettings} />}
    {hosted && <footer className="settings-policies"><PolicyLinks /></footer>}
  </>
}

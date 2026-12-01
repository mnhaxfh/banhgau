import { ArrowRight, BookOpen, CalendarClock, ChartNoAxesColumn, Flame, Target, Zap } from 'lucide-react'
import { Link } from 'react-router-dom'
import { dateTime, number, type Overall } from './api'
import { Bear } from './mascot'
import { useApp, useStartReview } from './shell'
import { Button, ButtonLink, Notice, PageHeading, ResourceState, StageCards, StageProgress, stages } from './ui'

function Metrics({ stats }: { stats: Overall }) {
  const metrics = [
    { title: 'Cần ôn', value: `${number(stats.words_due_today)} từ`, hint: 'Đến hạn ôn', Icon: Zap, color: 'blue' },
    { title: 'Chuỗi học', value: `${number(stats.learning_streak_days)} ngày`, hint: 'Liên tiếp', Icon: Flame, color: 'orange' },
    { title: 'Độ chính xác', value: `${number(stats.overall_accuracy)}%`, hint: `${stats.total_reviews_count} lượt ôn`, Icon: Target, color: 'purple' },
    { title: 'Sổ tay', value: `${number(stats.total_vocab)} từ`, hint: `${stats.words_mastered} từ thành thạo`, Icon: BookOpen, color: 'green' },
  ]
  return <section className="metric-grid" aria-label="Tiến độ học">{metrics.map(({ title, value, Icon, hint, color }) => (
    <div className={`metric card tone-${color}`} key={title}>
      <span className="metric-icon"><Icon size={20} /></span><p>{title}</p><strong>{value}</strong><small>{hint}</small>
    </div>
  ))}</section>
}

export function HomePage() {
  const { dashboard } = useApp()
  const { start, busy, error } = useStartReview()
  if (!dashboard.data) return <ResourceState {...dashboard} />
  const { stats, next_at, wait_message } = dashboard.data
  const due = stats.words_due_today
  const hour = new Date().getHours()
  return <div className="home">
    <div className="home-top">
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-copy">
          <p className="hero-greeting">{hour < 12 ? 'Chào buổi sáng!' : hour < 18 ? 'Chào buổi chiều!' : 'Chào buổi tối!'}</p>
          <h1 id="hero-title">{due ? <>Đã đến giờ ôn<br/><em>{due} từ vựng!</em></> : stats.total_vocab ? <>Bạn đã ôn xong<br/><em>các từ đến hạn!</em></> : <>Bắt đầu học<br/><em>từ mới cùng Gấu!</em></>}</h1>
          <p>{due ? 'Ôn lại một lượt để nhớ từ lâu hơn.' : stats.total_vocab ? wait_message : 'Tra từ và lưu vào sổ tay để bắt đầu ôn tập.'}</p>
          {due ? <Button onClick={() => start()} disabled={busy}><Zap size={19} fill="currentColor" /> Bắt đầu ôn tập</Button> :
            <ButtonLink to={stats.total_vocab ? '/on-tap' : '/tu-dien'}>{stats.total_vocab ? 'Xem lịch ôn' : 'Tra từ điển'}</ButtonLink>}
        </div>
        <div className="hero-art"><Bear /></div>
      </section>
      <Metrics stats={stats} />
    </div>
    <Notice>{error}</Notice>
    <section className="journey" aria-labelledby="journey-title">
      <div className="section-heading"><div><h2 id="journey-title">Hành trình ghi nhớ</h2><p>Theo dõi từ vựng qua 5 mốc ôn tập.</p></div>
        <Link to="/thong-ke" className="quiet-link"><ChartNoAxesColumn size={17} /> Thống kê <ArrowRight size={15} /></Link></div>
      <StageProgress stats={stats} />
      <StageCards stats={stats} />
    </section>
    {next_at && <div className="next-strip card"><CalendarClock size={22} /><div><strong>Lần ôn tiếp theo</strong><span>{dateTime(next_at)}</span></div><Link className="quiet-link" to="/on-tap">Xem lịch ôn <ArrowRight size={16} /></Link></div>}
  </div>
}

export function ReviewHub() {
  const { dashboard } = useApp()
  const { start, busy, error } = useStartReview()
  if (!dashboard.data) return <ResourceState {...dashboard} />
  const { stats, wait_message } = dashboard.data
  return <>
    <PageHeading title="Ôn tập" description="Ôn tất cả từ đến hạn hoặc chọn một mốc." icon={<Zap />} />
    <section className="review-intro card">
      <Bear mood={stats.words_due_today ? 'happy' : 'waiting'} />
      <div><h2>{stats.words_due_today ? `${stats.words_due_today} từ đến hạn` : 'Chưa có từ đến hạn'}</h2>
        <p>{stats.words_due_today ? 'Từ vựng được xếp theo thời điểm đến hạn.' : wait_message}</p></div>
      {stats.words_due_today > 0 && <Button disabled={busy} onClick={() => start()}><Zap size={18} /> Bắt đầu ôn tập</Button>}
    </section>
    <Notice>{error}</Notice>
    <section className="review-stage-list" aria-label="Ôn theo mốc">
      {stages.map(({ id, name, exercise, Icon }) => <article className={`review-stage card stage-${id}`} key={id}>
        <span className="stage-icon"><Icon size={25} /></span><div><h2><Link to={`/moc/${id}`}>Mốc {id} · {name}</Link></h2><p>{exercise}</p></div>
        <span className="stage-count">{stats.stage_due_counts[id] > 0 ? `${stats.stage_due_counts[id]} đến hạn` : `${stats.stage_counts[id]} từ`}</span>
        {stats.stage_due_counts[id] > 0 ? <Button variant="secondary" disabled={busy} onClick={() => start(id)}>Ôn mốc {id}</Button> : <ButtonLink variant="secondary" to={`/moc/${id}`}>Xem mốc {id}</ButtonLink>}
      </article>)}
    </section>
  </>
}

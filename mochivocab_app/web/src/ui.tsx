import { useEffect, useRef, type ButtonHTMLAttributes, type ReactNode } from 'react'
import { ArrowRight, BookOpen, Check, Headphones, Keyboard, Puzzle, Sprout, Trophy, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Overall } from './api'
import { Bear } from './mascot'

export const stages = [
  { id: 1, name: 'Làm quen', exercise: 'Lật thẻ', description: 'Xem mặt chữ, phát âm và nghĩa.', Icon: Sprout },
  { id: 2, name: 'Nhận biết', exercise: 'Điền theo nghĩa', description: 'Gõ từ theo nghĩa và chữ cái đầu.', Icon: Keyboard },
  { id: 3, name: 'Ghi nhớ', exercise: 'Nghe và chọn', description: 'Nghe phát âm rồi chọn từ đúng.', Icon: Headphones },
  { id: 4, name: 'Ngữ cảnh', exercise: 'Điền trong câu', description: 'Tìm từ còn thiếu trong câu.', Icon: Puzzle },
  { id: 5, name: 'Thành thạo', exercise: 'Tự nhớ', description: 'Nhớ lại từ chỉ dựa vào nghĩa.', Icon: Trophy },
]

type Variant = 'primary' | 'secondary' | 'info' | 'danger'
export function Button({ variant = 'primary', className = '', type = 'button', ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button className={`button button--${variant} ${className}`} type={type} {...props} />
}

export function ButtonLink({ to, children, variant = 'primary' }: { to: string; children: ReactNode; variant?: Variant }) {
  return <Link to={to} className={`button button--${variant}`}>{children}</Link>
}

export function StageBadge({ stage }: { stage: number }) {
  return <span className={`pill stage-${stage}`}>Mốc {stage}</span>
}

export function StageProgress({ stats }: { stats: Overall }) {
  return <div className="stage-progress" role="img" aria-label={stages.map(stage => `Mốc ${stage.id}: ${stats.stage_counts[stage.id]} từ`).join(', ')}>
    {stages.filter(stage => stats.stage_counts[stage.id] > 0)
      .map(stage => <span className={`stage-${stage.id}`} key={stage.id} style={{ flexGrow: stats.stage_counts[stage.id] }} />)}
  </div>
}

export function StageCards({ stats }: { stats: Overall }) {
  return <div className="stage-grid">{stages.map(({ id, name, Icon }) => (
    <Link key={id} to={`/moc/${id}`} className={`stage-card stage-${id}`}>
      <span className="stage-icon"><Icon size={25} /></span>
      <span className="stage-number">Mốc {id}</span>
      <strong>{name}</strong>
      <span className="stage-bottom"><span>{stats.stage_counts[id]} từ</span><ArrowRight size={16} /></span>
      {stats.stage_due_counts[id] > 0 && <span className="stage-due">{stats.stage_due_counts[id]} đến hạn</span>}
    </Link>
  ))}</div>
}

export function PageHeading({ title, description, icon }: { title: string; description?: string; icon?: ReactNode }) {
  return <header className="page-heading">
    {icon && <span className="heading-icon">{icon}</span>}
    <div><h1>{title}</h1>{description && <p>{description}</p>}</div>
  </header>
}

export function ResourceState({ error, retry }: { error: string; retry?: () => void }) {
  if (!error) return <div className="loading" role="status"><span />Đang tải…</div>
  return <Empty title="Chưa tải được dữ liệu" text={error} mood="sad">
    {retry && <Button variant="secondary" onClick={retry}>Thử lại</Button>}
  </Empty>
}

export function Empty({ title, text, children, mood = 'waiting' }: {
  title: string; text?: string; children?: ReactNode; mood?: 'waiting' | 'sad' | 'thinking'
}) {
  return <div className="empty card"><Bear mood={mood} /><h2>{title}</h2>{text && <p>{text}</p>}{children}</div>
}

export function Notice({ children, success = false }: { children?: ReactNode; success?: boolean }) {
  return children ? <div className={`notice ${success ? 'notice--success' : 'notice--error'}`} role={success ? 'status' : 'alert'}>
    {success ? <Check size={18} /> : <X size={18} />}{children}
  </div> : null
}

export function Confirm({ title, children, confirm, cancel, onConfirm, onCancel, busy }: {
  title: string; children: ReactNode; confirm: string; cancel: string
  onConfirm: () => void; onCancel: () => void; busy?: boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => { if (dialog.current && !dialog.current.open) dialog.current.showModal() }, [])
  return <dialog ref={dialog} className="confirm card" aria-labelledby="confirm-title"
    onCancel={event => { event.preventDefault(); if (!busy) onCancel() }}>
    <h2 id="confirm-title">{title}</h2><p>{children}</p>
    <div className="actions"><Button variant="secondary" autoFocus onClick={onCancel} disabled={busy}>{cancel}</Button>
      <Button variant="danger" onClick={onConfirm} disabled={busy}>{confirm}</Button></div>
  </dialog>
}

export function NotFound() {
  return <Empty title="Không tìm thấy trang" text="Quay về Trang chủ để tiếp tục học." mood="thinking">
    <ButtonLink to="/"><BookOpen size={18} />Trang chủ</ButtonLink>
  </Empty>
}

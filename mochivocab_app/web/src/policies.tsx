import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export function PolicyLinks() {
  return <nav className="policy-links" aria-label="Quyền riêng tư và điều khoản">
    <Link to="/quyen-rieng-tu">Quyền riêng tư</Link>
    <Link to="/dieu-khoan">Điều khoản sử dụng</Link>
  </nav>
}

function PolicyPage({ title, children }: { title: string; children: ReactNode }) {
  return <main className="page policy-page">
    <Link to="/">Về trang Bánh Gấu</Link>
    <article className="card">
      <h1>{title}</h1>
      {children}
    </article>
    <footer className="settings-policies"><PolicyLinks /></footer>
  </main>
}

export function PrivacyPage() {
  return <PolicyPage title="Quyền riêng tư">
    <section>
      <h2>Thông tin đăng nhập</h2>
      <p>Khi bạn đăng nhập, Bánh Gấu dùng Google OAuth để nhận mã định danh, địa chỉ email và thông tin hồ sơ cơ bản mà Google cung cấp. Supabase dùng thông tin này để xác thực và quản lý tài khoản. Trình duyệt lưu phiên để bạn có thể tiếp tục đăng nhập khi quay lại.</p>
    </section>
    <section>
      <h2>Dữ liệu học tập</h2>
      <p>Bánh Gấu lưu từ trong sổ tay, lịch sử trả lời, lịch ôn và cài đặt trên Supabase để duy trì tiến độ theo tài khoản. Mỗi tài khoản chỉ có thể truy cập dữ liệu học tập của mình.</p>
    </section>
    <section>
      <h2>Dịch vụ vận hành</h2>
      <p>Google xác thực người dùng, Supabase quản lý dữ liệu và đăng nhập, còn Render chạy ứng dụng web. Khi bạn dùng tính năng phát âm, từ cần đọc có thể được gửi đến dịch vụ tổng hợp giọng nói của Microsoft.</p>
    </section>
    <section>
      <h2>Quản lý quyền và xóa dữ liệu</h2>
      <p>Bạn có thể xóa từ trong sổ tay và thu hồi quyền Google của Bánh Gấu tại <a href="https://myaccount.google.com/connections">Ứng dụng đã kết nối</a>.</p>
      <p>Để yêu cầu xem hoặc xóa tài khoản và dữ liệu học tập, hãy liên hệ địa chỉ hỗ trợ Bánh Gấu hiển thị trên màn hình cấp quyền của Google. Gửi yêu cầu từ email đã dùng đăng nhập để xác nhận tài khoản.</p>
    </section>
  </PolicyPage>
}

export function TermsPage() {
  return <PolicyPage title="Điều khoản sử dụng">
    <section>
      <h2>Sử dụng Bánh Gấu</h2>
      <p>Bánh Gấu hỗ trợ học từ vựng Anh–Việt bằng từ điển, sổ tay và năm mốc ôn tập. Hãy sử dụng tài khoản Google của bạn và chỉ truy cập dữ liệu học tập thuộc tài khoản đó.</p>
    </section>
    <section>
      <h2>Nguồn từ điển</h2>
      <p>Dữ liệu từ điển lấy từ <a href="https://vi.wiktionary.org/">Wiktionary tiếng Việt</a> qua Kaikki và được phân phối theo <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
    </section>
    <section>
      <h2>Thông tin tài khoản</h2>
      <p>Xem trang <Link to="/quyen-rieng-tu">Quyền riêng tư</Link> để biết cách Bánh Gấu sử dụng dữ liệu và cách gửi yêu cầu xóa tài khoản.</p>
    </section>
  </PolicyPage>
}

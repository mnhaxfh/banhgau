# DESIGN.md — Gamified UI Design System

Nguồn tham khảo: (1) app học ngôn ngữ mascot nền trời xanh, (2) Duolingo dark, (3) MochiVocab dark.
Mục tiêu: giao diện vui, "bấm sướng tay", rõ ràng, thân thiện, có cảm giác tiến bộ (gamification).
Tài liệu này độc lập framework (React/Vue/Flutter/…); các đoạn CSS chỉ để minh hoạ giá trị, hãy chuyển sang hệ style của dự án.

---

## 1. Nguyên tắc cốt lõi

1. **Chunky & tactile**: mọi thứ bấm được đều có "độ dày" (viền dưới đậm hơn) và lún xuống khi nhấn.
2. **Bo tròn lớn**: không có góc nhọn. Card 16–24px, nút 14–16px, chip/pill 999px.
3. **Màu bão hoà, ít màu trung tính**: mỗi ý nghĩa một màu (đúng = xanh lá, sai = đỏ, tiến độ/XP = vàng, hành động chính = xanh dương/xanh lá).
4. **Một hành động chính mỗi màn hình**: nút lớn, full-width, nằm cố định dưới đáy.
5. **Phản hồi tức thì**: mỗi thao tác có hiệu ứng (màu, chuyển động, âm thanh/haptic).
6. **Nhân vật/minh hoạ tạo cảm xúc**: mascot ở onboarding, màn hình kết quả, empty state, lỗi.
7. **Hỗ trợ cả Light và Dark theme** bằng design tokens (không hard-code màu).

---

## 2. Design Tokens

### 2.1 Màu (Dark theme — theo ảnh 2 & 3)

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--bg` | `#131F24` | nền trang |
| `--surface` | `#1F2B31` | card, list item |
| `--surface-2` | `#2B3A41` | card hover, track của progress |
| `--border` | `#37464F` | viền card |
| `--text` | `#F1F7FB` | chữ chính |
| `--text-muted` | `#8FA3AD` | chữ phụ, phụ đề |
| `--divider` | `#2B3A41` | đường kẻ ngăn bottom bar |

### 2.2 Màu (Light theme — theo ảnh 1)

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--bg` | `#EAF6FF` (gradient trời `#BFE6FF → #FFFFFF`) | nền |
| `--surface` | `#FFFFFF` | card |
| `--border` | `#E3EAF0` | viền card |
| `--text` | `#111827` | chữ chính |
| `--text-muted` | `#6B7280` | chữ phụ |

### 2.3 Màu ngữ nghĩa (dùng chung 2 theme)

| Token | Base | Cạnh dưới 3D (đậm hơn) | Ý nghĩa |
|---|---|---|---|
| `--primary` | `#58CC02` | `#46A302` | hành động chính, đúng, đang học |
| `--info` | `#1CB0F6` | `#1899D6` | nút "Tiếp tục", liên kết, nhấn mạnh |
| `--warning` / XP | `#FFC800` | `#E5B400` | XP, banner, ribbon |
| `--accent` | `#FF9600` | `#E58700` | mascot, streak, năng lượng |
| `--danger` | `#FF4B4B` | `#EA2B2B` | sai, mất tim |
| `--purple` | `#CE82FF` | `#A560E8` | nhãn "Từ mới", tính năng đặc biệt |

Nền tint cho trạng thái (feedback sheet): đúng `#D7FFB8` (light) / `#1B3A12` (dark); sai `#FFDFE0` / `#3A1717`.

### 2.4 Typography

- Font: **Nunito** hoặc **Baloo 2 / Fredoka** (bo tròn, thân thiện, hỗ trợ tiếng Việt đầy đủ dấu). Fallback: `system-ui, sans-serif`.
- Heading dùng weight **800–900**, nút dùng weight **800** + `text-transform: uppercase` + `letter-spacing: .05em`.

| Cấp | Size / line-height | Weight |
|---|---|---|
| Display (onboarding) | 32 / 40 | 900 |
| H1 (câu hỏi) | 24 / 32 | 800 |
| H2 (tên bài học) | 20 / 28 | 800 |
| Body | 16 / 24 | 600 |
| Caption / phụ đề | 14 / 20 | 600 |
| Label / tag | 12 / 16 | 800, uppercase |

Kỹ thuật highlight trong tiêu đề: tô màu `--info` cho từ khoá (ví dụ "Learn any **Language**").

### 2.5 Spacing, Radius, Shadow

- Spacing scale (px): `4, 8, 12, 16, 24, 32, 48`.
- Radius: `--r-sm 12`, `--r-md 16`, `--r-lg 24`, `--r-pill 999`.
- Viền: card 2px; nút 3D có border-bottom 4px (xem 3.1).
- Bóng: gần như không dùng bóng mờ trên dark theme; chiều sâu đến từ **viền dưới đậm**. Light theme có thể dùng `0 8px 24px rgba(0,0,0,.08)` cho card lớn.

---

## 3. Components

### 3.1 Nút 3D (Primary / Secondary / Disabled)

```css
.btn {
  height: 52px; padding: 0 24px; width: 100%;
  border: 0; border-radius: 16px;
  font: 800 15px/1 Nunito, sans-serif; letter-spacing: .05em; text-transform: uppercase;
  color: #fff; background: var(--btn);
  box-shadow: 0 4px 0 var(--btn-edge);          /* cạnh dưới 3D */
  transition: transform .08s, box-shadow .08s, filter .15s;
  position: relative; overflow: hidden;
}
.btn:hover  { filter: brightness(1.06); }
.btn:active { transform: translateY(4px); box-shadow: 0 0 0 var(--btn-edge); }
/* vệt sáng chéo như ảnh 1 */
.btn::before {
  content: ""; position: absolute; left: 12%; top: 0; width: 22%; height: 100%;
  background: rgba(255,255,255,.22); transform: skewX(-20deg);
}
.btn--primary   { --btn: var(--primary); --btn-edge: #46A302; }
.btn--info      { --btn: var(--info);    --btn-edge: #1899D6; }
.btn--secondary { --btn: transparent; color: var(--info); border: 2px solid var(--border); box-shadow: 0 4px 0 var(--border); }
.btn:disabled   { --btn: var(--surface-2); --btn-edge: var(--border); color: var(--text-muted); box-shadow: 0 4px 0 var(--border); pointer-events: none; }
```

Quy tắc: tối đa 1 nút primary mỗi màn hình; nút phụ ("Bỏ qua", "Resume Journey") dùng secondary, đặt cạnh hoặc dưới.

### 3.2 Option Card (đáp án chọn) — ảnh 2

- Card `surface`, viền 2px `--border`, cạnh dưới dày 4px, radius 16.
- Gồm: hình minh hoạ (trên), nhãn (dưới trái), **badge phím tắt** 1/2/3 (dưới phải, ô vuông bo 8px, viền mờ) để hỗ trợ bàn phím.
- Trạng thái:
  - `hover`: viền sáng hơn.
  - `selected`: viền + chữ `--info`, nền tint xanh dương 12%.
  - `correct`: viền/nền xanh lá; `wrong`: viền/nền đỏ + rung nhẹ 300ms (shake).
  - `disabled` sau khi kiểm tra: giảm opacity 60%.
- Lưới: 3 cột desktop, 2 cột tablet, 1–2 cột mobile; gap 16.

### 3.3 Header học tập: Close + Progress + Hearts

- Layout hàng ngang: nút `✕` (icon, 24px) — progress bar (flex 1) — tim + số.
- Progress: cao 16px, radius 999, track `--surface-2`, fill `--primary`, có **highlight bóng** (một vạch trắng 30% opacity ở nửa trên fill, cao 4px, cách mép 8px). Animate `width` 400ms ease-out.
- Hearts: icon tim đỏ + số; khi mất tim: tim "vỡ" + rung.

### 3.4 Tag nhãn ("TỪ MỚI")

- Icon tròn (24px) nền `--purple` + chữ uppercase 12/800 cùng màu `--purple`.
- Dùng cho phân loại câu hỏi: Từ mới / Ôn tập / Nghe / Nói.

### 3.5 Bottom Action Bar — ảnh 2

- Cố định đáy, cao ~96px, đường kẻ trên 2px `--divider`, padding ngang theo container nội dung.
- Trái: "BỎ QUA" (secondary). Phải: "KIỂM TRA" (disabled đến khi chọn đáp án → chuyển primary).
- Mobile: một nút full-width, "Bỏ qua" thành link text nhỏ phía trên.

### 3.6 Feedback Sheet (đúng/sai) — ảnh 1

- Trượt từ dưới lên (translateY 100% → 0, 250ms cubic-bezier(.2,.9,.3,1.2)).
- Đúng: nền xanh nhạt, viền trên dạng **mây** (SVG wave/cloud), emoji/pháo giấy, tiêu đề ngẫu nhiên ("Tuyệt!", "Nice…", "Chuẩn rồi!"), nút "Tiếp tục" xanh lá.
- Sai: nền đỏ nhạt, hiện đáp án đúng, nút "Tiếp tục" đỏ.
- Phát âm thanh ngắn + haptic (mobile).

### 3.7 Topic / Lesson List Item — ảnh 3

- Hàng cao ~96px, radius 16, nền `surface`, padding 16.
- Trái: **ảnh tròn 72px, viền trắng 3px**; giữa: Tên (H2, trắng) + phụ đề (caption, muted); phải: trạng thái (khoá/đã xong/% tiến độ).
- Item đang học (active): **gradient xanh lá** `#58CC02 → #1FA21F`, cạnh dưới 3D đậm hơn, chữ trắng.
- Item đã xong: viền xanh lá + dấu ✓; item khoá: opacity 50% + icon khoá.
- Ribbon tiêu đề nhóm (vd "IELTS CƠ BẢN"): nền vàng `#FFC800`, chữ đen 800, hai đầu ribbon cam gập lại (pseudo-element).

### 3.8 Top Navigation — ảnh 3

- Mỗi tab: icon màu (36px) trên, label dưới 14/700. Tab active: nền `--surface` + icon sáng hơn + gạch/nền nổi bật.
- Mobile: chuyển thành **bottom tab bar** 5 mục, icon 28px, label 11px.

### 3.9 Stat Cards (màn hình kết quả) — ảnh 1

- 3 thẻ ngang: mỗi thẻ viền 2px + cạnh dưới 4px cùng màu chủ đề, nền trắng/surface.
  - XP: vàng, icon ⚡. Độ chính xác: xanh dương, icon 🎯. Thời gian: xanh lá, icon ⏱.
- Số lớn 24/900, nhãn nhỏ cùng màu chủ đề. Số **đếm tăng dần** (count-up 800ms).

### 3.9b Banner / Promo card — ảnh 3

- Card gradient nhẹ + minh hoạ + badge ưu đãi (đỏ) chồng mép trên, CTA pill xanh lá chồng mép dưới. Chỉ dùng ở sidebar/trang chủ, không chen vào luồng học.

### 3.10 Màn hình Onboarding / Hero — ảnh 1

- Badge nhỏ trên cùng (shield icon + "100% Kids Safe" → thay bằng điểm tin cậy của app bạn).
- Tiêu đề lớn có từ khoá tô màu, mascot giữa màn hình trên nền mây, 2 nút đáy: primary ("Bắt đầu") + secondary ("Tiếp tục hành trình").

---

## 4. Nền, minh hoạ, mascot

- Nền light: gradient trời xanh + các lớp **mây** SVG nhiều độ trong suốt (parallax rất nhẹ khi scroll).
- Nền dark: màu phẳng, KHÔNG gradient nặng; để minh hoạ và màu ngữ nghĩa nổi bật.
- Minh hoạ flat, ít chi tiết, viền tối giản, bảng màu trùng token.
- Mascot: 1 nhân vật nhất quán, có ≥5 biểu cảm (vui, chờ, ngạc nhiên, buồn, ăn mừng). Dùng ở: onboarding, đúng/sai, hoàn thành, empty state, lỗi 404, loading.
- Định dạng: SVG hoặc **Lottie/Rive** cho hoạt ảnh.

---

## 5. Motion

| Tình huống | Hiệu ứng | Thời lượng |
|---|---|---|
| Nhấn nút | lún xuống 4px | 80ms |
| Chọn card | scale 1.02 + đổi viền | 150ms |
| Đáp án sai | shake ngang ±6px | 300ms |
| Đáp án đúng | pop scale 1 → 1.08 → 1 + confetti | 400ms |
| Progress tăng | width ease-out | 400ms |
| Feedback sheet | slide-up, overshoot nhẹ | 250ms |
| Số liệu kết quả | count-up | 800ms |
| Chuyển câu | slide ngang + fade | 250ms |

Tôn trọng `prefers-reduced-motion`: tắt shake/confetti, giữ fade.

---

## 6. Layout & Responsive

- Container nội dung học: `max-width: 720px` (câu hỏi) / `1040px` (lưới đáp án), căn giữa.
- Breakpoints: `sm 480`, `md 768`, `lg 1024`.
- Mobile-first, vùng chạm ≥ **48×48px**, khoảng cách giữa target ≥ 8px.
- Bottom bar dùng `padding-bottom: env(safe-area-inset-bottom)`.
- Khoảng trắng rộng rãi: padding trang 16 (mobile) / 24–32 (desktop).

---

## 7. Accessibility

- Tương phản chữ/nền ≥ 4.5:1 (kiểm tra chữ trắng trên `#FFC800` → dùng chữ đen cho nền vàng).
- Không chỉ dùng màu để báo đúng/sai: kèm icon ✓/✗ và chữ.
- Focus ring rõ: `outline: 3px solid var(--info); outline-offset: 2px`.
- Phím tắt 1/2/3, Enter = Kiểm tra/Tiếp tục.
- `aria-live="polite"` cho feedback sheet; alt text cho minh hoạ.

---

## 8. Cấu trúc token mẫu (JSON)

```json
{
  "color": {
    "bg": {"dark": "#131F24", "light": "#EAF6FF"},
    "surface": {"dark": "#1F2B31", "light": "#FFFFFF"},
    "primary": {"base": "#58CC02", "edge": "#46A302"},
    "info": {"base": "#1CB0F6", "edge": "#1899D6"},
    "xp": {"base": "#FFC800", "edge": "#E5B400"},
    "accent": {"base": "#FF9600", "edge": "#E58700"},
    "danger": {"base": "#FF4B4B", "edge": "#EA2B2B"},
    "purple": {"base": "#CE82FF", "edge": "#A560E8"}
  },
  "radius": {"sm": 12, "md": 16, "lg": 24, "pill": 999},
  "space": [4, 8, 12, 16, 24, 32, 48],
  "font": {"family": "Nunito, system-ui, sans-serif", "weights": [600, 700, 800, 900]}
}
```

---

## 9. Checklist khi làm một màn hình

- [ ] Có đúng 1 nút primary, nằm ở đáy?
- [ ] Mọi phần tử bấm được đều có hiệu ứng `:active` và `:focus`?
- [ ] Dùng token, không hard-code màu?
- [ ] Có trạng thái loading / empty / error (kèm mascot hoặc minh hoạ)?
- [ ] Kiểm tra cả Light & Dark, mobile 360px & desktop 1440px?
- [ ] Tương phản, vùng chạm, reduced-motion đã ổn?

## 10. Thứ tự triển khai gợi ý (theo phase)

1. **Phase 1 — Nền tảng**: tokens, font, theme light/dark, reset.
2. **Phase 2 — Primitives**: Button 3D, Card, Tag, Progress, Icon.
3. **Phase 3 — Màn hình lõi**: Header học tập, Option Card, Bottom bar, Feedback sheet.
4. **Phase 4 — Màn hình phụ**: danh sách bài, nav, kết quả, onboarding.
5. **Phase 5 — Polish**: motion, âm thanh/haptic, mascot, a11y, tối ưu hiệu năng.

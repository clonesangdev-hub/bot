# Hệ thống Render Giao Diện Nhân Vật — Tiên Hiệp

Render ảnh hồ sơ nhân vật (character card) game tu tiên, bám sát bố cục ảnh mẫu,
**không hardcode** model/background, **đổi màu toàn bộ UI theo Đạo chỉ bằng 1 dòng code**.

## Cài đặt

```bash
pip install Pillow
```

## Chạy thử ngay (có sẵn asset placeholder)

```bash
python3 demo_assets.py   # sinh background + model placeholder (chỉ để demo)
python3 render.py        # render ra output/character_card.png
```

## Cấu trúc thư mục

```
xianxia_render/
├── config.py     # Theme màu theo Đạo + dữ liệu nhân vật (PlayerConfig)
├── layout.py     # Toạ độ từng thành phần (bám ảnh mẫu, tính theo % canvas)
├── font.py       # Nạp font từ assets/font (fallback an toàn nếu thiếu)
├── effect.py     # Glow, Shadow, Bloom, Blend mode, Particle, Vignette...
├── ui.py         # Đọc PNG assets/ui/, tint theo theme, fallback vẽ panel kính mờ
├── render.py     # Orchestrator — ghép toàn bộ layer, entry point
├── utils.py      # Hàm dùng chung: resize không méo/crop, mask, gradient...
├── demo_assets.py# Sinh asset placeholder để demo (XOÁ khi có asset thật)
└── assets/
    ├── background/nhanvat_bg.png
    ├── character/player.png      # model ĐÃ CÓ SẴN vòng tròn dưới chân
    ├── effect/aura.png           # (tuỳ chọn) hào quang quanh model
    ├── effect/circle.png         # (tuỳ chọn) vòng tròn phụ — thường KHÔNG cần vì model đã có sẵn
    ├── ui/top.png, bottom.png, stat_left.png, stat_right.png,
    │      hp.png, mp.png, button.png, equip.png   (tất cả tuỳ chọn)
    └── font/title.ttf, bold.ttf, normal.ttf        (tuỳ chọn)
```

## Cách dùng — CHỈ CẦN THAY FILE, KHÔNG SỬA CODE

### 1. Đổi nhân vật / background
Ghi đè file đúng tên:
- `assets/background/nhanvat_bg.png`
- `assets/character/player.png` (PNG nền trong suốt, model đã có sẵn vòng tròn chân)

### 2. Đổi Đạo (đổi toàn bộ màu UI: glow, aura, HP, MP, viền khung, chữ, icon...)
```python
from config import PlayerConfig
from render import render

p = PlayerConfig()
p.dao = "ma"     # "chinh" | "ma" | "yeu" | "quy" | "phat" | "tien"
render(p, "output/character_card.png")
```

### 3. Đổi vị trí/scale background & model (không cần sửa code, chỉ set config)
```python
p.background.scale = 1.1
p.background.x = 0
p.background.y = -40

p.model.scale = 1.0
p.model.x = 0
p.model.y = 20
p.model.rotate = 0
p.model.alpha = 1.0     # 0.0 - 1.0
```

### 4. Đổi dữ liệu nhân vật
Toàn bộ nằm trong `config.PlayerConfig`: `name`, `realm`, `combat`, `sect`,
`stats_left` / `stats_right` (5 ô mỗi bên), `equipment` (3 slot), `hp_cur/hp_max/hp_percent`,
`linhkhi_cur/linhkhi_max/linhkhi_percent`, `bottom_nav`.

### 5. Thêm asset UI thật (PNG) để thay khung vẽ tạm (fallback)
Bỏ file đúng tên vào `assets/ui/`. **Nên vẽ UI dạng trắng/xám + alpha** — hệ thống
sẽ tự "nhuộm" (tint) theo màu Đạo đang chọn, nghĩa là **1 bộ asset UI dùng chung
cho cả 6 Đạo**, không cần vẽ 6 bộ màu khác nhau.

Nếu chưa có PNG cho 1 thành phần nào đó, hệ thống tự vẽ panel kính mờ + khung góc
đỏ (theo màu Đạo) rất giống phong cách ảnh mẫu để đảm bảo LUÔN chạy được.

### 6. Đổi font
Bỏ `title.ttf` / `bold.ttf` / `normal.ttf` vào `assets/font/`. Không có thì tự
fallback sang DejaVu Sans (hỗ trợ đầy đủ dấu tiếng Việt), không bao giờ crash.

## Thứ tự layer (đúng theo yêu cầu)

```
Background → Background Effect → Model → Aura → Circle
→ UI → Text → Glow → Particle → Output
```

## Lưu ý quan trọng

- Model luôn được **contain-fit** (không méo, không crop, giữ nguyên alpha).
- Background dùng **cover-fill** (phủ kín khung, có thể crop dư — hành vi
  chuẩn của ảnh nền game mobile), có thể chỉnh qua `BACKGROUND_SCALE/X/Y`.
- Bố cục toạ độ nằm 100% trong `layout.py`, tính theo % kích thước canvas
  để bám sát ảnh mẫu — không tự sáng tạo, không đổi vị trí.
- Muốn đổi kích thước canvas: sửa `CANVAS_WIDTH` / `CANVAS_HEIGHT` trong
  `config.py`, toàn bộ toạ độ trong `layout.py` tự co giãn theo vì đều tính bằng %.

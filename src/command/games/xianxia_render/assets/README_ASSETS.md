# Thư mục assets — bỏ file ảnh vào đây

## Đặt tên theo Đạo (khuyến nghị) — TỰ ĐỘNG đổi khi player.dao đổi
6 đạo hiện có: ma | chinh | yeu | quy | phat | tien

assets/background/
    bg_ma.png       bg_chinh.png     bg_yeu.png
    bg_quy.png      bg_phat.png      bg_tien.png

assets/character/
    player_ma.png       player_chinh.png     player_yeu.png
    player_quy.png      player_phat.png      player_tien.png

→ Chỉ cần đổi player.dao = "chinh" trong config.py, code tự chọn
  bg_chinh.png + player_chinh.png (không cần sửa filename tay).

## Fallback nếu chưa vẽ đủ 6 bộ
Nếu thiếu file theo đạo, code tự thử theo thứ tự:
    background: bg_<dao>.png → bg_default.png → nhanvat_bg.png
    model:      player_<dao>.png → player_default.png → player.png
→ Có thể chỉ cần 1 bộ ảnh chung đặt tên "bg_default.png" / "player_default.png"
  dùng tạm cho mọi đạo trong lúc chưa vẽ đủ.

## Ép cứng 1 file cụ thể (bỏ qua auto theo đạo)
Trong config.py, PlayerConfig:
    background: BackgroundConfig = field(default_factory=lambda: BackgroundConfig(filename="ten_file_bat_ky.png"))
    model:      ModelConfig      = field(default_factory=lambda: ModelConfig(filename="ten_file_bat_ky.png"))
→ Khi filename có giá trị, code dùng đúng file đó, không tự chọn theo đạo nữa.

## Effect (vòng tròn chân, hào quang) — dùng chung mọi đạo
assets/effect/
    circle.png   → vòng tròn dưới chân model (tự tint màu theo đạo)
    aura.png     → hào quang quanh model (tự tint màu theo đạo)
Chỉ cần 1 file mỗi loại, không cần tách theo đạo vì code tự nhuộm màu (tint)
theo theme.primary / theme.aura_color của đạo đang chọn.

## Khác
assets/ui/    → icon PNG tuỳ chỉnh (nếu không dùng icon vẽ code)
assets/font/  → font .ttf/.otf tuỳ chỉnh

Yêu cầu ảnh:
- background: bất kỳ, sẽ tự crop-cover phủ kín canvas
- model: BẮT BUỘC PNG nền trong suốt (đã tách nền), nếu không sẽ dính khung/nền vuông đè lên background

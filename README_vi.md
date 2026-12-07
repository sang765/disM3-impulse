# disM3-impulse

**Material You Discord theme for illogical-impulse (A.K.A end-4 dotfiles)**

[English](README.md) · Tiếng Việt

`disM3-impulse` biến Discord thành một ứng dụng Material You, đổi màu theo
hình nền của bạn. Theme đọc trực tiếp palette Material 3 do `matugen` tạo ra cho
[`end-4/dots-hyprland`](https://github.com/end-4/dots-hyprland), và ghi lại CSS
mỗi khi palette thay đổi — nghĩa là đổi hình nền thì Discord cũng đổi màu theo.

## Tính năng

- 🎨 Palette Material You đầy đủ: 49 role màu M3 từ `matugen`
- 🔁 Dynamic color: tự động cập nhật khi bạn đổi hình nền
- 🌐 **Remap token toàn diện**: ~2.000 token màu của Discord (thang tonal,
  thang opacity, alias brand) được dẫn thẳng về role M3 — kể cả component mà
  theme chưa từng biết cũng theo màu hình nền của bạn
- 🧩 Hỗ trợ **Vencord**, **BetterDiscord**, **Vesktop** và **Equibop** (cùng lúc nhiều client)
- 🪟 Ghi đè cả token cũ của Discord (`--background-primary`, …) lẫn token semantic
  mới (*visual refresh*: `--text-default`, `--border-*`, …)
- 🫧 Shape & elevation theo M3: surface tonal, state layer, bo góc pill/card,
  shadow mềm, selection pill theo màu động — selector sinh từ dữ liệu class
  harvest thật của Discord (`src/reference/`), chịu được việc Discord xoay
  vòng hash hậu tố class
- 🪶 Không cần gì ngoài `python3` ≥ 3.11 — dùng polling thay vì inotify nên chạy
  được trên mọi filesystem và cả môi trường sandbox

## Cơ chế hoạt động

```
đổi hình nền
      │
      ▼
dots-hyprland: switchwall.sh → matugen
      │
      ▼
~/.local/state/quickshell/user/generated/colors.json   (các role màu M3)
      │
      ▼
disM3-impulse-watch  (theo dõi file, ghi lại CSS atomically)
      │
      ▼
thư mục themes/<client>/disM3-impulse.theme.css   (Discord tự hot-reload)
```

Generator ánh xạ từng key trong `colors.json` sang một biến CSS theo tỉ lệ 1:1:
`primary` → `--md-sys-color-primary`, `surface_container_high` →
`--md-sys-color-surface-container-high`, v.v. Sau đó theme/hook ánh xạ các role
này sang design token của Discord. Khối `:root` được tạo ra nằm **cuối cùng**,
nên nó ghi đè palette dự phòng tĩnh trong `src/theme.css`.

## Yêu cầu

- Đã cài `end-4/dots-hyprland` (hoặc setup nào tạo ra cùng file
  `colors.json` — xem mục **Định dạng palette** bên dưới)
- `python3` ≥ 3.11
- Một client được hỗ trợ: Vencord, BetterDiscord, Vesktop hoặc Equibop
- Tuỳ chọn: phiên systemd user (để watcher tự khởi động)

## Cài đặt

```bash
git clone https://github.com/sang765/disM3-impulse.git
cd disM3-impulse
./scripts/install.sh --client auto
```

`--client` nhận danh sách cách nhau bằng dấu phẩy: `vencord`, `betterdiscord`,
`vesktop`, `equibop`, kèm các từ viết tắt `auto` (mặc định — mọi thư mục đã tồn
tại), `both` (`vencord,betterdiscord`), `all` (cả bốn) và `none`.

```bash
./scripts/install.sh --client vesktop,equibop
./scripts/install.sh --client all --no-service
```

Thư mục theme mặc định (có thể đổi bằng `--themes-dir DIR`, dùng được nhiều lần):

| Client | Thư mục theme |
|:--|:--|
| Vencord | `$XDG_CONFIG_HOME/Vencord/themes` |
| BetterDiscord | `$XDG_CONFIG_HOME/BetterDiscord/themes` |
| Vesktop | `$XDG_CONFIG_HOME/vesktop/themes` |
| Equibop | `$XDG_CONFIG_HOME/equibop/themes` |

Vesktop dùng biến `VENCORD_USER_DATA_DIR`, Equibop dùng `EQUICORD_USER_DATA_DIR`;
installer cũng tôn trọng hai biến này khi tính đường dẫn (hữu ích cho bản
Flatpak/portable).

Installer sẽ:

1. copy dự án vào `~/.local/share/disM3-impulse`
2. ghi `~/.config/disM3-impulse/config.toml`
3. tạo `~/.local/bin/disM3-impulse-update` và `...-watch`
4. render theme một lần (dùng palette hiện tại, hoặc palette mẫu nếu chưa có)
5. bật unit systemd user `disM3-impulse.service` (trừ khi dùng `--no-service`)

Sau đó bật theme trong phần cài đặt của mod:

- **Vencord / Vesktop:** Settings → Vencord → Themes → bật `disM3-impulse`
- **Equibop:** Settings → Equicord → Themes → bật `disM3-impulse`
- **BetterDiscord:** Settings → BetterDiscord → Themes → bật `disM3-impulse`

## Dynamic color

Không cần cấu hình thêm. Khi `switchwall.sh` chạy (chọn hình nền, keybind hoặc
hook đổi wallpaper), `matugen` tạo lại `colors.json`. Watcher phát hiện trong
khoảng 1 giây và ghi lại CSS; Discord tự hot-reload.

Ép làm mới palette từ hình nền hiện tại:

```bash
~/.config/quickshell/ii/scripts/colors/switchwall.sh --noswitch
```

Hoặc từ một ảnh cụ thể:

```bash
~/.config/quickshell/ii/scripts/colors/switchwall.sh /path/to/wallpaper.png
```

### Tuỳ chọn: hook đổi màu ngay lập tức

Nếu muốn theme cập nhật ngay trong cùng khoảnh khắc đổi hình nền, thêm snippet
trong [`hooks/switchwall-post_process.sh`](hooks/switchwall-post_process.sh)
vào hàm `post_process()` trong
`~/.config/quickshell/ii/scripts/colors/switchwall.sh`. Snippet gọi
`disM3-impulse-update` ngay sau khi palette được tạo. Đây là tuỳ chọn — watcher
đã lo chuyện này rồi.

## Lệnh

| Lệnh | Mục đích |
|:--|:--|
| `disM3-impulse-update` | Render theme một lần từ palette hiện tại |
| `disM3-impulse-watch` | Chạy watcher ở foreground |
| `systemctl --user status disM3-impulse` | Kiểm tra trạng thái watcher |
| `journalctl --user -u disM3-impulse -f` | Xem log watcher theo thời gian thực |
| `./scripts/uninstall.sh` | Gỡ cài đặt |
| `./scripts/uninstall.sh --remove-themes` | Gỡ cài đặt và xoá luôn CSS đã tạo |

Cả hai lệnh đều nhận `--config`; `disM3-impulse-update` còn nhận `--colors`,
`--output` và `--source` để override tạm thời.

## Cấu hình

`~/.config/disM3-impulse/config.toml`:

```toml
source_css = "/home/you/.local/share/disM3-impulse/src/theme.css"
output = "/home/you/.config/Vencord/themes/disM3-impulse.theme.css"
colors_file = "/home/you/.local/state/quickshell/user/generated/colors.json"
extra_outputs = """
/home/you/.config/BetterDiscord/themes/disM3-impulse.theme.css
"""
```

| Khoá | Ý nghĩa |
|:--|:--|
| `source_css` | File stylesheet chỉnh sửa được (shape, elevation, style từng phần tử) |
| `output` | File CSS chính được tạo ra |
| `colors_file` | Palette M3 do dotfiles tạo |
| `extra_outputs` | Các file CSS bổ sung (mỗi dòng một đường dẫn) |

Đường dẫn hỗ trợ `~` và `$ENV_VARS`. Nếu không có file config, mặc định trỏ vào
chính repo, nên `python3 scripts/update-theme.py` chạy ngay sau khi clone.

## Định dạng palette

File cần đúng định dạng mà template `matugen` của dotfiles xuất ra:

```json
{
  "primary": "#d0bcff",
  "on_primary": "#381e72",
  "surface": "#1b1b1f",
  "on_surface": "#e6e1e5",
  "surface_container_high": "#2b2930",
  "outline": "#938f99"
}
```

Key dùng snake_case, giá trị phải là mã màu hex. Toàn bộ các role trong
[`colors.json`](https://github.com/end-4/dots-hyprland/blob/main/dots/.config/matugen/templates/colors.json)
đều được hỗ trợ; role nào thiếu sẽ giữ giá trị dự phòng. Xem
[`examples/colors.sample.json`](examples/colors.sample.json).

## Tuỳ biến

Sửa `~/.local/share/disM3-impulse/src/theme.css` (hoặc `src/theme.css` trong
bản clone), rồi chạy lại:

```bash
./scripts/install.sh --client auto
disM3-impulse-update
```

Nếu chỉ cần chỉnh nhỏ, bạn có thể thêm rule CSS của riêng mình vào sau file đã
tạo — Discord/BD nạp chúng sau theme. Lưu ý theme ghi đè token bằng `!important`
(Discord tự định nghĩa token trên `.theme-dark`), nên rule của bạn cũng cần
`!important` nếu muốn override một token.

## Xử lý sự cố

**Theme không hiện**
Kiểm tra file đã tạo nằm đúng thư mục theme và theme đã được bật trong
Vencord/BetterDiscord/Equicord. Nếu không chắc, chạy lại `install.sh --client ...`.

**Màu không đổi bao giờ**
Kiểm tra file palette có tồn tại và có được cập nhật không:

```bash
ls -l ~/.local/state/quickshell/user/generated/colors.json
journalctl --user -u disM3-impulse -f
```

Nếu thiếu palette, tạo một lần bằng
`~/.config/quickshell/ii/scripts/colors/switchwall.sh --noswitch`. Lưu ý
`switchwall.sh` sẽ bỏ qua việc tạo màu nếu
`appearance.wallpaperTheming.enableAppsAndShell` là `false` trong
`~/.config/illogical-impulse/config.json`.

**Discord bị trắng / sai độ tương phản**
Palette đi theo chế độ sáng/tối của `matugen`. Chọn chế độ trong phần cài đặt
giao diện của dotfiles rồi tạo lại. Palette tĩnh trong `src/theme.css` chỉ dùng
trước lần render thành công đầu tiên.

## Gỡ cài đặt

```bash
~/.local/share/disM3-impulse/scripts/uninstall.sh --remove-themes
```

## License

GPL-3.0 — giống như dotfiles. Xem [LICENSE](LICENSE).

# AniCraft-Animator-Toolkit (`TOOL_LM_PHIM` + Native WASM Plugin)

Bộ công cụ dựng phim hoạt hình 2D mã nguồn mở cho **AniCraft**, thiết kế bảng **12 tab tiếng Việt rõ chữ (`TOOL_LM_PHIM v8.8++`)** kèm **Plugin WebAssembly (`.wasm`)** chạy trực tiếp bên trong AniCraft.

---

## Thành phần chính

- **`AniCraft_MovieTool.py`**: Bảng công cụ nổi 12 tab (lưới 2 hàng x 6 cột tên tiếng Việt đầy đủ, tự động ghim trên cửa sổ AniCraft qua `--control 9878`, hỗ trợ **Tooltip tiếng Việt** khi rê chuột lên từng nút):
  - **`Tiện ích`**, **`Nhân vật`** (`Xuất hiện`, `Biến mất`, `Bật nảy`, `Tốc biến`, `Tàn ảnh`, `Bóng đen` / `Gỡ bóng đen`, `Lao tới`...), **`Đầu người`** (`Gật đầu`, `Lắc đầu`, `Lắc đầu nhanh`, `Vẩy đầu`, `Ngẩng đầu`, `Cúi đầu`, `Đầu đa năng`...).
  - **`Chiến đấu`** (`Phân thân`, `Vạn kiếm`, `Bay vòng`, `Lơ lửng`, `Năng lượng`, `Mờ viền`, `Lụa vật lý`...), **`Góc máy`** (`Xoay CAM`, `Rung CAM`, `Chong chóng`, `Thu phóng`, `Độ sâu lớp`...), **`Độ mượt`** (21 đường cong Easing trực quan kèm giải thích).
  - **`Layer`** (`Tách âm`, `Tự động nói`, `Đơn khung`, `Lặp mãi`, `Chạy 1 lần`, `Ẩn/Hiện lớp`, `Khóa lớp`, `Xếp sole`...), **`Tối ưu`** (`Phân lớp ĐT`, `Nét->Mảng`, `Dọn Thư Viện`...), **`Theo lô`** (`Bù N frame`, `Xóa N frame`, `Đổi dài KF`, `Clean`...).
  - **`Hành động`**: **`Đi bộ-ngắn`**, **`Đi bộ-dài`**, **`Chạy-ngắn`**, **`Chạy-dài`**, **`Nhảy bật`**, **`Đánh đấm`**, **`Đứng nói`**, **`Dáng chuẩn`** — tự nhận diện bộ xương (`bone.info`) để tạo keyframe khớp xương (hoặc fallback biến đổi nguyên khối nếu chưa gắn xương).
  - **`Phím tắt`** (14 ô gắn lệnh nhanh tùy biến bằng chuột phải), **`Điều hướng`** (3 nhóm thực dụng: `Công cụ & Xương`, `Xuất & Lưu`, `Bộ lọc nhanh`).
  - **Thanh điều khiển dưới cùng**: **`▶A`** (tự chạy timeline từng frame trên AniCraft), **`|◀`** / **`◀`** / **`▶`** (`Test Movie`) / **`▶`** / **`▶|`** và **`«`** (thu gọn bảng).
- **`plugins/auto_bone_motion.wasm`** (mã nguồn Zig tại `plugin_src/auto_bone_motion.zig`, `v1.1.0`): Plugin AniCraft ABI v1 — hiện dưới tên **`AniCraft-Animator-Toolkit`** trong menu **`Commands`** của AniCraft để chạy độc lập không cần Python (hỗ trợ `walk`, `run`, `jump`, `fight`, `talk`, `reset`).
- **`NhanVatDoiSong12_Rigged.anicraft`** (kèm bản xem trước `NhanVatDoiSong12_WalkTalk.gif` / `.mp4`): Nhân vật mẫu (`Scene 1`, bộ xương `BoXuong_NV12`, 5 biểu cảm `BieuCam` trong `NV_Dau`) minh họa chuỗi **120 frame**: Đi bộ -> Chạy -> Nhảy bật -> Đấm & Đá cao -> Cười nói.
- **`rig_nv12_demo.py`**: Script minh họa quy trình tách bộ phận, gắn xương, tạo biểu cảm và dựng hoạt họa từ file `.fla` bằng `anicraft-cli.exe` (`python rig_nv12_demo.py <duong_dan_file.fla>`).
- **`CaiDat_va_Mo.bat`**, **`Mo_AniCraft_Tool.bat`**, **`scripts/find_python.bat`**, **`update_anicraft.ps1`**, **`CapNhat_AniCraft.bat`**: Bộ cài & khởi chạy Portable cho mọi máy Windows (tự tải `storytold/anicraft` kèm kiểm tra `SHA256SUMS.txt`, tự lọc bỏ file stub `WindowsApps`, kiểm tra `tkinter` và hỗ trợ cài Python qua `winget`).

---

## Hướng dẫn cài đặt & sử dụng (Windows)

1. Tải về hoặc `git clone` repository này vào một thư mục bất kỳ (ví dụ `C:\Tools\AniCraft` hoặc `D:\AniCraft`).
2. Chạy **`CaiDat_va_Mo.bat`**:
   - Tự tải `AniCraft` Portable mới nhất vào `app\` (nếu chưa có).
   - Tự cài `plugins\auto_bone_motion.wasm` vào AniCraft.
   - Tự tìm Python có `tkinter` (cài tự động qua `winget` nếu máy chưa có) và tạo 2 shortcut ngoài Desktop: **`AniCraft`** & **`TOOL_LM_PHIM (AniCraft)`**.
3. **Cách mở để dùng:**
   - **Dùng bảng 12 tab + AniCraft Live:** Bấm shortcut **`TOOL_LM_PHIM (AniCraft)`** trên Desktop (hoặc chạy **`Mo_AniCraft_Tool.bat`**).
   - **Dùng plugin `.wasm` trực tiếp trong AniCraft:** Mở AniCraft -> mở 1 file bất kỳ -> vào menu **`Commands` › `AniCraft-Animator-Toolkit`** *(nếu chưa thấy, chọn **`Commands` › `Reload Plug-ins`** hoặc **`Install Plug-in...`** trỏ tới `plugins\auto_bone_motion.wasm`)*.

---

## Quy tắc đặt tên khớp xương để tự nhận diện mọi nhân vật

Tool tự chuẩn hóa tên xương (bỏ dấu, hỗ trợ cả tiếng Việt lẫn tiếng Anh):
- Đầu/cổ: `Co_Dau`, `Head`, `Neck`
- Đùi: `Dui_Trai` / `Dui_Phai` (`Thigh_L` / `Thigh_R`)
- Ống chân: `OngChan_Trai` / `OngChan_Phai` (`Shin_L` / `Shin_R`)
- Giày/bàn chân: `Giay_Trai` / `Giay_Phai` (`Foot_L` / `Foot_R`)
- Bắp tay / Cẳng tay / Bàn tay: `BapTay_Trai/Phai`, `CangTay_Trai/Phai`, `BanTay_Trai/Phai` (`UpperArm_L/R`, `Forearm_L/R`, `Hand_L/R`)

---

## Giấy phép

Phát hành theo giấy phép [MIT](LICENSE).

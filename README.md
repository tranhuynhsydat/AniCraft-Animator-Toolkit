# AniCraft + TOOL_LM_PHIM v8.8++ (Portable + Native WASM Bone Actions)

Gói công cụ dựng phim 2D hoàn chỉnh trên **AniCraft**, giữ nguyên phong cách **12 tab `TOOL_LM_PHIM v8.8++`** kèm **Plugin `.wasm` chạy trực tiếp trong AniCraft** (`Auto Walk / Run / Talk (Bones)`).

## Thành phần chính

- **`AniCraft_MovieTool.py`**: Bảng công cụ 12 tab (`T I`, `NHÂN VẬT`, `ĐẦU NGƯỜI`, `CHIẾN ĐẤU`, `GÓC MÁY`, `NỘI SUY`, `LAYER`, `TỐI ƯU`, `THEO LÔ`, `HÀNH ĐỘNG`, `PHÍM TẮT`, `ĐIỀU HƯỚNG`) kết nối live với AniCraft qua `--control 9878`.
  - Các nút **`Đi bộ-ngắn`**, **`Đi bộ-dài`**, **`Chạy-ngắn`**, **`Chạy-dài`**, **`Đứng nói`**, **`Dáng chuẩn`** (tab `HÀNH ĐỘNG`) và **`Gật đầu`**, **`Lắc đầu`**, **`Ngẩng đầu`**, **`Cúi đầu`** (tab `ĐẦU NGƯỜI`) tự động nhận diện bộ xương (`bone.info`) để tạo keyframe khớp xương thực tế (hoặc fallback sang di chuyển nguyên khối nếu chỉ chọn Shape/Graphic thường).
- **`plugins/auto_bone_motion.wasm`** (mã nguồn tại `plugin_src/auto_bone_motion.zig`): Plugin WebAssembly chuẩn AniCraft ABI v1 — cài thẳng vào menu **`Commands › Plug-ins`** của AniCraft để chạy độc lập không cần Python.
- **`NhanVatDoiSong12_Rigged.anicraft`**: Nhân vật mẫu đã tách khớp, gắn xương đầy đủ `BoXuong_NV12`, có 5 biểu cảm vector (`BieuCam` trong `NV_Dau`) và hoạt họa 60 frame đi đứng + nói chuyện mẫu.
- **`rig_nv12_demo.py`**: Script tái tạo lại toàn bộ quy trình rig & diễn hoạt nhân vật từ file `.fla` gốc bằng `anicraft-cli.exe`.
- **`update_anicraft.ps1` / `CapNhat_AniCraft.bat`**: Tự động tải / cập nhật bản AniCraft Portable mới nhất (`storytold/anicraft`, có kiểm tra SHA256, giữ nguyên thư mục `data/`).

## Hướng dẫn cài đặt & sử dụng

1. Tải về hoặc giải nén vào một thư mục (ví dụ `D:\AniCraft`).
2. Chạy **`CaiDat_va_Mo.bat`**:
   - Tự tải `AniCraft` Portable mới nhất vào `app\` (nếu chưa có).
   - Tự chép `plugins\auto_bone_motion.wasm` vào thư mục plugin của AniCraft.
   - Kiểm tra Python (hỗ trợ cài qua `winget` nếu máy trống) và tạo shortcut ngoài Desktop (`Tao_Shortcut_Desktop.bat`).
3. Những lần sau chỉ cần bấm shortcut **`TOOL_LM_PHIM (AniCraft)`** trên Desktop (hoặc `Mo_AniCraft_Tool.bat`).

## Quy tắc đặt tên khớp xương để Auto Đi/Chạy nhận diện mọi nhân vật

Tool tự nhận diện linh hoạt tên xương (tiếng Việt không dấu hoặc tiếng Anh):
- Đầu/cổ: `Co_Dau`, `Head`, `Neck`
- Đùi: `Dui_Trai` / `Dui_Phai` (`Thigh_L` / `Thigh_R`)
- Ống chân: `OngChan_Trai` / `OngChan_Phai` (`Shin_L` / `Shin_R`)
- Giày/bàn chân: `Giay_Trai` / `Giay_Phai` (`Foot_L` / `Foot_R`)
- Bắp tay / Cẳng tay / Bàn tay: `BapTay_Trai/Phai`, `CangTay_Trai/Phai`, `BanTay_Trai/Phai` (`UpperArm_L/R`, `Forearm_L/R`, `Hand_L/R`)

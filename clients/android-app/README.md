# Empire: Age of Legacy — Android App (Capacitor)

Gói này đóng gói trực tiếp giao diện web `clients/web-25d/` thành file **`.apk` debug** cài trên Android bằng **GitHub Actions** (không cần cài Android Studio trên điện thoại).

## Cách tải và cài APK

1. Đẩy các file lên GitHub (`main` hoặc nhánh `feat/android-app`).
2. Vào tab **Actions** trên GitHub → chọn workflow **Build Android Debug APK**.
3. Đợi build xanh → kéo xuống mục **Artifacts** → tải **`empire-age-of-legacy-debug-apk`**.
4. Giải nén lấy `app-debug.apk` rồi bấm cài trên Android (cho phép cài từ nguồn không xác định nếu Android hỏi).

## Kiến trúc runtime

- `clients/web-25d/` chạy hoàn toàn tĩnh (giống GitHub Pages), nên APK chạy **offline ngay trong WebView** mà không phụ thuộc server FastAPI.
- Lộ trình tiếp theo: đưa lõi mô phỏng **4X `Age of Legacy`** (kinh tế, công nghệ, ngoại giao, dynamic NPC, save/load & replay tất định) vào WebView để APK hoạt động 100% độc lập; Python `src/empire/` giữ vai trò baseline mô phỏng & kiểm thử.

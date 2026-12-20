# Empire Bots — Web 2.5D Client (`feat/web-phaser`)

Client HTML5/Canvas 2.5D không cần bước build, kết nối trực tiếp vào `empire.server` (`GET /api/state`, `POST /api/step`, `POST /api/reset`).

## Chạy nhanh trên Termux (2 tab)

Tab 1 — chạy JSON API server:
```bash
cd ~/empire-bots
PYTHONPATH=src python3 -m empire.server
```

Tab 2 — phục vụ giao diện web:
```bash
cd ~/empire-bots
python3 -m http.server 8080 --directory clients/web-25d
```

Sau đó mở trình duyệt trên điện thoại vào `http://127.0.0.1:8080`.

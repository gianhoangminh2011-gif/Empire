# Hợp đồng JSON API (`feat/client-25d`)

Mọi client đồ họa (**Phaser / PixiJS Web** hoặc **Godot 4 Android/PC**) đều giao tiếp với lõi Python qua đúng 3 endpoint sau — **không phụ thuộc thư viện ngoài**:

Chạy server ngay trên Termux hoặc PC:

```bash
PYTHONPATH=src python -m empire.server
```

## Endpoints

### 1. `GET /api/state`
Trả về snapshot `WorldState` bất biến hiện tại (`tick`, `day`, `era`, `resources`, `bots`, `active_directives`, `completed_directives`).

### 2. `POST /api/step`
Tiến 1 ngày game (`1 tick`) kèm danh sách lệnh (từ nút bấm Non-Coding **hoặc** script Code Mode).

```json
{
  "commands": [
    { "type": "spawn", "bot_id": "g1", "role": "gatherer" },
    {
      "type": "add_directive",
      "directive_id": "d_food",
      "governor_id": "gov1",
      "kind": "maintain_food_floor",
      "target_key": "food",
      "target_amount": 80,
      "tier": "CRITICAL",
      "order": 1
    }
  ]
}
```

Trả về `{ "state": {...}, "events": [...] }`.

### 3. `POST /api/reset`
```json
{ "seed": 2027 }
```
Khởi tạo lại thế giới tất định từ ngày 0.

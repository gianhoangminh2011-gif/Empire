# Empire Bots — Baseline v0.1

Lõi mô phỏng game **Empire Multi-Agent** viết thuần bằng Python 3.11+ (zero dependency cho phần lõi):

- **Dữ liệu bất biến (`frozen=True, slots=True`)**: `Resources`, `BotStats`, `BotRoster`, `TaskBoard`, `WorldState`.
- **Nâng stat qua cổng kiểm soát khắt khe**: `request_stat_upgrade()` (đủ task, đủ ngày sinh tồn, hết cooldown, đủ vàng, chưa chạm trần cứng).
- **Spawn nguyên tử từ tài nguyên đầu game**: `spawn_bot()` + chặn *soft-lock* (chưa có `gatherer` thì chỉ cho spawn `gatherer`).
- **Governor phân cấp lệnh**: `OrderedDirective(tier, order, depends_on)` + khóa cấp ưu tiên (`strict_tier_lock`).
- **Nhịp thời gian thực tế**: `1 tick = 1 ngày game` (`SeasonConfig`), trần kỷ nguyên khóa ở `early_modern`, cấm vũ khí hủy diệt (`validate_tech_spec`).
- **Headless & tất định (Deterministic)**: cùng `seed` + cùng `commands` → kết quả giống hệt 100%.

## Chạy nhanh

```bash
# Chạy demo mô phỏng 30 ngày game
PYTHONPATH=src python3 -m empire.cli

# Chạy bộ test (không cần cài pytest)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Nếu dùng uv + pytest
uv run pytest
uv run ruff check .
uv run mypy src
```

## Cấu trúc thư mục

```text
empire-bots/
├── pyproject.toml
├── src/empire/
│   ├── core/
│   │   ├── resources.py      # Resources, INITIAL_RESOURCES, SPAWN_COSTS
│   │   ├── stats.py          # BotStats, UpgradeRule, request_stat_upgrade
│   │   └── allegiance.py     # Allegiance (empire / confidant / deathsworn)
│   ├── agents/
│   │   ├── roster.py         # BotRecord, BotRoster, spawn_bot
│   │   └── governor.py       # Directive, DirectiveTier, run_governor_queue
│   ├── world/
│   │   ├── tasks.py          # Task, TaskBoard
│   │   ├── eras.py           # SeasonConfig, EraConfig, validate_tech_spec
│   │   └── engine.py         # WorldState, step, simulate
│   └── cli.py                # Demo mô phỏng 30 ngày game
└── tests/
    └── test_baseline.py      # Kiểm thử bất biến, spawn, upgrade, governor, determinism
```

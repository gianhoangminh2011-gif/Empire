# `empire_fast` — Rust Kernel (`feat/sim-core-fast`)

Module tăng tốc bằng **Rust + PyO3** cho các phép tính nặng trong **Empire Bots**:
- `update_elo_fast(winner, loser, k_factor=32.0, is_draw=False)`
- `simulate_siege_fast(...)`

## Chạy test Rust (nếu đã cài Rust toolchain)
```bash
cd crates/empire_fast
cargo test
```

## Biên dịch thành thư viện Python (bằng `maturin`)
```bash
cd crates/empire_fast
pip install maturin
maturin develop --release
```

Sau khi build, Python gọi trực tiếp:
```python
import empire_fast
print(empire_fast.update_elo_fast(1200.0, 1200.0))
```

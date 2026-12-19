"""CLI demo running the integrated 180-day Empire Bots campaign."""

from empire.scenario import run_integrated_campaign


def main() -> None:
    s = run_integrated_campaign(days=180, seed=2027)
    print(f"=== Chiến dịch mô phỏng {s.days} ngày (seed={s.seed}) ===")
    print(f"Kho tài nguyên: {s.final_resources}")
    print(f"Bot sống: {s.alive_bots} | Chỉ thị hoàn thành: {list(s.completed_directives)}")
    print(
        f"Tài chính: gold={s.fiscal.gold}, debt={s.fiscal.debt}, "
        f"purity={s.fiscal.coin_purity}, inflation={s.fiscal.inflation}"
    )
    print(
        f"Đồng hóa {s.assimilation.origin_faction}: "
        f"remaining_days={s.assimilation.remaining_days}, "
        f"unrest={s.assimilation.unrest:.1f}, status={s.assimilation.status}"
    )
    print(
        f"Quyền lực gov1: ambition={s.power.ambition:.1f}, "
        f"loyalty={s.power.loyalty:.1f}, status={s.power.status}"
    )
    print(
        f"Liên minh {s.treaty.treaty_id}: trust={s.treaty.trust:.1f}, active={s.treaty.active}"
    )
    print(
        f"Thuần hóa chim đưa tin: {'Xong' if s.taming_completed else 'Chưa'} | "
        f"Skill g1: v{s.skill_version} | Ám sát: {s.assassination_outcome}"
    )
    print(f"Doctrine tổ hợp: {s.active_modifiers}")
    print(f"Elo sau trận Rank mẫu: thắng={s.elo_after_match[0]}, thua={s.elo_after_match[1]}")
    print("Các sự kiện nổi bật:")
    for item in s.highlights[:8]:
        print(f"  - {item}")


if __name__ == "__main__":
    main()

//! Rust acceleration kernel for Empire Bots (`feat/sim-core-fast`).
//! Matches the exact math of `empire.ranked.match.update_elo` and
//! `empire.ranked.siege.resolve_siege_day`.

use pyo3::prelude::*;

/// Fast Elo rating calculation matching Python's `update_elo`.
#[pyfunction]
#[pyo3(signature = (winner_rating, loser_rating, k_factor=32.0, is_draw=false))]
fn update_elo_fast(
    winner_rating: f64,
    loser_rating: f64,
    k_factor: f64,
    is_draw: bool,
) -> (f64, f64) {
    let expected_w = 1.0 / (1.0 + 10.0_f64.powf((loser_rating - winner_rating) / 400.0));
    let expected_l = 1.0 - expected_w;

    let score_w = if is_draw { 0.5 } else { 1.0 };
    let score_l = if is_draw { 0.5 } else { 0.0 };

    let new_w = ((winner_rating + k_factor * (score_w - expected_w)) * 10.0).round() / 10.0;
    let new_l = ((loser_rating + k_factor * (score_l - expected_l)) * 10.0).round() / 10.0;
    (new_w, new_l)
}

/// Fast headless siege simulation returning (winner_code, days_elapsed, atk_left, def_left, wall_hp).
/// winner_code: 1 = attacker, 2 = defender, 0 = draw.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn simulate_siege_fast(
    max_days: u32,
    mut atk_soldiers: i32,
    mut def_garrison: i32,
    mut wall_hp: f64,
    artillery_power: f64,
    era_fort_mult: f64,
    terrain_fort_bonus: f64,
    artillery_pierce: f64,
    supply_cut_attrition: f64,
    atk_supply_ok: bool,
    def_supply_ok: bool,
) -> (u8, u32, i32, i32, f64) {
    let pierce = artillery_pierce.min(0.95);
    let raw_fort_mult = era_fort_mult * terrain_fort_bonus;

    for day in 1..=max_days {
        let wall_factor = if wall_hp <= 0.0 {
            1.0
        } else {
            (raw_fort_mult * (1.0 - pierce)).max(1.0)
        };

        let wall_damage = artillery_power * (1.0 + pierce);
        wall_hp = (wall_hp - wall_damage).max(0.0);

        let atk_power = (atk_soldiers as f64) * if atk_supply_ok { 1.0 } else { 0.65 };
        let def_power =
            (def_garrison as f64) * wall_factor * if def_supply_ok { 1.0 } else { 0.65 };

        let mut atk_loss = ((def_power / atk_power.max(1.0)) * 2.5).round().max(1.0) as i32;
        let mut def_loss = ((atk_power / def_power.max(1.0)) * 2.5).round().max(1.0) as i32;

        if !atk_supply_ok {
            atk_loss += ((atk_soldiers as f64) * supply_cut_attrition * 0.2)
                .round()
                .max(1.0) as i32;
        }
        if !def_supply_ok {
            def_loss += ((def_garrison as f64) * supply_cut_attrition * 0.2)
                .round()
                .max(1.0) as i32;
        }

        atk_soldiers = (atk_soldiers - atk_loss).max(0);
        def_garrison = (def_garrison - def_loss).max(0);

        if def_garrison == 0 {
            return (1, day, atk_soldiers, def_garrison, (wall_hp * 10.0).round() / 10.0);
        }
        if atk_soldiers == 0 {
            return (2, day, atk_soldiers, def_garrison, (wall_hp * 10.0).round() / 10.0);
        }
    }

    (0, max_days, atk_soldiers, def_garrison, (wall_hp * 10.0).round() / 10.0)
}

#[pymodule]
fn empire_fast(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(update_elo_fast, m)?)?;
    m.add_function(wrap_pyfunction!(simulate_siege_fast, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn elo_matches_python_reference() {
        let (w, l) = update_elo_fast(1200.0, 1200.0, 32.0, false);
        assert_eq!((w, l), (1216.0, 1184.0));
    }

    #[test]
    fn early_modern_breaks_fortress_faster() {
        let (_, days_med, _, _, _) =
            simulate_siege_fast(120, 80, 45, 100.0, 12.0, 2.2, 1.8, 0.10, 0.18, true, true);
        let (_, days_mod, _, _, _) =
            simulate_siege_fast(120, 80, 45, 100.0, 12.0, 1.3, 1.8, 0.65, 0.22, true, true);
        assert!(days_mod < days_med);
    }
}

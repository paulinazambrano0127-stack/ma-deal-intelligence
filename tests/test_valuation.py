"""Valuation model tests. Expected values are calculated by hand (see comments)."""

import pandas as pd
import pytest

from src import valuation as v


def test_rule_of_40():
    assert v.rule_of_40(30, 10) == 40


def test_multiple_equals_sector_base_at_rule_of_40():
    assert v.implied_multiple("Vertical SaaS", 30, 10) == 5.0


def test_multiple_rewards_quality():
    # AI tooling base 9.0x; Rule of 40 = 60 -> factor 1 + 0.02 * 20 = 1.4 -> 12.6x
    assert v.implied_multiple("AI tooling", 60, 0) == 12.6


@pytest.mark.parametrize("growth, margin, expected", [
    (-100, 0, 5.0 * 0.4),   # factor would be negative -> floor at 0.4x base
    (100, 40, 5.0 * 2.0),   # factor 3.0 -> capped at 2x base
])
def test_multiple_is_bounded(growth, margin, expected):
    assert v.implied_multiple("Vertical SaaS", growth, margin) == expected


def test_unknown_sector_raises():
    with pytest.raises(ValueError, match="Unknown sector"):
        v.implied_multiple("Crypto", 10, 10)


def test_comps_range():
    out = v.comps_valuation(10, "Vertical SaaS", 30, 10)   # 10 x 5.0x = 50, +/- 15%
    assert out == {"multiple": 5.0, "ev_low": 42.5, "ev_mid": 50.0, "ev_high": 57.5}


def test_comps_rejects_negative_revenue():
    with pytest.raises(ValueError):
        v.comps_valuation(-1, "Vertical SaaS", 30, 10)


def test_price_gap():
    assert v.price_gap_pct(120, 100) == 20.0
    assert v.price_gap_pct(80, 100) == -20.0
    with pytest.raises(ValueError):
        v.price_gap_pct(80, 0)


def test_dcf_one_year_hand_calculation():
    # Revenue 100 -> 103 (3% growth), EBITDA 25% = 25.75, tax 25% = 6.4375, reinvestment 4% = 4.12
    # FCF = 15.1925; PV = 15.1925 / 1.10 = 13.811
    # TV = 15.1925 x 1.03 / (0.10 - 0.03) = 223.547; PV(TV) = 203.224; EV = 217.04
    out = v.dcf(100, 3, 25, target_margin_pct=25, wacc_pct=10, terminal_growth_pct=3, years=1)
    assert out["pv_fcf"] == pytest.approx(13.8, abs=0.05)
    assert out["pv_terminal_value"] == pytest.approx(203.2, abs=0.05)
    assert out["enterprise_value"] == pytest.approx(217.0, abs=0.05)


def test_dcf_no_tax_on_losses():
    out = v.dcf(100, 3, -10, target_margin_pct=-10, wacc_pct=10, terminal_growth_pct=3, years=1)
    fcf = out["projections"]["fcf"].iloc[0]
    assert fcf == pytest.approx(-10.3 - 4.12)


def test_dcf_growth_fades_to_terminal_rate():
    proj = v.dcf(50, 40, 0, years=5, terminal_growth_pct=3)["projections"]
    assert proj["growth_pct"].iloc[-1] == 3.0
    assert proj["growth_pct"].is_monotonic_decreasing


def test_dcf_requires_wacc_above_growth():
    with pytest.raises(ValueError, match="WACC"):
        v.dcf(100, 10, 10, wacc_pct=3, terminal_growth_pct=3)


def test_sensitivity_direction():
    table = v.dcf_sensitivity([10, 12, 14], [2, 3], revenue=100, growth_pct=20, ebitda_margin_pct=10)
    assert table.shape == (3, 2)
    assert table["g = 3.0%"].is_monotonic_decreasing          # higher WACC -> lower EV
    assert (table["g = 3.0%"] > table["g = 2.0%"]).all()      # higher growth -> higher EV


def test_sensitivity_blank_when_wacc_not_above_growth():
    table = v.dcf_sensitivity([3, 10], [3], revenue=100, growth_pct=20, ebitda_margin_pct=10)
    assert pd.isna(table.iloc[0, 0])

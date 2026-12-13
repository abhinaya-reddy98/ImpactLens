"""Core consumption arithmetic. Sign conventions are documented per function."""


def absolute_savings(pre_kwh: float, post_kwh: float) -> float:
    """kWh saved: positive means consumption fell."""
    return pre_kwh - post_kwh


def percentage_savings(pre_kwh: float, post_kwh: float) -> float | None:
    """Percent saved relative to the pre period; None if undefined."""
    if pre_kwh is None or post_kwh is None or pre_kwh <= 0:
        return None
    return 100.0 * (pre_kwh - post_kwh) / pre_kwh


def difference_in_differences(treatment_pre: float, treatment_post: float,
                              control_pre: float, control_post: float) -> float:
    """(T_post - T_pre) - (C_post - C_pre).

    NEGATIVE: participants' consumption fell relative to control (energy saved).
    POSITIVE: participants' consumption rose relative to control (no saving).
    """
    return (treatment_post - treatment_pre) - (control_post - control_pre)

import pandas as pd
import pytest

import generate_data

REQUIRED = {"customer_id", "campaign_id", "participation_status", "customer_segment", "region",
            "household_type", "consumption_kwh", "campaign_start_date",
            "pre_campaign_consumption_kwh", "post_campaign_consumption_kwh", "household_size",
            "average_monthly_bill"}


def test_reproducible_with_fixed_seed():
    a, b = generate_data.generate(200, seed=1), generate_data.generate(200, seed=1)
    for left, right in zip(a, b):
        pd.testing.assert_frame_equal(left, right)


def test_different_seed_changes_data():
    a, b = generate_data.generate(200, seed=1), generate_data.generate(200, seed=2)
    assert not a[2]["consumption_kwh"].equals(b[2]["consumption_kwh"])


def test_full_size_shape_and_columns():
    customers, campaigns, records = generate_data.generate()
    assert customers["customer_id"].nunique() == 5000
    assert records["month"].nunique() == 12
    assert len(campaigns) == 5
    assert REQUIRED <= set(records.columns)
    assert customers["customer_segment"].nunique() >= 4


def test_every_campaign_has_treatment_and_control(dataset):
    counts = dataset[0].groupby(["campaign_id", "participation_status"]).size().unstack()
    assert (counts > 30).all().all()


def test_missing_data_present_but_limited(dataset):
    customers, _, records = dataset
    absent = 1 - len(records) / (len(customers) * 12)
    assert 0 < absent < 0.02
    assert 0 < records["consumption_kwh"].isna().mean() < 0.03
    assert (records["consumption_kwh"].dropna() >= 0).all()


def test_true_effects_are_not_exposed():
    assert not any("effect" in c for c in generate_data.campaigns_frame().columns)


def test_too_few_customers_rejected():
    with pytest.raises(ValueError):
        generate_data.generate(n_customers=3)

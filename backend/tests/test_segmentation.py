import pandas as pd
import pytest

from app.analytics import segmentation as sg


@pytest.fixture(scope="module")
def features(periods):
    return sg.build_features(periods)


def test_features_complete_and_controls_have_no_response(features, periods):
    assert not features[sg.FEATURES].isna().any().any()
    controls = periods.loc[~periods["is_participant"], "customer_id"]
    assert (features[features["customer_id"].isin(controls)]["campaign_response_pct"] == 0).all()


def test_every_customer_gets_one_descriptive_label(features):
    assignments, summary, score = sg.segment_customers(features)
    assert len(assignments) == len(features)
    assert len({s["segment_label"] for s in summary}) == len(summary) == 5
    assert -1 <= score <= 1


def test_segmentation_is_reproducible(features):
    a, b = sg.segment_customers(features)[0], sg.segment_customers(features)[0]
    pd.testing.assert_series_equal(a["segment_label"], b["segment_label"])


def test_labels_follow_characteristics_not_cluster_numbers():
    profile = pd.DataFrame({
        "avg_consumption": [800, 200, 450, 500], "variability": [0.1, 0.1, 0.1, 0.5],
        "household_size": [4, 2, 3, 3], "campaign_response_pct": [0, 0, 0, 0]},
        index=[0, 1, 2, 3])
    expected = {0: "High Consumption", 1: "Low Consumption", 2: "Moderate Consumption",
                3: "High Variability"}
    assert sg.label_clusters(profile) == expected
    shuffled = profile.rename(index={0: 3, 1: 0, 2: 1, 3: 2})
    assert sg.label_clusters(shuffled) == {3: expected[0], 0: expected[1],
                                           1: expected[2], 2: expected[3]}


def test_near_identical_usage_is_not_called_low_and_moderate():
    profile = pd.DataFrame({
        "avg_consumption": [286, 289, 600], "variability": [0.1, 0.1, 0.1],
        "household_size": [3, 2, 4], "campaign_response_pct": [0, 0, 0]})
    labels = sg.label_clusters(profile)
    assert labels[0] == "Low Consumption (larger households)"
    assert labels[1] == "Low Consumption (smaller households)"


@pytest.mark.parametrize("k", [1, 9])
def test_invalid_cluster_count(features, k):
    with pytest.raises(ValueError):
        sg.segment_customers(features, n_clusters=k)


def test_too_few_customers(features):
    with pytest.raises(ValueError):
        sg.segment_customers(features.head(8), n_clusters=4)

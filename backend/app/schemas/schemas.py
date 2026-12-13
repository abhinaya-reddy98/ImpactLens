"""Pydantic request and response models."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class Health(BaseModel):
    status: str
    database: str


class Customer(BaseModel):
    customer_id: str
    customer_segment: str
    region: str
    household_type: str
    household_size: int
    campaign_id: str
    is_participant: bool
    avg_monthly_consumption_kwh: float | None
    average_monthly_bill: float | None
    behavioural_segment: str | None


class CustomerPage(BaseModel):
    items: list[Customer]
    total: int
    page: int
    page_size: int


class Campaign(BaseModel):
    campaign_id: str
    campaign_name: str
    campaign_type: str
    description: str
    start_date: date


class CampaignStats(Campaign):
    cohort_size: int
    participants: int
    controls: int
    participation_rate_pct: float


class FilterOptions(BaseModel):
    campaigns: list[Campaign]
    regions: list[str]
    customer_segments: list[str]


class Describe(BaseModel):
    n: int
    mean: float | None
    median: float | None
    std: float | None
    ci_low: float | None
    ci_high: float | None


class Group(BaseModel):
    customers: int
    pre: Describe
    post: Describe
    change_kwh: float | None
    raw_savings_kwh: float | None
    raw_savings_pct: float | None


class TwoSample(BaseModel):
    difference: float | None
    std_error: float | None
    ci_low: float | None
    ci_high: float | None
    t_statistic: float | None
    p_value: float | None
    cohens_d: float | None


class Paired(BaseModel):
    n: int
    mean_change: float | None
    paired_t_p_value: float | None
    wilcoxon_p_value: float | None


class Evaluation(BaseModel):
    n_treatment: int
    n_control: int
    n_excluded: int
    treatment: Group
    control: Group
    did_kwh: float | None
    savings_kwh: float | None
    savings_pct: float | None
    ci_low_kwh: float | None
    ci_high_kwh: float | None
    total_savings_kwh: float | None
    participant_post_months: int
    p_value: float | None
    p_value_adjusted: float | None
    cohens_d: float | None
    mann_whitney_p_value: float | None
    baseline_test: TwoSample
    post_test: TwoSample
    paired_treatment: Paired
    paired_control: Paired
    verdict: str
    explanation: str


class SegmentEffect(BaseModel):
    segment: str
    n_treatment: int
    n_control: int
    savings_kwh: float | None
    savings_pct: float | None
    ci_low_kwh: float | None
    ci_high_kwh: float | None
    p_value: float | None
    sufficient_data: bool


class ParallelTrends(BaseModel):
    slope_difference: float | None
    p_value: float | None
    looks_parallel: bool | None


class CampaignEvaluation(BaseModel):
    campaign: Campaign
    evaluation: Evaluation
    segment_effects: list[SegmentEffect]
    parallel_trends: ParallelTrends


class ComparisonGroup(BaseModel):
    group: str
    pre: float | None
    post: float | None
    customers: int


class Month(BaseModel):
    month: str
    treatment: float | None
    control: float | None
    overall: float | None
    gap: float | None
    season: str
    readings: int


class Comparison(BaseModel):
    campaign: Campaign
    groups: list[ComparisonGroup]
    did_kwh: float | None
    savings_kwh: float | None
    verdict: str
    monthly: list[Month]
    campaign_start_month: str | None


class Season(BaseModel):
    season: str
    avg_kwh: float


class Trends(BaseModel):
    months: list[Month]
    seasons: list[Season]
    campaign_start_month: str | None


class RankedCampaign(BaseModel):
    rank: int
    score: float
    proven_savings: bool
    campaign_id: str
    campaign_name: str
    campaign_type: str
    participants: int
    participation_rate_pct: float
    n_treatment: int
    n_control: int
    pre_kwh: float | None
    post_kwh: float | None
    control_pre_kwh: float | None
    control_post_kwh: float | None
    raw_savings_pct: float | None
    did_kwh: float | None
    savings_kwh: float | None
    savings_pct: float | None
    ci_low_kwh: float | None
    ci_high_kwh: float | None
    p_value_adjusted: float | None
    total_savings_kwh: float | None
    participant_post_months: int
    verdict: str
    explanation: str
    segment_consistency: float | None


class Overview(BaseModel):
    total_customers: int
    total_campaigns: int
    participants: int
    participation_rate_pct: float
    avg_savings_kwh_per_month: float | None
    avg_savings_pct: float | None
    total_savings_kwh: float | None
    proven_savings_kwh: float
    excluded_customers: int
    verdict_counts: dict[str, int]
    campaigns: list[RankedCampaign]


class BehaviouralSegment(BaseModel):
    segment_label: str
    customers: int
    participants: int
    avg_consumption_kwh: float
    avg_variability: float
    avg_household_size: float
    avg_historical_kwh: float
    avg_response_pct: float | None


class ProfileSegment(SegmentEffect):
    customers: int
    avg_consumption_kwh: float
    participation_rate_pct: float


class SegmentReport(BaseModel):
    behavioural_segments: list[BehaviouralSegment]
    profile_segments: list[ProfileSegment]
    computed_at: datetime | None


class Insight(BaseModel):
    category: str
    title: str
    detail: str


class Insights(BaseModel):
    insights: list[Insight]
    segment_response: list[SegmentEffect]


class StoredResult(BaseModel):
    campaign_id: str
    campaign_name: str
    n_treatment: int
    n_control: int
    savings_kwh: float | None
    savings_pct: float | None
    ci_low_kwh: float | None
    ci_high_kwh: float | None
    p_value_adjusted: float | None
    total_savings_kwh: float | None
    verdict: str
    computed_at: datetime


class SegmentationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    n_clusters: int = Field(5, ge=2, le=8)
    random_state: int = Field(42, ge=0, le=2**31 - 1)


class Cluster(BaseModel):
    cluster_id: int
    segment_label: str
    customers: int
    avg_consumption: float
    variability: float
    household_size: float
    historical_usage: float
    campaign_response_pct: float


class SegmentationResult(BaseModel):
    customers_segmented: int
    n_clusters: int
    silhouette_score: float
    clusters: list[Cluster]


class Report(CampaignEvaluation):
    generated_at: datetime
    summary: str
    methodology: list[str]
    caveats: list[str]

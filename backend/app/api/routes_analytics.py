"""Evaluation, analytics and report endpoints."""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import Engine

from app.api.deps import Filters, engine_dep, filters_dep
from app.schemas import schemas
from app.services import evaluation_service as ev
from app.services import report_service, segmentation_service

router = APIRouter(prefix="/api")
NOT_FOUND = {404: {"description": "Campaign not found"}}
CampaignQuery = Query(None, max_length=12)


@router.get("/campaigns/{campaign_id}/evaluation", tags=["campaigns"],
            response_model=schemas.CampaignEvaluation, responses=NOT_FOUND)
def evaluation(campaign_id: str, f: Filters = Depends(filters_dep),
               engine: Engine = Depends(engine_dep)):
    return ev.campaign_evaluation(engine, campaign_id, f.region, f.customer_segment)


@router.get("/campaigns/{campaign_id}/comparison", tags=["campaigns"],
            response_model=schemas.Comparison, responses=NOT_FOUND)
def comparison(campaign_id: str, f: Filters = Depends(filters_dep),
               engine: Engine = Depends(engine_dep)):
    return ev.comparison(engine, campaign_id, f.region, f.customer_segment)


@router.get("/analytics/overview", tags=["analytics"], response_model=schemas.Overview)
def overview(campaign_id: str | None = CampaignQuery, f: Filters = Depends(filters_dep),
             engine: Engine = Depends(engine_dep)):
    return ev.overview(engine, campaign_id, f.region, f.customer_segment)


@router.get("/analytics/monthly-trends", tags=["analytics"], response_model=schemas.Trends)
def trends(campaign_id: str | None = CampaignQuery, f: Filters = Depends(filters_dep),
           engine: Engine = Depends(engine_dep)):
    return ev.monthly_trends(engine, campaign_id, f.region, f.customer_segment)


@router.get("/analytics/customer-segments", tags=["analytics"],
            response_model=schemas.SegmentReport)
def segments(campaign_id: str | None = CampaignQuery, f: Filters = Depends(filters_dep),
             engine: Engine = Depends(engine_dep)):
    return segmentation_service.segment_report(engine, campaign_id, f.region, f.customer_segment)


@router.get("/analytics/campaign-ranking", tags=["analytics"],
            response_model=list[schemas.RankedCampaign])
def ranking(campaign_id: str | None = CampaignQuery, f: Filters = Depends(filters_dep),
            engine: Engine = Depends(engine_dep)):
    return ev.ranking(engine, campaign_id, f.region, f.customer_segment)


@router.get("/analytics/insights", tags=["analytics"], response_model=schemas.Insights)
def insights(campaign_id: str | None = CampaignQuery, f: Filters = Depends(filters_dep),
             engine: Engine = Depends(engine_dep)):
    return ev.insights(engine, campaign_id, f.region, f.customer_segment)


@router.post("/analytics/run-evaluation", tags=["analytics"],
             response_model=list[schemas.StoredResult])
def run_evaluation(engine: Engine = Depends(engine_dep)):
    """Evaluate all campaigns and append the results to the database."""
    return ev.run_and_store(engine)


@router.post("/analytics/run-segmentation", tags=["analytics"],
             response_model=schemas.SegmentationResult)
def run_segmentation(body: schemas.SegmentationRequest | None = None,
                     engine: Engine = Depends(engine_dep)):
    body = body or schemas.SegmentationRequest()
    return segmentation_service.run_and_store(engine, body.n_clusters, body.random_state)


@router.get("/reports/campaign/{campaign_id}", tags=["reports"],
            response_model=schemas.Report, responses=NOT_FOUND)
def report(campaign_id: str, format: Literal["json", "markdown"] = "json",
           f: Filters = Depends(filters_dep), engine: Engine = Depends(engine_dep)):
    data = report_service.campaign_report(engine, campaign_id, f.region, f.customer_segment)
    if format == "markdown":
        return PlainTextResponse(report_service.to_markdown(data), media_type="text/markdown",
                                 headers={"Content-Disposition":
                                          f'attachment; filename="report-{data["campaign"]["campaign_id"]}.md"'})
    return data

from typing import Optional

from fastapi import APIRouter

from indexer.metrics.collector import MetricsCollector


router = APIRouter(prefix="/indexer", tags=["indexer"])

_global_collector: Optional[MetricsCollector] = None


def set_global_collector(collector: MetricsCollector) -> None:
    """Set global metrics collector"""
    global _global_collector
    _global_collector = collector


@router.get("/metrics")
async def get_metrics(chain: Optional[str] = None):
    """
    Get indexing metrics in JSON format.
    
    :param chain: Chain identifier (optional, returns all if not specified)
    :return: Metrics in JSON format
    """
    collector = _global_collector or MetricsCollector()
    
    if chain:
        return {
            "chain": chain,
            **collector.get_metrics(chain)
        }
    
    return {
        "message": "Specify chain parameter to get metrics"
    }


def get_metrics_router() -> APIRouter:
    """Get metrics router"""
    return router

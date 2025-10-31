from prometheus_client import Counter, Histogram, Gauge

indexer_block_processing_p95 = Histogram(
    'indexer_block_processing_p95_seconds',
    'P95 block processing time in seconds',
    ['chain']
)

indexer_events_per_second = Gauge(
    'indexer_events_per_second',
    'Events processed per second',
    ['chain']
)

indexer_reorg_total = Counter(
    'indexer_reorg_total',
    'Total number of reorganizations detected',
    ['chain']
)

indexer_db_latency = Histogram(
    'indexer_db_latency_seconds',
    'Database latency in seconds',
    ['chain']
)

indexer_last_processed_block = Gauge(
    'indexer_last_processed_block',
    'Last processed block number',
    ['chain']
)


class PrometheusExporter:
    """Prometheus metrics exporter"""
    
    def __init__(self):
        self.metrics_map = {
            'block_processing_p95_ms': indexer_block_processing_p95,
            'events_per_second': indexer_events_per_second,
            'reorg_total': indexer_reorg_total,
            'db_latency_p95_ms': indexer_db_latency,
            'last_processed_block': indexer_last_processed_block,
        }
    
    def update_metrics(self, chain: str, metrics: dict) -> None:
        """Update Prometheus metrics from metrics dict"""
        for metric_name, value in metrics.items():
            if metric_name in self.metrics_map:
                prometheus_metric = self.metrics_map[metric_name]
                
                if metric_name in ['block_processing_p95_ms', 'db_latency_p95_ms']:
                    prometheus_metric.labels(chain=chain).observe(value / 1000.0)
                elif metric_name == 'events_per_second':
                    prometheus_metric.labels(chain=chain).set(value)
                elif metric_name == 'reorg_total':
                    current = prometheus_metric.labels(chain=chain)._value._value
                    if value > current:
                        prometheus_metric.labels(chain=chain).inc(value - current)
                elif metric_name == 'last_processed_block':
                    prometheus_metric.labels(chain=chain).set(value)

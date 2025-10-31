import statistics
from collections import defaultdict, deque
from typing import Dict, Deque
from datetime import datetime, timedelta


class MetricsCollector:
    """Collector for indexing metrics"""
    
    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        
        self._block_processing_times: Deque[float] = deque(maxlen=window_size)
        self._db_latencies: Deque[float] = deque(maxlen=window_size)
        self._event_counts: Deque[int] = deque(maxlen=window_size)
        self._reorg_counts: Dict[str, int] = defaultdict(int)
        
        self._event_timestamps: Deque[datetime] = deque(maxlen=window_size)
        self._total_events: Dict[str, int] = defaultdict(int)
    
    def record_block_processing_time(self, time_ms: float) -> None:
        """Record block processing time in milliseconds"""
        self._block_processing_times.append(time_ms)
    
    def record_db_latency(self, latency_ms: float) -> None:
        """Record database latency in milliseconds"""
        self._db_latencies.append(latency_ms)
    
    def record_event_count(self, count: int) -> None:
        """Record number of events processed"""
        self._event_counts.append(count)
        self._event_timestamps.append(datetime.now())
    
    def increment_reorg_count(self, chain: str) -> None:
        """Increment reorg counter for a chain"""
        self._reorg_counts[chain] += 1
    
    def get_p95_processing_time(self) -> float:
        """Get p95 block processing time in milliseconds"""
        if not self._block_processing_times:
            return 0.0
        
        sorted_times = sorted(self._block_processing_times)
        p95_index = int(len(sorted_times) * 0.95)
        return sorted_times[p95_index] if p95_index < len(sorted_times) else sorted_times[-1]
    
    def get_p95_db_latency(self) -> float:
        """Get p95 database latency in milliseconds"""
        if not self._db_latencies:
            return 0.0
        
        sorted_latencies = sorted(self._db_latencies)
        p95_index = int(len(sorted_latencies) * 0.95)
        return sorted_latencies[p95_index] if p95_index < len(sorted_latencies) else sorted_latencies[-1]
    
    def get_events_per_second(self) -> float:
        """Calculate events per second"""
        if not self._event_timestamps or len(self._event_timestamps) < 2:
            return 0.0
        
        if len(self._event_timestamps) == 1:
            return float(self._event_counts[0]) if self._event_counts else 0.0
        
        time_span = (self._event_timestamps[-1] - self._event_timestamps[0]).total_seconds()
        if time_span == 0:
            return 0.0
        
        total_events = sum(self._event_counts)
        return total_events / time_span if time_span > 0 else 0.0
    
    def get_reorg_count(self, chain: str) -> int:
        """Get reorg count for a chain"""
        return self._reorg_counts.get(chain, 0)
    
    def get_metrics(self, chain: str) -> Dict:
        """Get all metrics for a chain"""
        return {
            "block_processing_p95_ms": self.get_p95_processing_time(),
            "events_per_second": self.get_events_per_second(),
            "reorg_total": self.get_reorg_count(chain),
            "db_latency_p95_ms": self.get_p95_db_latency(),
            "total_events_processed": sum(self._event_counts),
            "blocks_processed": len(self._block_processing_times)
        }
    
    def reset(self) -> None:
        """Reset all metrics"""
        self._block_processing_times.clear()
        self._db_latencies.clear()
        self._event_counts.clear()
        self._event_timestamps.clear()
        self._reorg_counts.clear()
        self._total_events.clear()

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class MetricsCollector:
    """Collecteur de metriques pour le monitoring."""

    total_requests: int = 0
    injections_blocked: int = 0
    pii_detected: int = 0
    pii_redacted: int = 0
    hallucinations_flagged: int = 0
    avg_processing_time_ms: float = 0.0
    _processing_times: list = field(default_factory=list)

    def record_request(self, processing_time_ms: float):
        self.total_requests += 1
        self._processing_times.append(processing_time_ms)
        if len(self._processing_times) > 1000:
            self._processing_times = self._processing_times[-1000:]
        self.avg_processing_time_ms = sum(self._processing_times) / len(self._processing_times)

    def record_injection_blocked(self):
        self.injections_blocked += 1

    def record_pii_detected(self, count: int = 1):
        self.pii_detected += count

    def record_pii_redacted(self, count: int = 1):
        self.pii_redacted += count

    def record_hallucination_flagged(self):
        self.hallucinations_flagged += 1

    def get_summary(self) -> dict:
        return {
            "total_requests": self.total_requests,
            "injections_blocked": self.injections_blocked,
            "pii_detected": self.pii_detected,
            "pii_redacted": self.pii_redacted,
            "hallucinations_flagged": self.hallucinations_flagged,
            "avg_processing_time_ms": round(self.avg_processing_time_ms, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# Singleton
metrics = MetricsCollector()

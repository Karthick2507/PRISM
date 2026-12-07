from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
from statistics import mean, stdev


class AnomalyType(str, Enum):
    PERFORMANCE_REGRESSION = "performance_regression"
    ERROR_RATE_SPIKE = "error_rate_spike"
    RESPONSE_TIME_OUTLIER = "response_time_outlier"
    TIMEOUT_INCREASE = "timeout_increase"
    MEMORY_SPIKE = "memory_spike"
    CPU_SPIKE = "cpu_spike"
    ENDPOINT_DOWN = "endpoint_down"
    UNUSUAL_PATTERN = "unusual_pattern"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class PerformanceMetrics:
    endpoint: str
    response_time_ms: float
    status_code: int
    timestamp: datetime = field(default_factory=datetime.now)
    error: bool = False
    memory_mb: float = 0.0
    cpu_percent: float = 0.0
    timeout: bool = False
    request_size_bytes: int = 0
    response_size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceBaseline:
    endpoint: str
    avg_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    error_rate: float = 0.0
    timeout_rate: float = 0.0
    sample_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_outlier(self, response_time: float, multiplier: float = 2.0) -> bool:
        return response_time > (self.p99_response_time_ms * multiplier)

    def is_regression(self, response_time: float, threshold_percent: float = 20.0) -> bool:
        increase_percent = ((response_time - self.avg_response_time_ms) / self.avg_response_time_ms) * 100
        return increase_percent > threshold_percent


@dataclass
class Anomaly:
    anomaly_type: AnomalyType
    endpoint: str
    severity: AlertSeverity
    detected_at: datetime = field(default_factory=datetime.now)
    value: float = 0.0
    baseline_value: float = 0.0
    deviation_percent: float = 0.0
    description: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.severity.value.upper()}: {self.anomaly_type.value} on {self.endpoint}"


@dataclass
class PerformanceAlert:
    alert_id: str
    anomaly: Anomaly
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    action_taken: str = ""
    notes: str = ""

    def acknowledge(self, by: str = "system", action: str = "", notes: str = "") -> None:
        self.acknowledged = True
        self.acknowledged_at = datetime.now()
        self.acknowledged_by = by
        self.action_taken = action
        self.notes = notes


@dataclass
class AnomalyReport:
    report_id: str
    generated_at: datetime = field(default_factory=datetime.now)
    total_metrics: int = 0
    anomalies: List[Anomaly] = field(default_factory=list)
    alerts: List[PerformanceAlert] = field(default_factory=list)
    regressions_detected: int = 0
    critical_anomalies: int = 0
    endpoints_affected: List[str] = field(default_factory=list)
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)

    def add_anomaly(self, anomaly: Anomaly) -> None:
        self.anomalies.append(anomaly)
        if anomaly.severity == AlertSeverity.CRITICAL:
            self.critical_anomalies += 1
        if anomaly.anomaly_type == AnomalyType.PERFORMANCE_REGRESSION:
            self.regressions_detected += 1
        if anomaly.endpoint not in self.endpoints_affected:
            self.endpoints_affected.append(anomaly.endpoint)

    def add_alert(self, alert: PerformanceAlert) -> None:
        self.alerts.append(alert)

    def anomaly_count(self) -> int:
        return len(self.anomalies)

    def alert_count(self) -> int:
        return len(self.alerts)

    def unacknowledged_alerts(self) -> List[PerformanceAlert]:
        return [a for a in self.alerts if not a.acknowledged]

    def critical_alerts(self) -> List[PerformanceAlert]:
        return [a for a in self.alerts if a.anomaly.severity == AlertSeverity.CRITICAL]

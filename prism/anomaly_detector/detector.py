from typing import Dict, List, Optional
from datetime import datetime, timedelta
from statistics import mean, stdev
import uuid

from .models import (
    Anomaly,
    AnomalyReport,
    AnomalyType,
    AlertSeverity,
    PerformanceAlert,
    PerformanceBaseline,
    PerformanceMetrics,
)
from prism.core.errors import ValidationError


class AnomalyDetector:
    def __init__(self, response_time_threshold_percent: float = 20.0, error_rate_threshold: float = 5.0):
        self.response_time_threshold_percent = response_time_threshold_percent
        self.error_rate_threshold = error_rate_threshold
        self.baselines: Dict[str, PerformanceBaseline] = {}
        self.metrics_history: List[PerformanceMetrics] = []

    def add_baseline(self, baseline: PerformanceBaseline) -> None:
        if not baseline.endpoint:
            raise ValidationError("AnomalyDetector", "add_baseline", "Endpoint cannot be empty")
        self.baselines[baseline.endpoint] = baseline

    def record_metric(self, metric: PerformanceMetrics) -> None:
        if not metric.endpoint:
            raise ValidationError("AnomalyDetector", "record_metric", "Endpoint cannot be empty")
        self.metrics_history.append(metric)

    def detect_anomalies(self) -> List[Anomaly]:
        anomalies = []

        for metric in self.metrics_history[-100:]:
            baseline = self.baselines.get(metric.endpoint)
            if not baseline:
                continue

            if metric.error:
                anomaly = self._check_error_spike(metric, baseline)
                if anomaly:
                    anomalies.append(anomaly)

            if metric.timeout:
                anomaly = Anomaly(
                    anomaly_type=AnomalyType.TIMEOUT_INCREASE,
                    endpoint=metric.endpoint,
                    severity=AlertSeverity.WARNING,
                    value=1.0,
                    baseline_value=0.0,
                    description=f"Timeout detected on {metric.endpoint}",
                )
                anomalies.append(anomaly)

            if baseline.is_outlier(metric.response_time_ms):
                anomaly = Anomaly(
                    anomaly_type=AnomalyType.RESPONSE_TIME_OUTLIER,
                    endpoint=metric.endpoint,
                    severity=AlertSeverity.WARNING,
                    value=metric.response_time_ms,
                    baseline_value=baseline.p99_response_time_ms,
                    deviation_percent=((metric.response_time_ms - baseline.p99_response_time_ms) / baseline.p99_response_time_ms) * 100,
                    description=f"Response time {metric.response_time_ms}ms exceeds baseline {baseline.p99_response_time_ms}ms",
                )
                anomalies.append(anomaly)

            if baseline.is_regression(metric.response_time_ms, self.response_time_threshold_percent):
                anomaly = Anomaly(
                    anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
                    endpoint=metric.endpoint,
                    severity=AlertSeverity.CRITICAL,
                    value=metric.response_time_ms,
                    baseline_value=baseline.avg_response_time_ms,
                    deviation_percent=((metric.response_time_ms - baseline.avg_response_time_ms) / baseline.avg_response_time_ms) * 100,
                    description=f"Performance regression: {metric.response_time_ms}ms vs baseline {baseline.avg_response_time_ms}ms",
                )
                anomalies.append(anomaly)

        return anomalies

    def _check_error_spike(self, metric: PerformanceMetrics, baseline: PerformanceBaseline) -> Optional[Anomaly]:
        if baseline.error_rate == 0.0:
            return Anomaly(
                anomaly_type=AnomalyType.ERROR_RATE_SPIKE,
                endpoint=metric.endpoint,
                severity=AlertSeverity.CRITICAL,
                value=1.0,
                baseline_value=baseline.error_rate,
                description=f"Error on previously healthy endpoint {metric.endpoint}",
            )

        return None

    def get_baseline(self, endpoint: str) -> Optional[PerformanceBaseline]:
        return self.baselines.get(endpoint)

    def has_baseline(self, endpoint: str) -> bool:
        return endpoint in self.baselines


class PerformanceAnalyzer:
    def __init__(self):
        self.detector = AnomalyDetector()
        self.alerts: List[PerformanceAlert] = []

    def analyze_metrics(self, metrics: List[PerformanceMetrics], baselines: Dict[str, PerformanceBaseline]) -> AnomalyReport:
        for baseline in baselines.values():
            self.detector.add_baseline(baseline)

        for metric in metrics:
            self.detector.record_metric(metric)

        anomalies = self.detector.detect_anomalies()

        report = AnomalyReport(
            report_id=str(uuid.uuid4())[:8],
            total_metrics=len(metrics),
        )

        for anomaly in anomalies:
            report.add_anomaly(anomaly)
            alert = PerformanceAlert(
                alert_id=str(uuid.uuid4())[:8],
                anomaly=anomaly,
            )
            self.alerts.append(alert)
            report.add_alert(alert)

        self._generate_recommendations(report)
        return report

    def _generate_recommendations(self, report: AnomalyReport) -> None:
        if report.regressions_detected > 0:
            report.recommendations.append(
                f"Performance regression detected on {report.regressions_detected} endpoint(s). Review recent code changes."
            )

        if report.critical_anomalies > 0:
            report.recommendations.append(
                "Critical anomalies detected. Consider rollback or immediate investigation."
            )

        if len(report.endpoints_affected) > 3:
            report.recommendations.append(
                f"{len(report.endpoints_affected)} endpoints affected. Check for infrastructure issues."
            )

        summary_parts = [
            f"Analyzed {report.total_metrics} metrics",
            f"Detected {report.anomaly_count()} anomalies",
            f"{report.critical_anomalies} critical",
            f"{report.regressions_detected} regressions",
        ]
        report.summary = ", ".join(summary_parts)

    def build_baseline_from_metrics(self, endpoint: str, metrics: List[PerformanceMetrics]) -> PerformanceBaseline:
        if not metrics:
            raise ValidationError("PerformanceAnalyzer", "build_baseline_from_metrics", "No metrics provided")

        response_times = [m.response_time_ms for m in metrics if m.endpoint == endpoint and not m.error]
        error_count = sum(1 for m in metrics if m.endpoint == endpoint and m.error)
        timeout_count = sum(1 for m in metrics if m.endpoint == endpoint and m.timeout)

        if not response_times:
            raise ValidationError("PerformanceAnalyzer", "build_baseline_from_metrics", f"No valid metrics for {endpoint}")

        response_times.sort()
        avg = mean(response_times)
        p95_idx = int(len(response_times) * 0.95)
        p99_idx = int(len(response_times) * 0.99)

        return PerformanceBaseline(
            endpoint=endpoint,
            avg_response_time_ms=avg,
            p95_response_time_ms=response_times[p95_idx],
            p99_response_time_ms=response_times[min(p99_idx, len(response_times) - 1)],
            error_rate=(error_count / len(metrics)) * 100 if metrics else 0.0,
            timeout_rate=(timeout_count / len(metrics)) * 100 if metrics else 0.0,
            sample_count=len(response_times),
        )

    def track_trend(self, endpoint: str, metrics: List[PerformanceMetrics]) -> Dict[str, float]:
        if not metrics:
            return {}

        endpoint_metrics = [m for m in metrics if m.endpoint == endpoint]
        if not endpoint_metrics:
            return {}

        response_times = [m.response_time_ms for m in endpoint_metrics]

        return {
            "current_avg": mean(response_times),
            "current_p95": sorted(response_times)[int(len(response_times) * 0.95)],
            "current_p99": sorted(response_times)[int(len(response_times) * 0.99)],
            "min_response_time": min(response_times),
            "max_response_time": max(response_times),
            "error_count": sum(1 for m in endpoint_metrics if m.error),
            "timeout_count": sum(1 for m in endpoint_metrics if m.timeout),
            "total_count": len(endpoint_metrics),
        }

    def get_unacknowledged_alerts(self) -> List[PerformanceAlert]:
        return [a for a in self.alerts if not a.acknowledged]

    def acknowledge_alert(self, alert_id: str, by: str = "system", action: str = "", notes: str = "") -> None:
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledge(by=by, action=action, notes=notes)
                break

    def get_critical_alerts(self) -> List[PerformanceAlert]:
        return [a for a in self.alerts if a.anomaly.severity == AlertSeverity.CRITICAL and not a.acknowledged]

import pytest
from datetime import datetime, timedelta

from prism.anomaly_detector.models import (
    Anomaly,
    AnomalyReport,
    AnomalyType,
    AlertSeverity,
    PerformanceAlert,
    PerformanceBaseline,
    PerformanceMetrics,
)
from prism.anomaly_detector.detector import AnomalyDetector, PerformanceAnalyzer


class TestAnomalyType:
    def test_anomaly_type_values(self):
        assert AnomalyType.PERFORMANCE_REGRESSION.value == "performance_regression"
        assert AnomalyType.ERROR_RATE_SPIKE.value == "error_rate_spike"
        assert AnomalyType.RESPONSE_TIME_OUTLIER.value == "response_time_outlier"


class TestAlertSeverity:
    def test_severity_values(self):
        assert AlertSeverity.INFO.value == "info"
        assert AlertSeverity.WARNING.value == "warning"
        assert AlertSeverity.CRITICAL.value == "critical"


class TestPerformanceMetrics:
    def test_metrics_creation(self):
        metric = PerformanceMetrics(
            endpoint="/api/users",
            response_time_ms=150.0,
            status_code=200,
        )
        assert metric.endpoint == "/api/users"
        assert metric.response_time_ms == 150.0
        assert not metric.error

    def test_metrics_with_error(self):
        metric = PerformanceMetrics(
            endpoint="/api/test",
            response_time_ms=5000.0,
            status_code=500,
            error=True,
        )
        assert metric.error
        assert metric.status_code == 500

    def test_metrics_with_timeout(self):
        metric = PerformanceMetrics(
            endpoint="/api/long",
            response_time_ms=30000.0,
            status_code=408,
            timeout=True,
        )
        assert metric.timeout


class TestPerformanceBaseline:
    def test_baseline_creation(self):
        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        assert baseline.endpoint == "/api/users"
        assert baseline.avg_response_time_ms == 100.0

    def test_is_outlier(self):
        baseline = PerformanceBaseline(
            endpoint="/api/test",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        assert not baseline.is_outlier(300.0)
        assert baseline.is_outlier(500.0)

    def test_is_regression(self):
        baseline = PerformanceBaseline(
            endpoint="/api/test",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        assert not baseline.is_regression(110.0, threshold_percent=20.0)
        assert baseline.is_regression(130.0, threshold_percent=20.0)


class TestAnomaly:
    def test_anomaly_creation(self):
        anomaly = Anomaly(
            anomaly_type=AnomalyType.RESPONSE_TIME_OUTLIER,
            endpoint="/api/users",
            severity=AlertSeverity.WARNING,
            value=500.0,
            baseline_value=200.0,
        )
        assert anomaly.anomaly_type == AnomalyType.RESPONSE_TIME_OUTLIER
        assert anomaly.endpoint == "/api/users"

    def test_anomaly_string_representation(self):
        anomaly = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        assert "CRITICAL" in str(anomaly)
        assert "performance_regression" in str(anomaly)


class TestPerformanceAlert:
    def test_alert_creation(self):
        anomaly = Anomaly(
            anomaly_type=AnomalyType.ERROR_RATE_SPIKE,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        alert = PerformanceAlert(alert_id="alert_001", anomaly=anomaly)
        assert alert.alert_id == "alert_001"
        assert not alert.acknowledged

    def test_acknowledge_alert(self):
        anomaly = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        alert = PerformanceAlert(alert_id="alert_001", anomaly=anomaly)
        alert.acknowledge(by="user1", action="rollback", notes="Rolled back version 1.2.3")

        assert alert.acknowledged
        assert alert.acknowledged_by == "user1"
        assert alert.action_taken == "rollback"


class TestAnomalyReport:
    def test_report_creation(self):
        report = AnomalyReport(report_id="rep_001")
        assert report.report_id == "rep_001"
        assert report.anomaly_count() == 0

    def test_add_anomaly(self):
        report = AnomalyReport(report_id="rep_001")
        anomaly = Anomaly(
            anomaly_type=AnomalyType.RESPONSE_TIME_OUTLIER,
            endpoint="/api/users",
            severity=AlertSeverity.WARNING,
        )
        report.add_anomaly(anomaly)

        assert report.anomaly_count() == 1
        assert "/api/users" in report.endpoints_affected

    def test_add_critical_anomaly(self):
        report = AnomalyReport(report_id="rep_001")
        anomaly = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/users",
            severity=AlertSeverity.CRITICAL,
        )
        report.add_anomaly(anomaly)

        assert report.critical_anomalies == 1

    def test_add_alert(self):
        report = AnomalyReport(report_id="rep_001")
        anomaly = Anomaly(
            anomaly_type=AnomalyType.ERROR_RATE_SPIKE,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        alert = PerformanceAlert(alert_id="alert_001", anomaly=anomaly)
        report.add_alert(alert)

        assert report.alert_count() == 1

    def test_unacknowledged_alerts(self):
        report = AnomalyReport(report_id="rep_001")
        anomaly = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        alert1 = PerformanceAlert(alert_id="alert_001", anomaly=anomaly)
        alert2 = PerformanceAlert(alert_id="alert_002", anomaly=anomaly)
        alert2.acknowledge()

        report.add_alert(alert1)
        report.add_alert(alert2)

        unack = report.unacknowledged_alerts()
        assert len(unack) == 1
        assert unack[0].alert_id == "alert_001"


class TestAnomalyDetector:
    def test_detector_creation(self):
        detector = AnomalyDetector()
        assert detector is not None

    def test_add_baseline(self):
        detector = AnomalyDetector()
        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        detector.add_baseline(baseline)

        assert detector.has_baseline("/api/users")
        assert detector.get_baseline("/api/users") == baseline

    def test_record_metric(self):
        detector = AnomalyDetector()
        metric = PerformanceMetrics(
            endpoint="/api/users",
            response_time_ms=120.0,
            status_code=200,
        )
        detector.record_metric(metric)

        assert len(detector.metrics_history) == 1

    def test_detect_outlier(self):
        detector = AnomalyDetector()
        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        detector.add_baseline(baseline)

        metric = PerformanceMetrics(
            endpoint="/api/users",
            response_time_ms=500.0,
            status_code=200,
        )
        detector.record_metric(metric)

        anomalies = detector.detect_anomalies()
        assert any(a.anomaly_type == AnomalyType.RESPONSE_TIME_OUTLIER for a in anomalies)

    def test_detect_regression(self):
        detector = AnomalyDetector(response_time_threshold_percent=20.0)
        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )
        detector.add_baseline(baseline)

        metric = PerformanceMetrics(
            endpoint="/api/users",
            response_time_ms=130.0,
            status_code=200,
        )
        detector.record_metric(metric)

        anomalies = detector.detect_anomalies()
        assert any(a.anomaly_type == AnomalyType.PERFORMANCE_REGRESSION for a in anomalies)

    def test_detect_error_spike(self):
        detector = AnomalyDetector()
        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
            error_rate=0.0,
        )
        detector.add_baseline(baseline)

        metric = PerformanceMetrics(
            endpoint="/api/users",
            response_time_ms=1000.0,
            status_code=500,
            error=True,
        )
        detector.record_metric(metric)

        anomalies = detector.detect_anomalies()
        assert any(a.anomaly_type == AnomalyType.ERROR_RATE_SPIKE for a in anomalies)


class TestPerformanceAnalyzer:
    def test_analyzer_creation(self):
        analyzer = PerformanceAnalyzer()
        assert analyzer is not None

    def test_build_baseline_from_metrics(self):
        analyzer = PerformanceAnalyzer()
        metrics = [
            PerformanceMetrics(endpoint="/api/users", response_time_ms=100.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=110.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=120.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=200.0, status_code=200),
        ]

        baseline = analyzer.build_baseline_from_metrics("/api/users", metrics)
        assert baseline.endpoint == "/api/users"
        assert baseline.sample_count == 4

    def test_track_trend(self):
        analyzer = PerformanceAnalyzer()
        metrics = [
            PerformanceMetrics(endpoint="/api/users", response_time_ms=100.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=110.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=120.0, status_code=200),
        ]

        trend = analyzer.track_trend("/api/users", metrics)
        assert "current_avg" in trend
        assert "current_p95" in trend
        assert "total_count" in trend
        assert trend["total_count"] == 3

    def test_analyze_metrics(self):
        analyzer = PerformanceAnalyzer()

        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
        )

        metrics = [
            PerformanceMetrics(endpoint="/api/users", response_time_ms=100.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=500.0, status_code=200),
        ]

        report = analyzer.analyze_metrics(metrics, {"/api/users": baseline})
        assert report.total_metrics == 2
        assert report.anomaly_count() > 0

    def test_acknowledge_alert(self):
        analyzer = PerformanceAnalyzer()

        anomaly = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/test",
            severity=AlertSeverity.CRITICAL,
        )
        alert = PerformanceAlert(alert_id="alert_001", anomaly=anomaly)
        analyzer.alerts.append(alert)

        analyzer.acknowledge_alert("alert_001", by="user1", action="fix")

        assert alert.acknowledged
        assert alert.acknowledged_by == "user1"

    def test_get_critical_alerts(self):
        analyzer = PerformanceAnalyzer()

        anomaly1 = Anomaly(
            anomaly_type=AnomalyType.PERFORMANCE_REGRESSION,
            endpoint="/api/test1",
            severity=AlertSeverity.CRITICAL,
        )
        anomaly2 = Anomaly(
            anomaly_type=AnomalyType.RESPONSE_TIME_OUTLIER,
            endpoint="/api/test2",
            severity=AlertSeverity.WARNING,
        )

        alert1 = PerformanceAlert(alert_id="alert_001", anomaly=anomaly1)
        alert2 = PerformanceAlert(alert_id="alert_002", anomaly=anomaly2)

        analyzer.alerts.append(alert1)
        analyzer.alerts.append(alert2)

        critical = analyzer.get_critical_alerts()
        assert len(critical) == 1
        assert critical[0].alert_id == "alert_001"


class TestComplexScenarios:
    def test_full_analysis_workflow(self):
        analyzer = PerformanceAnalyzer()

        baseline = PerformanceBaseline(
            endpoint="/api/users",
            avg_response_time_ms=100.0,
            p95_response_time_ms=150.0,
            p99_response_time_ms=200.0,
            error_rate=0.0,
        )

        metrics = [
            PerformanceMetrics(endpoint="/api/users", response_time_ms=100.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=105.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=110.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=500.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=600.0, status_code=500, error=True),
        ]

        report = analyzer.analyze_metrics(metrics, {"/api/users": baseline})

        assert report.total_metrics == 5
        assert report.anomaly_count() > 0
        assert len(report.recommendations) > 0

    def test_multiple_endpoints_analysis(self):
        analyzer = PerformanceAnalyzer()

        baselines = {
            "/api/users": PerformanceBaseline(
                endpoint="/api/users",
                avg_response_time_ms=100.0,
                p95_response_time_ms=150.0,
                p99_response_time_ms=200.0,
            ),
            "/api/posts": PerformanceBaseline(
                endpoint="/api/posts",
                avg_response_time_ms=200.0,
                p95_response_time_ms=250.0,
                p99_response_time_ms=300.0,
            ),
        }

        metrics = [
            PerformanceMetrics(endpoint="/api/users", response_time_ms=100.0, status_code=200),
            PerformanceMetrics(endpoint="/api/users", response_time_ms=500.0, status_code=200),
            PerformanceMetrics(endpoint="/api/posts", response_time_ms=200.0, status_code=200),
            PerformanceMetrics(endpoint="/api/posts", response_time_ms=600.0, status_code=200),
        ]

        report = analyzer.analyze_metrics(metrics, baselines)

        assert len(report.endpoints_affected) >= 1
        assert report.anomaly_count() >= 2

"""测试告警存储"""
import os
import pytest
import tempfile
import sqlite3
from src.alert_store import AlertStore, ThresholdAlertEngine
from src.models import AlertRecord, MetricPoint


class TestAlertStore:
    """测试 AlertStore 类"""

    def setup_method(self):
        """每个测试前创建临时数据库"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.store = AlertStore(db_path=self.db_path)

    def teardown_method(self):
        """每个测试后清理"""
        try:
            os.unlink(self.db_path)
        except FileNotFoundError:
            pass

    def test_init_db(self):
        """测试数据库初始化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='alerts'")
        result = cursor.fetchone()
        conn.close()
        assert result is not None

    def test_save_alert(self):
        """测试保存单条告警"""
        alert = AlertRecord(
            date="2026-01",
            disease_code="AMI",
            metric_name="avg_length_of_stay",
            alert_type="WE-Rule-1",
            message="数据点超出控制限",
            severity="critical"
        )
        row_id = self.store.save_alert(alert)
        assert row_id > 0

    def test_save_alerts_batch(self):
        """测试批量保存告警"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "AMI", "avg_length_of_stay", "WE-Rule-2", "告警2", "warning"),
            AlertRecord("2026-03", "CHF", "avg_cost", "WE-Rule-1", "告警3", "critical"),
        ]
        count = self.store.save_alerts(alerts)
        assert count == 3

    def test_get_alerts_no_filter(self):
        """测试无过滤条件查询"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "AMI", "avg_length_of_stay", "WE-Rule-2", "告警2", "warning"),
        ]
        self.store.save_alerts(alerts)

        result = self.store.get_alerts()
        assert len(result) == 2

    def test_get_alerts_filter_disease(self):
        """测试按病种过滤"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "CHF", "avg_cost", "WE-Rule-1", "告警2", "critical"),
        ]
        self.store.save_alerts(alerts)

        result = self.store.get_alerts(disease_code="AMI")
        assert len(result) == 1
        assert result[0].disease_code == "AMI"

    def test_get_alerts_filter_severity(self):
        """测试按严重程度过滤"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "AMI", "avg_length_of_stay", "WE-Rule-2", "告警2", "warning"),
            AlertRecord("2026-03", "CHF", "avg_cost", "WE-Rule-1", "告警3", "critical"),
        ]
        self.store.save_alerts(alerts)

        result = self.store.get_alerts(severity="critical")
        assert len(result) == 2
        assert all(a.severity == "critical" for a in result)

    def test_get_alerts_filter_date_range(self):
        """测试按日期范围过滤"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-03", "AMI", "avg_length_of_stay", "WE-Rule-2", "告警2", "warning"),
            AlertRecord("2026-05", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警3", "critical"),
        ]
        self.store.save_alerts(alerts)

        result = self.store.get_alerts(start_date="2026-02", end_date="2026-04")
        assert len(result) == 1
        assert result[0].date == "2026-03"

    def test_get_alerts_pagination(self):
        """测试分页查询"""
        alerts = [
            AlertRecord(f"2026-{i:02d}", "AMI", "avg_length_of_stay", "WE-Rule-1", f"告警{i}", "critical")
            for i in range(1, 11)
        ]
        self.store.save_alerts(alerts)

        page1 = self.store.get_alerts(limit=5, offset=0)
        page2 = self.store.get_alerts(limit=5, offset=5)

        assert len(page1) == 5
        assert len(page2) == 5

    def test_get_total_count(self):
        """测试获取总数"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "CHF", "avg_cost", "WE-Rule-1", "告警2", "warning"),
        ]
        self.store.save_alerts(alerts)

        total = self.store.get_total_count()
        assert total == 2

        ami_count = self.store.get_total_count(disease_code="AMI")
        assert ami_count == 1

    def test_get_alert_summary(self):
        """测试告警汇总"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
            AlertRecord("2026-02", "AMI", "avg_length_of_stay", "WE-Rule-2", "告警2", "warning"),
            AlertRecord("2026-03", "AMI", "avg_length_of_stay", "WE-Rule-3", "告警3", "info"),
            AlertRecord("2026-04", "CHF", "avg_cost", "WE-Rule-1", "告警4", "critical"),
        ]
        self.store.save_alerts(alerts)

        summary = self.store.get_alert_summary()

        assert "AMI|avg_length_of_stay" in summary
        assert summary["AMI|avg_length_of_stay"]["critical"] == 1
        assert summary["AMI|avg_length_of_stay"]["warning"] == 1
        assert summary["AMI|avg_length_of_stay"]["info"] == 1
        assert summary["CHF|avg_cost"]["critical"] == 1

    def test_export_to_csv(self):
        """测试导出CSV"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
        ]
        self.store.save_alerts(alerts)

        csv_path = tempfile.mktemp(suffix='.csv')
        try:
            count = self.store.export_to_csv(alerts, csv_path)
            assert count == 1

            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                content = f.read()
                assert "日期" in content
                assert "病种代码" in content
                assert "AMI" in content
        finally:
            os.unlink(csv_path)

    def test_clear_all(self):
        """测试清空所有告警"""
        alerts = [
            AlertRecord("2026-01", "AMI", "avg_length_of_stay", "WE-Rule-1", "告警1", "critical"),
        ]
        self.store.save_alerts(alerts)
        assert self.store.get_total_count() == 1

        self.store.clear_all()
        assert self.store.get_total_count() == 0


class TestThresholdAlertEngine:
    """测试阈值告警引擎"""

    def test_default_thresholds(self):
        """测试默认阈值"""
        engine = ThresholdAlertEngine()
        critical, warning = engine.get_threshold("ANY", "ANY")
        assert critical == 10.0
        assert warning == 8.0

    def test_check_threshold_critical(self):
        """测试超过关键阈值"""
        engine = ThresholdAlertEngine()
        alerts = engine.check_threshold("AMI", "avg_length_of_stay", 15.0)
        assert len(alerts) == 1
        assert alerts[0].severity == "critical"
        assert alerts[0].alert_type == "Threshold-Critical"

    def test_check_threshold_warning(self):
        """测试超过警告阈值"""
        engine = ThresholdAlertEngine()
        alerts = engine.check_threshold("AMI", "avg_length_of_stay", 9.0)
        assert len(alerts) == 1
        assert alerts[0].severity == "warning"
        assert alerts[0].alert_type == "Threshold-Warning"

    def test_check_threshold_normal(self):
        """测试正常值"""
        engine = ThresholdAlertEngine()
        alerts = engine.check_threshold("AMI", "avg_length_of_stay", 5.0)
        assert len(alerts) == 0

    def test_check_threshold_series(self):
        """测试时间序列阈值检查"""
        engine = ThresholdAlertEngine()
        data_points = [
            MetricPoint("2026-01", 5.0),
            MetricPoint("2026-02", 9.5),  # 触发 warning
            MetricPoint("2026-03", 15.0),  # 触发 critical
        ]
        alerts = engine.check_threshold_series("AMI", "avg_length_of_stay", data_points)
        assert len(alerts) == 2
        assert any(a.severity == "warning" for a in alerts)
        assert any(a.severity == "critical" for a in alerts)

    def test_custom_thresholds_from_config(self):
        """测试从配置加载自定义阈值"""
        yaml_content = """
defaults:
  critical_threshold: 20.0
  warning_threshold: 15.0

disease_thresholds:
  AMI:
    avg_length_of_stay:
      critical: 12.0
      warning: 10.0

metric_thresholds:
  mortality_rate:
    critical: 0.15
    warning: 0.10
"""
        config_path = tempfile.mktemp(suffix='.yaml')
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)

            engine = ThresholdAlertEngine(config_path=config_path)

            # 测试病种特定阈值
            critical, warning = engine.get_threshold("AMI", "avg_length_of_stay")
            assert critical == 12.0
            assert warning == 10.0

            # 测试指标阈值
            critical, warning = engine.get_threshold("XXX", "mortality_rate")
            assert critical == 0.15
            assert warning == 0.10

            # 测试默认阈值
            critical, warning = engine.get_threshold("YYY", "unknown_metric")
            assert critical == 20.0
            assert warning == 15.0
        finally:
            os.unlink(config_path)

    def test_disable_custom_threshold(self):
        """测试禁用自定义阈值"""
        yaml_content = """
defaults:
  critical_threshold: 20.0

alert_rules:
  enable_custom_threshold: false
"""
        config_path = tempfile.mktemp(suffix='.yaml')
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)

            engine = ThresholdAlertEngine(config_path=config_path)
            alerts = engine.check_threshold("AMI", "avg_length_of_stay", 100.0)
            assert len(alerts) == 0
        finally:
            os.unlink(config_path)

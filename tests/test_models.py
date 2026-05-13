"""测试数据模型"""
import pytest
from src.models import MetricPoint, DiseaseMetricSeries, AlertRecord, SPCResult


class TestMetricPoint:
    """测试 MetricPoint 数据类"""

    def test_create_metric_point(self):
        """测试创建数据点"""
        point = MetricPoint(date="2026-01", value=10.5)
        assert point.date == "2026-01"
        assert point.value == 10.5

    def test_metric_point_with_decimal(self):
        """测试小数数值"""
        point = MetricPoint(date="2026-03", value=3.14159)
        assert point.value == pytest.approx(3.14159)

    def test_metric_point_zero_value(self):
        """测试零值"""
        point = MetricPoint(date="2026-02", value=0.0)
        assert point.value == 0.0


class TestDiseaseMetricSeries:
    """测试 DiseaseMetricSeries 数据类"""

    def test_create_series(self):
        """测试创建病种指标序列"""
        series = DiseaseMetricSeries(
            disease_code="AMI",
            disease_name="急性心肌梗死",
            metric_name="avg_length_of_stay"
        )
        assert series.disease_code == "AMI"
        assert series.disease_name == "急性心肌梗死"
        assert series.metric_name == "avg_length_of_stay"
        assert len(series.data_points) == 0

    def test_add_point(self):
        """测试添加数据点"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        series.add_point("2026-01", 10.5)
        series.add_point("2026-02", 11.2)

        assert len(series.data_points) == 2
        assert series.data_points[0].date == "2026-01"
        assert series.data_points[0].value == 10.5
        assert series.data_points[1].date == "2026-02"
        assert series.data_points[1].value == 11.2

    def test_get_values(self):
        """测试获取所有值"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        series.add_point("2026-01", 10.0)
        series.add_point("2026-02", 11.0)
        series.add_point("2026-03", 12.0)

        values = series.get_values()
        assert values == [10.0, 11.0, 12.0]

    def test_get_dates(self):
        """测试获取所有日期"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        series.add_point("2026-01", 10.0)
        series.add_point("2026-02", 11.0)

        dates = series.get_dates()
        assert dates == ["2026-01", "2026-02"]

    def test_has_custom_baseline_false(self):
        """测试无自定义基线"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        assert series.has_custom_baseline() is False

    def test_has_custom_baseline_true(self):
        """测试有自定义基线"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        series.custom_baseline = {"ucl": 15.0, "lcl": 5.0, "cl": 10.0}
        assert series.has_custom_baseline() is True

    def test_get_custom_baseline(self):
        """测试获取自定义基线"""
        series = DiseaseMetricSeries(disease_code="AMI", disease_name="", metric_name="")
        baseline = {"ucl": 15.0, "lcl": 5.0, "cl": 10.0}
        series.custom_baseline = baseline

        result = series.get_custom_baseline()
        assert result == baseline


class TestAlertRecord:
    """测试 AlertRecord 数据类"""

    def test_create_alert_record(self):
        """测试创建告警记录"""
        alert = AlertRecord(
            date="2026-01",
            disease_code="AMI",
            metric_name="avg_length_of_stay",
            alert_type="WE-Rule-1",
            message="数据点超出控制限",
            severity="critical"
        )
        assert alert.date == "2026-01"
        assert alert.disease_code == "AMI"
        assert alert.metric_name == "avg_length_of_stay"
        assert alert.alert_type == "WE-Rule-1"
        assert alert.severity == "critical"

    def test_alert_record_default_severity(self):
        """测试默认严重程度"""
        alert = AlertRecord(
            date="2026-01",
            disease_code="AMI",
            metric_name="avg_length_of_stay",
            alert_type="WE-Rule-2",
            message="连续9点在中心线同一侧"
        )
        assert alert.severity == "info"


class TestSPCResult:
    """测试 SPCResult 数据类"""

    def test_create_spc_result(self):
        """测试创建SPC结果"""
        result = SPCResult(
            xbar=10.0,
            rbar=3.0,
            ucl=10.669,
            lcl=9.331,
            cl=10.0,
            n=5
        )
        assert result.xbar == 10.0
        assert result.rbar == 3.0
        assert result.ucl == 10.669
        assert result.lcl == 9.331
        assert result.cl == 10.0
        assert result.n == 5

    def test_spc_result_to_dict(self):
        """测试转换为字典"""
        result = SPCResult(
            xbar=10.123456,
            rbar=3.123456,
            ucl=10.669,
            lcl=9.331,
            cl=10.123,
            n=5,
            metric_name="avg_length_of_stay"
        )
        d = result.to_dict()
        assert d["xbar"] == 10.1235  # 四舍五入到4位
        assert d["rbar"] == 3.1235
        assert d["metric_name"] == "avg_length_of_stay"
        assert d["n"] == 5

    def test_spc_result_custom_baseline(self):
        """测试自定义基线标志"""
        result = SPCResult(
            xbar=10.0, rbar=3.0, ucl=15.0, lcl=5.0, cl=10.0, n=5,
            use_custom_baseline=True
        )
        assert result.use_custom_baseline is True

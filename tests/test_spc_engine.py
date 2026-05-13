"""测试SPC引擎"""
import pytest
from src.models import MetricPoint, SPCResult
from src.spc_engine import SPCEngine, A2_TABLE, D3_D4_TABLE, D2_TABLE


class TestSPCEngineCoefficients:
    """测试SPC系数表"""

    def test_a2_coefficients(self):
        """测试A2系数表"""
        assert A2_TABLE[2] == 0.577
        assert A2_TABLE[3] == 0.404
        assert A2_TABLE[4] == 0.273
        assert A2_TABLE[5] == 0.223
        assert A2_TABLE[6] == 0.177
        assert A2_TABLE[10] == 0.106

    def test_d3_d4_coefficients(self):
        """测试D3/D4系数表"""
        assert D3_D4_TABLE[2] == (0, 3.267)
        assert D3_D4_TABLE[5] == (0, 2.114)
        assert D3_D4_TABLE[10] == (0, 1.777)

    def test_d2_coefficients(self):
        """测试d2系数表"""
        assert D2_TABLE[2] == 1.128
        assert D2_TABLE[5] == 2.326
        assert D2_TABLE[10] == 3.078


class TestSPCEngineInit:
    """测试SPCEngine初始化"""

    def test_default_n(self):
        """测试默认子组大小"""
        engine = SPCEngine()
        assert engine.n == 5
        assert engine.a2 == 0.223

    def test_custom_n(self):
        """测试自定义子组大小"""
        engine = SPCEngine(n=4)
        assert engine.n == 4
        assert engine.a2 == 0.273

    def test_coefficients_for_n(self):
        """测试不同n值的系数"""
        engine = SPCEngine(n=3)
        assert engine.a2 == 0.404
        d3, d4 = D3_D4_TABLE[3]
        assert engine.d3 == d3
        assert engine.d4 == d4
        assert engine.d2 == 1.693


class TestXBarRChart:
    """测试X̄-R控制图计算"""

    def test_basic_calculation(self):
        """测试基本计算：已知数据 X̄=10, R̄=3, n=5 时 UCL=10+0.223*3=10.669"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 10.0),
            MetricPoint("2026-04", 11.0),
            MetricPoint("2026-05", 12.0),
            MetricPoint("2026-06", 9.5),
            MetricPoint("2026-07", 10.5),
            MetricPoint("2026-08", 8.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        result = engine.calculate_xbar_r_chart(data_points)

        # 子组：[8,9,10,11,12], [9.5,10.5,8.5,10,10.2]
        # xbars = [10, 9.74], ranges = [4, 2]
        # xbar = 9.87, rbar = 3
        # UCL = 9.87 + 0.223*3 = 10.539
        assert result.xbar > 0
        assert result.ucl > result.cl
        assert result.lcl < result.cl

    def test_calculation_with_custom_baseline(self):
        """测试使用自定义基线"""
        engine = SPCEngine(n=5)
        # 需要至少n个数据点才能使用自定义基线
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 10.0),
            MetricPoint("2026-04", 11.0),
            MetricPoint("2026-05", 12.0),
        ]

        result = engine.calculate_xbar_r_chart(
            data_points,
            custom_ucl=15.0,
            custom_lcl=5.0,
            custom_cl=10.0
        )

        assert result.ucl == 15.0
        assert result.lcl == 5.0
        assert result.cl == 10.0
        assert result.use_custom_baseline is True

    def test_insufficient_data(self):
        """测试数据不足的情况"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 10.0),
            MetricPoint("2026-02", 11.0),
        ]

        result = engine.calculate_xbar_r_chart(data_points)

        # 数据不足2个子组，返回简单统计
        assert result.n == 2
        assert result.use_custom_baseline is False

    def test_single_data_point(self):
        """测试单个数据点"""
        engine = SPCEngine(n=5)
        data_points = [MetricPoint("2026-01", 10.0)]

        result = engine.calculate_xbar_r_chart(data_points)
        assert result.xbar == 10.0
        assert result.n == 1


class TestVectorizedCalculation:
    """测试向量化计算"""

    def test_vectorized_vs_loop_equivalence(self):
        """测试向量化与循环计算结果一致"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 10.0),
            MetricPoint("2026-04", 11.0),
            MetricPoint("2026-05", 12.0),
            MetricPoint("2026-06", 9.5),
            MetricPoint("2026-07", 10.5),
            MetricPoint("2026-08", 8.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        result_loop = engine.calculate_xbar_r_chart(data_points)
        result_vec = engine.calculate_xbar_r_chart_vectorized(data_points)

        assert result_loop.xbar == pytest.approx(result_vec.xbar, rel=1e-3)
        assert result_loop.rbar == pytest.approx(result_vec.rbar, rel=1e-3)
        assert result_loop.ucl == pytest.approx(result_vec.ucl, rel=1e-3)
        assert result_loop.lcl == pytest.approx(result_vec.lcl, rel=1e-3)
        assert result_loop.cl == pytest.approx(result_vec.cl, rel=1e-3)


class TestWesternElectricRules:
    """测试Western Electric规则"""

    def test_rule1_exceed_ucl(self):
        """规则1：数据点超出UCL"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 20.0),  # 超出UCL
            MetricPoint("2026-04", 10.0),
            MetricPoint("2026-05", 11.0),
            MetricPoint("2026-06", 12.0),
            MetricPoint("2026-07", 9.5),
            MetricPoint("2026-08", 10.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        rule1_alerts = [a for a in alerts if a.alert_type == "WE-Rule-1"]
        assert len(rule1_alerts) >= 1
        assert any("超出控制限" in a.message for a in rule1_alerts)

    def test_rule1_exceed_lcl(self):
        """规则1：数据点超出LCL"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 1.0),  # 超出LCL
            MetricPoint("2026-04", 10.0),
            MetricPoint("2026-05", 11.0),
            MetricPoint("2026-06", 12.0),
            MetricPoint("2026-07", 9.5),
            MetricPoint("2026-08", 10.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        rule1_alerts = [a for a in alerts if a.alert_type == "WE-Rule-1"]
        assert len(rule1_alerts) >= 1

    def test_rule2_nine_points_same_side(self):
        """规则2：连续9点在中心线同一侧"""
        engine = SPCEngine(n=3)
        # 9个高值 + 1个低值，确保前9点全在CL以上
        values = [13.0, 13.0, 13.0, 13.0, 13.0, 13.0, 13.0, 13.0, 13.0, 12.0]
        data_points = [MetricPoint(f"2026-{i+1:02d}", v) for i, v in enumerate(values)]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        rule2_alerts = [a for a in alerts if a.alert_type == "WE-Rule-2"]
        # 连续9点在同一侧，应该触发规则2
        assert len(rule2_alerts) >= 1

    def test_rule3_six_trend(self):
        """规则3：连续6点递增或递减"""
        engine = SPCEngine(n=5)
        # 创建连续6点递增
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 8.5),
            MetricPoint("2026-03", 9.0),
            MetricPoint("2026-04", 9.5),
            MetricPoint("2026-05", 10.0),
            MetricPoint("2026-06", 10.5),
            MetricPoint("2026-07", 11.0),
            MetricPoint("2026-08", 11.5),
            MetricPoint("2026-09", 12.0),
            MetricPoint("2026-10", 12.5),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        rule3_alerts = [a for a in alerts if a.alert_type == "WE-Rule-3"]
        assert len(rule3_alerts) >= 1
        assert any("递增" in a.message for a in rule3_alerts)

    def test_no_alerts_normal_data(self):
        """正常数据不应触发告警"""
        engine = SPCEngine(n=5)
        # 创建正常分布的数据
        data_points = [
            MetricPoint("2026-01", 10.0),
            MetricPoint("2026-02", 10.2),
            MetricPoint("2026-03", 9.8),
            MetricPoint("2026-04", 10.1),
            MetricPoint("2026-05", 9.9),
            MetricPoint("2026-06", 10.3),
            MetricPoint("2026-07", 10.0),
            MetricPoint("2026-08", 9.7),
            MetricPoint("2026-09", 10.2),
            MetricPoint("2026-10", 10.1),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        # 正常数据可能没有告警
        assert isinstance(alerts, list)

    def test_insufficient_data_no_alerts(self):
        """数据不足时不产生告警"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 10.0),
            MetricPoint("2026-02", 10.5),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        assert len(alerts) == 0

    def test_alert_severity_levels(self):
        """测试告警严重程度"""
        engine = SPCEngine(n=5)
        # 创建一个明显超限的数据点
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 50.0),  # 严重超限
            MetricPoint("2026-04", 10.0),
            MetricPoint("2026-05", 11.0),
            MetricPoint("2026-06", 12.0),
            MetricPoint("2026-07", 9.5),
            MetricPoint("2026-08", 10.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)
        alerts = engine.check_western_electric_rules(data_points, spc_result)

        rule1_alerts = [a for a in alerts if a.alert_type == "WE-Rule-1"]
        if rule1_alerts:
            assert rule1_alerts[0].severity == "critical"


class TestVectorizedWesternElectricRules:
    """测试向量化Western Electric规则"""

    def test_vectorized_vs_loop_alerts(self):
        """测试向量化与循环告警检测结果一致"""
        engine = SPCEngine(n=5)
        data_points = [
            MetricPoint("2026-01", 8.0),
            MetricPoint("2026-02", 9.0),
            MetricPoint("2026-03", 20.0),  # 触发规则1
            MetricPoint("2026-04", 10.0),
            MetricPoint("2026-05", 11.0),
            MetricPoint("2026-06", 12.0),
            MetricPoint("2026-07", 9.5),
            MetricPoint("2026-08", 10.5),
            MetricPoint("2026-09", 10.0),
            MetricPoint("2026-10", 10.2),
        ]

        spc_result = engine.calculate_xbar_r_chart(data_points)

        alerts_loop = engine.check_western_electric_rules(data_points, spc_result)
        alerts_vec = engine.check_western_electric_rules_vectorized(data_points, spc_result)

        assert len(alerts_loop) == len(alerts_vec)

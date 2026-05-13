"""SPC核心计算引擎 - X̄-R控制图（向量化版本）"""
from typing import List, Tuple, Optional, TYPE_CHECKING
import numpy as np

# TYPE_CHECKING only imports for type hints, not runtime
if TYPE_CHECKING:
    import pandas as pd

from .models import MetricPoint, SPCResult, AlertRecord


# A2 系数表（子组大小 n -> A2）
A2_TABLE = {
    2: 0.577, 3: 0.404, 4: 0.273, 5: 0.223,
    6: 0.177, 7: 0.153, 8: 0.134, 9: 0.119, 10: 0.106
}

# D3/D4 系数表
D3_D4_TABLE = {
    2: (0, 3.267), 3: (0, 2.574), 4: (0, 2.282),
    5: (0, 2.114), 6: (0, 2.004), 7: (0, 1.924),
    8: (0, 1.864), 9: (0, 1.816), 10: (0, 1.777)
}

# d2 表（用于估计标准差）
D2_TABLE = {
    2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326,
    6: 2.534, 7: 2.704, 8: 2.847, 9: 2.970, 10: 3.078
}


class SPCEngine:
    """SPC统计过程控制引擎"""

    def __init__(self, n: int = 5):
        """初始化引擎

        Args:
            n: 子组大小（默认5）
        """
        self.n = n
        self.a2 = A2_TABLE.get(n, 0.223)
        d3_d4 = D3_D4_TABLE.get(n, (0, 2.114))
        self.d3, self.d4 = d3_d4
        self.d2 = D2_TABLE.get(n, 2.326)

    def calculate_xbar_r_chart(
        self,
        data_points: List[MetricPoint],
        custom_ucl: Optional[float] = None,
        custom_lcl: Optional[float] = None,
        custom_cl: Optional[float] = None
    ) -> SPCResult:
        """计算X̄-R控制图参数

        Args:
            data_points: 时间序列数据点列表
            custom_ucl: 自定义上限（可选）
            custom_lcl: 自定义下限（可选）
            custom_cl: 自定义中心线（可选）

        Returns:
            SPCResult: 包含UCL、LCL、CL等参数
        """
        if len(data_points) < self.n:
            # 数据不足，返回基于全部数据的简单统计
            values = [dp.value for dp in data_points]
            xbar = sum(values) / len(values) if values else 0
            return SPCResult(
                xbar=xbar,
                rbar=0,
                ucl=xbar * 1.5,  # 估计
                lcl=xbar * 0.5,  # 估计
                cl=xbar,
                n=len(data_points) if data_points else self.n
            )

        # 如果提供了自定义基线，使用自定义值
        if custom_ucl is not None and custom_lcl is not None and custom_cl is not None:
            values = [dp.value for dp in data_points]
            xbar = sum(values) / len(values) if values else 0
            return SPCResult(
                xbar=xbar,
                rbar=0,
                ucl=custom_ucl,
                lcl=custom_lcl,
                cl=custom_cl,
                n=self.n,
                use_custom_baseline=True
            )

        # 按子组大小分组计算
        values = [dp.value for dp in data_points]
        subgroups = [values[i:i+self.n] for i in range(0, len(values), self.n)]
        if subgroups and len(subgroups[-1]) < self.n:
            # 最后一个子组不完整，合并到前一个
            if len(subgroups) > 1:
                subgroups[-2].extend(subgroups[-1])
                subgroups.pop()

        # 计算每个子组的均值和极差
        xbars = [sum(sg) / len(sg) for sg in subgroups]
        ranges = [max(sg) - min(sg) for sg in subgroups]

        # 计算总体均值和平均极差
        xbar = sum(xbars) / len(xbars) if xbars else 0
        rbar = sum(ranges) / len(ranges) if ranges else 0

        # 计算控制限
        cl = xbar
        ucl = cl + self.a2 * rbar
        lcl = cl - self.a2 * rbar

        return SPCResult(
            xbar=round(xbar, 4),
            rbar=round(rbar, 4),
            ucl=round(ucl, 4),
            lcl=round(lcl, 4),
            cl=round(cl, 4),
            n=self.n
        )

    def calculate_xbar_r_chart_vectorized(
        self,
        data_points: List[MetricPoint],
        custom_ucl: Optional[float] = None,
        custom_lcl: Optional[float] = None,
        custom_cl: Optional[float] = None
    ) -> SPCResult:
        """向量化计算X̄-R控制图参数（使用pandas/numpy）

        Args:
            data_points: 时间序列数据点列表
            custom_ucl: 自定义上限（可选）
            custom_lcl: 自定义下限（可选）
            custom_cl: 自定义中心线（可选）

        Returns:
            SPCResult: 包含UCL、LCL、CL等参数
        """
        if len(data_points) < 1:
            return SPCResult(
                xbar=0, rbar=0, ucl=0, lcl=0, cl=0, n=self.n
            )

        # 使用numpy向量化提取数据
        dates = np.array([dp.date for dp in data_points])
        values = np.array([dp.value for dp in data_points])

        # 如果提供了自定义基线，使用自定义值
        if custom_ucl is not None and custom_lcl is not None and custom_cl is not None:
            xbar = np.mean(values) if len(values) > 0 else 0
            return SPCResult(
                xbar=round(float(xbar), 4),
                rbar=0,
                ucl=round(float(custom_ucl), 4),
                lcl=round(float(custom_lcl), 4),
                cl=round(float(custom_cl), 4),
                n=self.n,
                use_custom_baseline=True
            )

        if len(data_points) < self.n:
            # 数据不足，返回基于全部数据的简单统计
            xbar = np.mean(values) if len(values) > 0 else 0
            return SPCResult(
                xbar=round(float(xbar), 4),
                rbar=0,
                ucl=round(float(xbar * 1.5), 4),
                lcl=round(float(xbar * 0.5), 4),
                cl=round(float(xbar), 4),
                n=len(data_points) if data_points else self.n
            )

        # 向量化子组划分
        n_subgroups = len(values) // self.n
        last_group_size = len(values) % self.n

        if last_group_size > 0:
            # 最后一个不完整子组合并到前一个
            n_subgroups = n_subgroups if n_subgroups > 0 else 1
            actual_n = self.n
        else:
            actual_n = self.n

        # 使用reshape向量化计算子组均值和极差
        valid_len = n_subgroups * actual_n
        values_valid = values[:valid_len]

        # reshape 并计算（向量化）
        subgroups = values_valid.reshape(n_subgroups, actual_n)
        xbars = np.mean(subgroups, axis=1)  # 向量化计算每组均值
        ranges = np.ptp(subgroups, axis=1)  # 向量化计算每组极差（max - min）

        # 总体统计（向量化）
        xbar = np.mean(xbars)
        rbar = np.mean(ranges)

        # 控制限计算（向量化）
        cl = xbar
        ucl = cl + self.a2 * rbar
        lcl = cl - self.a2 * rbar

        return SPCResult(
            xbar=round(float(xbar), 4),
            rbar=round(float(rbar), 4),
            ucl=round(float(ucl), 4),
            lcl=round(float(lcl), 4),
            cl=round(float(cl), 4),
            n=self.n
        )

    def check_western_electric_rules_vectorized(
        self,
        data_points: List[MetricPoint],
        spc_result: SPCResult
    ) -> List[AlertRecord]:
        """向量化检测Western Electric Rules异常模式（使用pandas/numpy）

        Args:
            data_points: 时间序列数据点
            spc_result: SPC计算结果

        Returns:
            List[AlertRecord]: 告警列表
        """
        alerts: List[AlertRecord] = []
        if len(data_points) < 3:
            return alerts

        # 使用numpy向量化提取
        values = np.array([dp.value for dp in data_points])
        dates = [dp.date for dp in data_points]
        n = len(values)

        ucl = spc_result.ucl
        lcl = spc_result.lcl
        cl = spc_result.cl
        metric_name = spc_result.metric_name

        # sigma 区域边界（向量化计算）
        sigma = spc_result.rbar / self.d2 if spc_result.rbar > 0 else (ucl - cl) / 3
        zone_a_upper = cl + 3 * sigma
        zone_a_lower = cl - 3 * sigma
        zone_b_upper = cl + 2 * sigma
        zone_b_lower = cl - 2 * sigma
        zone_c_upper = cl + sigma
        zone_c_lower = cl - sigma

        # 规则1：1个点超出UCL或LCL（向量化）
        out_of_limits = (values > ucl) | (values < lcl)
        out_indices = np.where(out_of_limits)[0]
        for i in out_indices:
            alerts.append(AlertRecord(
                date=dates[i],
                disease_code="",
                metric_name=metric_name,
                alert_type="WE-Rule-1",
                message=f"数据点超出控制限（值={values[i]:.2f}，UCL={ucl:.2f}，LCL={lcl:.2f}）",
                severity="critical"
            ))

        # 规则2：连续9点在中心线同一侧（向量化滑动窗口）
        if n >= 9:
            window_size = 9
            for i in range(n - window_size + 1):
                window = values[i:i+window_size]
                if np.all(window > cl) or np.all(window < cl):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-2",
                        message=f"连续9点在中心线同一侧（{dates[i]}~{dates[i+8]}）",
                        severity="warning"
                    ))

        # 规则3：连续6点递增或递减（向量化）
        if n >= 6:
            diffs = np.diff(values)  # 向量化差分
            for i in range(n - 5):
                window = values[i:i+6]
                window_diffs = np.diff(window)
                if np.all(window_diffs > 0):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-3",
                        message=f"连续6点递增（{dates[i]}~{dates[i+5]}）",
                        severity="warning"
                    ))
                if np.all(window_diffs < 0):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-3",
                        message=f"连续6点递减（{dates[i]}~{dates[i+5]}）",
                        severity="warning"
                    ))

        # 规则4：连续14点交替上下（向量化）
        if n >= 14:
            for i in range(n - 13):
                window = values[i:i+14]
                centered = window - cl
                # 检查是否交替：相邻符号相反
                sign_changes = np.diff(np.sign(centered))
                if np.all(sign_changes != 0):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-4",
                        message=f"连续14点交替上下（{dates[i]}~{dates[i+13]}）",
                        severity="info"
                    ))

        # 规则5：连续2点中有1点在A区外（向量化）
        if n >= 2:
            in_zone_a = (values > zone_a_upper) | (values < zone_a_lower)
            for i in range(n - 1):
                if in_zone_a[i] or in_zone_a[i+1]:
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-5",
                        message=f"连续2点中有1点在A区外（3σ外）",
                        severity="warning"
                    ))

        # 规则6：连续4点中有3点在B区外（向量化）
        if n >= 4:
            in_zone_b = (values > zone_b_upper) | (values < zone_b_lower)
            for i in range(n - 3):
                if np.sum(in_zone_b[i:i+4]) >= 3:
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-6",
                        message=f"连续4点中有3点在B区外（2σ外）",
                        severity="warning"
                    ))

        # 规则7：连续15点在C区内（向量化）
        if n >= 15:
            in_zone_c = (values >= zone_c_lower) & (values <= zone_c_upper)
            for i in range(n - 14):
                if np.all(in_zone_c[i:i+15]):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-7",
                        message=f"连续15点在C区内（1σ内），可能存在过度调整",
                        severity="info"
                    ))

        # 规则8：连续8点在C区外（向量化）
        if n >= 8:
            out_zone_c = (values > zone_c_upper) | (values < zone_c_lower)
            for i in range(n - 7):
                if np.all(out_zone_c[i:i+8]):
                    alerts.append(AlertRecord(
                        date=dates[i],
                        disease_code="",
                        metric_name=metric_name,
                        alert_type="WE-Rule-8",
                        message=f"连续8点在C区外",
                        severity="warning"
                    ))

        return alerts

    def check_western_electric_rules(
        self,
        data_points: List[MetricPoint],
        spc_result: SPCResult
    ) -> List[AlertRecord]:
        """检测Western Electric Rules异常模式

        Args:
            data_points: 时间序列数据点
            spc_result: SPC计算结果

        Returns:
            List[AlertRecord]: 告警列表
        """
        alerts: List[AlertRecord] = []
        if len(data_points) < 3:
            return alerts

        values = [dp.value for dp in data_points]
        dates = [dp.date for dp in data_points]
        ucl = spc_result.ucl
        lcl = spc_result.lcl
        cl = spc_result.cl
        metric_name = spc_result.metric_name

        # 计算 sigma 区域边界（1σ, 2σ, 3σ）
        sigma = spc_result.rbar / self.d2 if spc_result.rbar > 0 else (ucl - cl) / 3
        zone_a_upper = cl + 3 * sigma
        zone_a_lower = cl - 3 * sigma
        zone_b_upper = cl + 2 * sigma
        zone_b_lower = cl - 2 * sigma
        zone_c_upper = cl + sigma
        zone_c_lower = cl - sigma

        # 规则1：1个点超出UCL或LCL
        for i, v in enumerate(values):
            if v > ucl or v < lcl:
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-1",
                    message=f"数据点超出控制限（值={v:.2f}，UCL={ucl:.2f}，LCL={lcl:.2f}）",
                    severity="critical"
                ))

        # 规则2：连续9点在中心线同一侧
        for i in range(len(values) - 8):
            window = values[i:i+9]
            if all(v > cl for v in window) or all(v < cl for v in window):
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-2",
                    message=f"连续9点在中心线同一侧（{dates[i]}~{dates[i+8]}）",
                    severity="warning"
                ))

        # 规则3：连续6点递增或递减
        for i in range(len(values) - 5):
            window = values[i:i+6]
            if all(window[j] < window[j+1] for j in range(5)):
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-3",
                    message=f"连续6点递增（{dates[i]}~{dates[i+5]}）",
                    severity="warning"
                ))
            if all(window[j] > window[j+1] for j in range(5)):
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-3",
                    message=f"连续6点递减（{dates[i]}~{dates[i+5]}）",
                    severity="warning"
                ))

        # 规则4：连续14点交替上下
        for i in range(len(values) - 13):
            window = values[i:i+14]
            alternating = True
            for j in range(13):
                if (window[j] - cl) * (window[j+1] - cl) > 0:
                    alternating = False
                    break
            if alternating:
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-4",
                    message=f"连续14点交替上下（{dates[i]}~{dates[i+13]}）",
                    severity="info"
                ))

        # 规则5：连续2点中有1点在A区外（3σ外）
        for i in range(len(values) - 1):
            v1_in_a = values[i] > zone_a_upper or values[i] < zone_a_lower
            v2_in_a = values[i+1] > zone_a_upper or values[i+1] < zone_a_lower
            if v1_in_a or v2_in_a:
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-5",
                    message=f"连续2点中有1点在A区外（3σ外）",
                    severity="warning"
                ))

        # 规则6：连续4点中有3点在B区外（2σ外）
        for i in range(len(values) - 3):
            window = values[i:i+4]
            in_b_count = sum(
                1 for v in window
                if v > zone_b_upper or v < zone_b_lower
            )
            if in_b_count >= 3:
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-6",
                    message=f"连续4点中有3点在B区外（2σ外）",
                    severity="warning"
                ))

        # 规则7：连续15点在C区内（1σ内）→ 过度调整
        for i in range(len(values) - 14):
            window = values[i:i+15]
            if all(cl - sigma <= v <= cl + sigma for v in window):
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-7",
                    message=f"连续15点在C区内（1σ内），可能存在过度调整",
                    severity="info"
                ))

        # 规则8：连续8点在C区外
        for i in range(len(values) - 7):
            window = values[i:i+8]
            if all(v > zone_c_upper or v < zone_c_lower for v in window):
                alerts.append(AlertRecord(
                    date=dates[i],
                    disease_code="",
                    metric_name=metric_name,
                    alert_type="WE-Rule-8",
                    message=f"连续8点在C区外",
                    severity="warning"
                ))

        return alerts

    def calculate_p_chart(
        self,
        data_points: List[MetricPoint],
        n: int,
        custom_ucl: Optional[float] = None,
        custom_lcl: Optional[float] = None,
        custom_cl: Optional[float] = None
    ) -> SPCResult:
        """计算p-chart（比例型控制图）

        适用于比例型指标，如死亡率（死亡数/总患者数）、并发症发生率等。
        需要提供每个时间点的样本量n。

        Args:
            data_points: 时间序列数据点列表（value为比例值，如0.05表示5%）
            n: 样本量（每个时间点的总样本数）
            custom_ucl: 自定义上限（可选）
            custom_lcl: 自定义下限（可选）
            custom_cl: 自定义中心线（可选）

        Returns:
            SPCResult: 包含UCL、LCL、CL等参数
        """
        if len(data_points) < 1:
            return SPCResult(
                xbar=0, rbar=0, ucl=0, lcl=0, cl=0, n=n
            )

        values = np.array([dp.value for dp in data_points])

        # 如果提供了自定义基线，使用自定义值
        if custom_ucl is not None and custom_lcl is not None and custom_cl is not None:
            p_bar = np.mean(values) if len(values) > 0 else 0
            return SPCResult(
                xbar=round(float(p_bar), 6),
                rbar=0,
                ucl=round(float(custom_ucl), 6),
                lcl=round(float(custom_lcl), 6),
                cl=round(float(custom_cl), 6),
                n=n,
                use_custom_baseline=True
            )

        # 计算平均比例
        p_bar = np.mean(values) if len(values) > 0 else 0

        # 计算控制限
        # UCL = p_bar + 3 * sqrt(p_bar * (1 - p_bar) / n)
        # LCL = p_bar - 3 * sqrt(p_bar * (1 - p_bar) / n)
        if p_bar > 0 and p_bar < 1:
            sigma_p = np.sqrt(p_bar * (1 - p_bar) / n)
            ucl_val = p_bar + 3 * sigma_p
            lcl_val = max(0, p_bar - 3 * sigma_p)  # 比例不能为负
        else:
            ucl_val = 1.0
            lcl_val = 0.0

        return SPCResult(
            xbar=round(float(p_bar), 6),
            rbar=0,
            ucl=round(float(ucl_val), 6),
            lcl=round(float(lcl_val), 6),
            cl=round(float(p_bar), 6),
            n=n
        )

    def calculate_c_chart(
        self,
        data_points: List[MetricPoint],
        custom_ucl: Optional[float] = None,
        custom_lcl: Optional[float] = None,
        custom_cl: Optional[float] = None
    ) -> SPCResult:
        """计算c-chart（计数型控制图）

        适用于计数型指标，如并发症数量、手术不良事件数量等。
        假设事件服从泊松分布。

        Args:
            data_points: 时间序列数据点列表（value为计数）
            custom_ucl: 自定义上限（可选）
            custom_lcl: 自定义下限（可选）
            custom_cl: 自定义中心线（可选）

        Returns:
            SPCResult: 包含UCL、LCL、CL等参数
        """
        if len(data_points) < 1:
            return SPCResult(
                xbar=0, rbar=0, ucl=0, lcl=0, cl=0, n=1
            )

        values = np.array([dp.value for dp in data_points])

        # 如果提供了自定义基线，使用自定义值
        if custom_ucl is not None and custom_lcl is not None and custom_cl is not None:
            c_bar = np.mean(values) if len(values) > 0 else 0
            return SPCResult(
                xbar=round(float(c_bar), 4),
                rbar=0,
                ucl=round(float(custom_ucl), 4),
                lcl=round(float(custom_lcl), 4),
                cl=round(float(custom_cl), 4),
                n=1,
                use_custom_baseline=True
            )

        # 计算平均计数
        c_bar = np.mean(values) if len(values) > 0 else 0

        # 计算控制限（泊松分布标准差 = sqrt(c_bar)）
        # UCL = c_bar + 3 * sqrt(c_bar)
        # LCL = c_bar - 3 * sqrt(c_bar)
        if c_bar > 0:
            sigma_c = np.sqrt(c_bar)
            ucl_val = c_bar + 3 * sigma_c
            lcl_val = max(0, c_bar - 3 * sigma_c)  # 计数不能为负
        else:
            ucl_val = 3.0  # 默认值
            lcl_val = 0.0

        return SPCResult(
            xbar=round(float(c_bar), 4),
            rbar=round(float(np.std(values)), 4) if len(values) > 1 else 0,
            ucl=round(float(ucl_val), 4),
            lcl=round(float(lcl_val), 4),
            cl=round(float(c_bar), 4),
            n=1
        )
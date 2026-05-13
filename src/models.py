"""数据模型 - 病种指标时间序列"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class MetricPoint:
    """单个数据点"""
    date: str  # YYYY-MM-DD 格式
    value: float


@dataclass
class DiseaseMetricSeries:
    """病种指标时间序列"""
    disease_code: str
    disease_name: str
    metric_name: str
    data_points: List[MetricPoint] = field(default_factory=list)
    custom_baseline: Optional[Dict[str, Any]] = None  # 自定义基线 {"ucl": float, "lcl": float, "cl": float}

    def add_point(self, date: str, value: float) -> None:
        """添加数据点"""
        self.data_points.append(MetricPoint(date=date, value=value))

    def get_values(self) -> List[float]:
        """获取所有值"""
        return [dp.value for dp in self.data_points]

    def get_dates(self) -> List[str]:
        """获取所有日期"""
        return [dp.date for dp in self.data_points]

    def has_custom_baseline(self) -> bool:
        """检查是否有自定义基线"""
        return self.custom_baseline is not None

    def get_custom_baseline(self) -> Optional[Dict[str, Any]]:
        """获取自定义基线"""
        return self.custom_baseline


@dataclass
class AlertRecord:
    """告警记录"""
    date: str
    disease_code: str
    metric_name: str
    alert_type: str  # WE-Rule-1 到 WE-Rule-8
    message: str
    severity: str = "info"  # info / warning / critical


@dataclass
class SPCResult:
    """SPC计算结果"""
    xbar: float  # 总体均值
    rbar: float  # 平均极差
    ucl: float   # 上控制限
    lcl: float   # 下控制限
    cl: float    # 中心线
    n: int = 5   # 子组大小
    metric_name: str = ""
    use_custom_baseline: bool = False  # 是否使用自定义基线

    def to_dict(self) -> Dict[str, Any]:
        return {
            "xbar": round(self.xbar, 4),
            "rbar": round(self.rbar, 4),
            "ucl": round(self.ucl, 4),
            "lcl": round(self.lcl, 4),
            "cl": round(self.cl, 4),
            "n": self.n,
            "metric_name": self.metric_name,
            "use_custom_baseline": self.use_custom_baseline
        }

"""CSV数据导入器"""
import csv
from typing import List, Dict, Optional, Any, TYPE_CHECKING
from datetime import datetime
from .models import DiseaseMetricSeries, MetricPoint

# 尝试导入pandas用于Excel支持
if TYPE_CHECKING:
    import pandas as pd
    import numpy as np
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


class CSVDataLoader:
    """CSV数据加载器"""

    # 指标字段列表
    METRIC_FIELDS = [
        "avg_length_of_stay",
        "pre_op_los",
        "avg_cost",
        "mortality_rate",
    ]

    METRIC_NAMES = {
        "avg_length_of_stay": "平均住院日",
        "pre_op_los": "术前住院日",
        "avg_cost": "均次费用",
        "mortality_rate": "死亡率",
    }

    # 自定义基线字段
    BASELINE_FIELDS = ["ucl", "lcl", "cl"]

    def __init__(self) -> None:
        self.series_list: List[DiseaseMetricSeries] = []

    def load_from_csv(self, filepath: str) -> List[DiseaseMetricSeries]:
        """从CSV文件加载数据"""
        self.series_list = []
        # 按 病种代码 + 指标名 分组
        data_map: Dict[tuple[str, str], Dict[str, Any]] = {}

        with open(filepath, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 提取公共字段
                date = row.get("date", "").strip()
                disease_code = row.get("disease_code", "").strip()
                disease_name = row.get("disease_name", "").strip()

                if not date or not disease_code:
                    continue

                # 验证日期格式
                try:
                    datetime.strptime(date, "%Y-%m")
                except ValueError:
                    try:
                        datetime.strptime(date, "%Y-%m-%d")
                    except ValueError:
                        continue

                # 处理每个指标字段
                for metric_field in self.METRIC_FIELDS:
                    value_str = row.get(metric_field, "").strip()
                    if not value_str:
                        continue

                    try:
                        value = float(value_str)
                    except ValueError:
                        continue

                    key = (disease_code, metric_field)
                    if key not in data_map:
                        data_map[key] = {
                            "disease_code": disease_code,
                            "disease_name": disease_name,
                            "metric_name": metric_field,
                            "points": [],
                        }

                    point = {
                        "date": date,
                        "value": value,
                    }

                    # 解析自定义基线（如果有）
                    ucl_str = row.get("ucl", "").strip()
                    lcl_str = row.get("lcl", "").strip()
                    cl_str = row.get("cl", "").strip()

                    if ucl_str and lcl_str and cl_str:
                        try:
                            point["ucl"] = float(ucl_str)
                            point["lcl"] = float(lcl_str)
                            point["cl"] = float(cl_str)
                        except ValueError:
                            pass

                    data_map[key]["points"].append(point)

        # 转换为 DiseaseMetricSeries 对象
        for key, info in data_map.items():
            series = DiseaseMetricSeries(
                disease_code=info["disease_code"],
                disease_name=info["disease_name"],
                metric_name=info["metric_name"],
            )
            for pt in info["points"]:
                series.add_point(pt["date"], pt["value"])
                # 如果有自定义基线，记录到 series 的 metadata 中
                if "ucl" in pt and "lcl" in pt and "cl" in pt:
                    series.custom_baseline = {
                        "ucl": pt["ucl"],
                        "lcl": pt["lcl"],
                        "cl": pt["cl"]
                    }
            self.series_list.append(series)

        return self.series_list

    def load_from_excel(self, filepath: str, sheet_name: Optional[str] = None) -> List[DiseaseMetricSeries]:
        """从Excel文件加载数据（支持多Sheet）

        Args:
            filepath: Excel文件路径
            sheet_name: Sheet名称或索引，None时读取第一个sheet

        Returns:
            病种指标时间序列列表
        """
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas未安装，无法读取Excel文件。请运行: pip install pandas openpyxl")

        self.series_list = []
        data_map: Dict[tuple[str, str], Dict[str, Any]] = {}

        # 读取Excel
        if sheet_name is None:
            df = pd.read_excel(filepath, engine="openpyxl")
        else:
            df = pd.read_excel(filepath, sheet_name=sheet_name, engine="openpyxl")

        # 字段名映射（支持中英文）
        field_mapping = {
            "date": ["date", "日期"],
            "disease_code": ["disease_code", "病种代码"],
            "disease_name": ["disease_name", "病种名称"],
            "avg_length_of_stay": ["avg_length_of_stay", "平均住院日"],
            "pre_op_los": ["pre_op_los", "术前住院日"],
            "avg_cost": ["avg_cost", "均次费用"],
            "mortality_rate": ["mortality_rate", "死亡率"],
            "ucl": ["ucl"],
            "lcl": ["lcl"],
            "cl": ["cl"],
        }

        def get_field(row_dict: Dict[str, Any], field_names: List[str]) -> Optional[str]:
            for fname in field_names:
                if fname in row_dict:
                    val = row_dict.get(fname)
                    if val is not None and str(val).strip():
                        return str(val).strip()
            return None

        # 遍历每一行
        for _, row in df.iterrows():
            # row.to_dict() returns dict[Hashable, Any], we need Dict[str, Any]
            row_dict_raw = row.to_dict()
            row_dict: Dict[str, Any] = {}
            for k, v in row_dict_raw.items():
                if isinstance(k, str):
                    row_dict[k] = v

            date = get_field(row_dict, field_mapping["date"])
            disease_code = get_field(row_dict, field_mapping["disease_code"])
            disease_name = get_field(row_dict, field_mapping["disease_name"]) or ""

            if not date or not disease_code:
                continue

            # 验证日期格式
            try:
                datetime.strptime(date, "%Y-%m")
            except ValueError:
                try:
                    datetime.strptime(date, "%Y-%m-%d")
                except ValueError:
                    continue

            # 处理每个指标字段
            for metric_field in self.METRIC_FIELDS:
                mapped_field = field_mapping[metric_field][0]
                value_str = None
                if mapped_field in row_dict:
                    value_str = row_dict.get(mapped_field)
                if value_str is None or str(value_str).strip() == "":
                    # 尝试中文名
                    for cn_field in field_mapping[metric_field][1:]:
                        if cn_field in row_dict:
                            value_str = row_dict.get(cn_field)
                            break
                if value_str is None or str(value_str).strip() == "":
                    continue

                try:
                    value = float(value_str)
                except (ValueError, TypeError):
                    continue

                key = (disease_code, metric_field)
                if key not in data_map:
                    data_map[key] = {
                        "disease_code": disease_code,
                        "disease_name": disease_name,
                        "metric_name": metric_field,
                        "points": [],
                    }

                point = {"date": date, "value": value}

                # 解析自定义基线
                for baseline_field in ["ucl", "lcl", "cl"]:
                    if baseline_field in row_dict and row_dict[baseline_field] is not None:
                        try:
                            point[baseline_field] = float(row_dict[baseline_field])
                        except (ValueError, TypeError):
                            pass

                data_map[key]["points"].append(point)

        # 转换为 DiseaseMetricSeries 对象
        for key, info in data_map.items():
            series = DiseaseMetricSeries(
                disease_code=info["disease_code"],
                disease_name=info["disease_name"],
                metric_name=info["metric_name"],
            )
            for pt in info["points"]:
                series.add_point(pt["date"], pt["value"])
                if "ucl" in pt and "lcl" in pt and "cl" in pt:
                    series.custom_baseline = {
                        "ucl": pt["ucl"],
                        "lcl": pt["lcl"],
                        "cl": pt["cl"]
                    }
            self.series_list.append(series)

        return self.series_list

    def load(self, filepath: str, sheet_name: Optional[str] = None) -> List[DiseaseMetricSeries]:
        """自动识别文件类型并加载（CSV或Excel）

        Args:
            filepath: 文件路径（.csv或.xlsx/.xls）
            sheet_name: Excel sheet名称（仅对Excel有效）

        Returns:
            病种指标时间序列列表
        """
        if filepath.lower().endswith(".xlsx") or filepath.lower().endswith(".xls"):
            return self.load_from_excel(filepath, sheet_name)
        else:
            return self.load_from_csv(filepath)

    def get_series(self, disease_code: str, metric_name: str) -> Optional[DiseaseMetricSeries]:
        """获取指定病种和指标的数据序列

        Args:
            disease_code: 病种代码
            metric_name: 指标名称

        Returns:
            DiseaseMetricSeries对象，如果未找到则返回None
        """
        for series in self.series_list:
            if series.disease_code == disease_code and series.metric_name == metric_name:
                return series
        return None

    def get_all_diseases(self) -> List[Dict[str, Any]]:
        """获取所有已导入的病种列表

        Returns:
            病种信息列表，每项包含 disease_code, disease_name, metric_count, latest_date
        """
        disease_info: Dict[str, Dict[str, Any]] = {}
        for series in self.series_list:
            key = series.disease_code
            if key not in disease_info:
                disease_info[key] = {
                    "disease_code": series.disease_code,
                    "disease_name": series.disease_name,
                    "metrics": set(),
                    "latest_date": None,
                }
            disease_info[key]["metrics"].add(series.metric_name)
            if series.data_points:
                last_point = series.data_points[-1]
                if not disease_info[key]["latest_date"] or last_point.date > disease_info[key]["latest_date"]:
                    disease_info[key]["latest_date"] = last_point.date

        result = []
        for info in disease_info.values():
            result.append({
                "disease_code": info["disease_code"],
                "disease_name": info["disease_name"],
                "metric_count": len(info["metrics"]),
                "latest_date": info["latest_date"] or "",
            })
        return result

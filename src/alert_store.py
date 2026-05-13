"""告警历史存储管理 - SQLite实现"""
import sqlite3
import csv
import yaml
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from .models import AlertRecord, MetricPoint


class ThresholdAlertEngine:
    """自定义阈值告警引擎

    用于检测超过用户自定义阈值的告警。
    支持配置病种特定阈值和指标特定阈值。
    可与SPC告警规则同时生效。
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """初始化阈值引擎

        Args:
            config_path: 配置文件路径（YAML格式）
        """
        self.config_path = config_path
        self.thresholds: Dict[str, Any] = {}
        self.disease_thresholds: Dict[str, Any] = {}
        self.metric_thresholds: Dict[str, Any] = {}
        self.default_critical = 10.0
        self.default_warning = 8.0
        self.enable_custom_threshold = True
        self.use_max_severity = True
        if config_path:
            self.load_config(config_path)

    def load_config(self, config_path: str) -> bool:
        """加载阈值配置

        Args:
            config_path: 配置文件路径

        Returns:
            是否加载成功
        """
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                if not config:
                    return False

                # 加载全局默认阈值
                defaults = config.get("defaults", {})
                self.default_critical = defaults.get("critical_threshold", 10.0)
                self.default_warning = defaults.get("warning_threshold", 8.0)

                # 加载病种特定阈值
                disease_thresholds = config.get("disease_thresholds", {})
                self.disease_thresholds = disease_thresholds

                # 加载指标阈值
                metric_thresholds = config.get("metric_thresholds", {})
                self.metric_thresholds = metric_thresholds

                # 加载规则配置
                alert_rules = config.get("alert_rules", {})
                self.enable_custom_threshold = alert_rules.get("enable_custom_threshold", True)
                self.use_max_severity = alert_rules.get("use_max_severity", True)

                self.thresholds = config
                return True
        except Exception:
            return False

    def get_threshold(
        self,
        disease_code: str,
        metric_name: str
    ) -> Tuple[float, float]:
        """获取指定病种/指标的阈值

        Args:
            disease_code: 病种代码
            metric_name: 指标名称

        Returns:
            (critical_threshold, warning_threshold) 或 None
        """
        # 优先查找病种特定阈值
        if disease_code in self.disease_thresholds:
            disease_config = self.disease_thresholds[disease_code]
            if metric_name in disease_config:
                metric_config = disease_config[metric_name]
                return (
                    metric_config.get("critical", self.default_critical),
                    metric_config.get("warning", self.default_warning)
                )

        # 其次查找指标阈值
        if metric_name in self.metric_thresholds:
            metric_config = self.metric_thresholds[metric_name]
            return (
                metric_config.get("critical", self.default_critical),
                metric_config.get("warning", self.default_warning)
            )

        # 返回默认值
        return (self.default_critical, self.default_warning)

    def check_threshold(
        self,
        disease_code: str,
        metric_name: str,
        value: float
    ) -> List[AlertRecord]:
        """检查值是否超过阈值

        Args:
            disease_code: 病种代码
            metric_name: 指标名称
            value: 待检查的值

        Returns:
            告警列表
        """
        if not self.enable_custom_threshold:
            return []

        alerts = []
        critical, warning = self.get_threshold(disease_code, metric_name)

        if value > critical:
            alerts.append(AlertRecord(
                date="",
                disease_code=disease_code,
                metric_name=metric_name,
                alert_type="Threshold-Critical",
                message=f"值{value}超过关键阈值{critical}",
                severity="critical"
            ))
        elif value > warning:
            alerts.append(AlertRecord(
                date="",
                disease_code=disease_code,
                metric_name=metric_name,
                alert_type="Threshold-Warning",
                message=f"值{value}超过警告阈值{warning}",
                severity="warning"
            ))

        return alerts

    def check_threshold_series(
        self,
        disease_code: str,
        metric_name: str,
        data_points: List[MetricPoint],
        reference_date: Optional[str] = None
    ) -> List[AlertRecord]:
        """检查时间序列数据是否超过阈值

        Args:
            disease_code: 病种代码
            metric_name: 指标名称
            data_points: 数据点列表
            reference_date: 参考日期（用于告警记录）

        Returns:
            告警列表
        """
        if not self.enable_custom_threshold or not data_points:
            return []

        alerts = []
        critical, warning = self.get_threshold(disease_code, metric_name)

        for dp in data_points:
            if dp.value > critical:
                alerts.append(AlertRecord(
                    date=dp.date if not reference_date else reference_date,
                    disease_code=disease_code,
                    metric_name=metric_name,
                    alert_type="Threshold-Critical",
                    message=f"{dp.date} 值{dp.value}超过关键阈值{critical}",
                    severity="critical"
                ))
            elif dp.value > warning:
                alerts.append(AlertRecord(
                    date=dp.date if not reference_date else reference_date,
                    disease_code=disease_code,
                    metric_name=metric_name,
                    alert_type="Threshold-Warning",
                    message=f"{dp.date} 值{dp.value}超过警告阈值{warning}",
                    severity="warning"
                ))

        return alerts


class AlertStore:
    """告警历史存储管理器

    使用SQLite数据库存储告警记录，支持查询、分页和导出功能。
    """

    def __init__(self, db_path: str = "data/alerts.db") -> None:
        """初始化告警存储器

        Args:
            db_path: SQLite数据库文件路径，默认为 data/alerts.db
        """
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                disease_code TEXT NOT NULL,
                metric_name TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_disease_code ON alerts(disease_code)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_date ON alerts(date)
        """)
        conn.commit()
        conn.close()

    def save_alert(self, alert: AlertRecord) -> int:
        """保存单条告警记录

        Args:
            alert: 告警记录对象

        Returns:
            插入的记录ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO alerts (date, disease_code, metric_name, alert_type, message, severity)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (alert.date, alert.disease_code, alert.metric_name,
             alert.alert_type, alert.message, alert.severity)
        )
        row_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return row_id if row_id is not None else 0

    def save_alerts(self, alerts: List[AlertRecord]) -> int:
        """批量保存告警记录

        Args:
            alerts: 告警记录列表

        Returns:
            插入的记录数
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        data = [
            (a.date, a.disease_code, a.metric_name, a.alert_type, a.message, a.severity)
            for a in alerts
        ]
        cursor.executemany(
            """INSERT INTO alerts (date, disease_code, metric_name, alert_type, message, severity)
               VALUES (?, ?, ?, ?, ?, ?)""",
            data
        )
        count = cursor.rowcount
        conn.commit()
        conn.close()
        return count

    def get_alerts(
        self,
        disease_code: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AlertRecord]:
        """查询告警记录

        Args:
            disease_code: 病种代码过滤（可选）
            metric_name: 指标名称过滤（可选）
            start_date: 开始日期过滤，格式YYYY-MM（可选）
            end_date: 结束日期过滤，格式YYYY-MM（可选）
            severity: 严重程度过滤（可选）
            limit: 返回条数限制，默认100
            offset: 偏移量，默认0

        Returns:
            告警记录列表
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        conditions = []
        params = []

        if disease_code:
            conditions.append("disease_code = ?")
            params.append(disease_code)
        if metric_name:
            conditions.append("metric_name = ?")
            params.append(metric_name)
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)
        if severity:
            conditions.append("severity = ?")
            params.append(severity)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"""
            SELECT date, disease_code, metric_name, alert_type, message, severity
            FROM alerts
            WHERE {where_clause}
            ORDER BY date DESC
            LIMIT ? OFFSET ?
        """
        params.extend([str(limit), str(offset)])

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [
            AlertRecord(
                date=row[0],
                disease_code=row[1],
                metric_name=row[2],
                alert_type=row[3],
                message=row[4],
                severity=row[5]
            )
            for row in rows
        ]

    def get_total_count(
        self,
        disease_code: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        severity: Optional[str] = None
    ) -> int:
        """获取告警记录总数

        Args:
            disease_code: 病种代码过滤（可选）
            metric_name: 指标名称过滤（可选）
            start_date: 开始日期过滤（可选）
            end_date: 结束日期过滤（可选）
            severity: 严重程度过滤（可选）

        Returns:
            符合条件的告警记录总数
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        conditions = []
        params = []

        if disease_code:
            conditions.append("disease_code = ?")
            params.append(disease_code)
        if metric_name:
            conditions.append("metric_name = ?")
            params.append(metric_name)
        if start_date:
            conditions.append("date >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date <= ?")
            params.append(end_date)
        if severity:
            conditions.append("severity = ?")
            params.append(severity)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"SELECT COUNT(*) FROM alerts WHERE {where_clause}"

        cursor.execute(query, params)
        row = cursor.fetchone()
        count = row[0] if row else 0
        conn.close()
        return count

    def get_alert_summary(self) -> Dict[str, Any]:
        """获取告警汇总统计

        Returns:
            汇总字典，按"病种代码|指标名称"作为key，包含各严重程度的计数
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 按病种统计
        cursor.execute("""
            SELECT disease_code, metric_name, severity, COUNT(*) as cnt
            FROM alerts
            GROUP BY disease_code, metric_name, severity
        """)
        rows = cursor.fetchall()
        conn.close()

        summary = {}
        for row in rows:
            disease_code = row[0]
            metric_name = row[1]
            severity = row[2]
            cnt = row[3]
            key = f"{disease_code}|{metric_name}"
            if key not in summary:
                summary[key] = {
                    "disease_code": disease_code,
                    "metric_name": metric_name,
                    "critical": 0,
                    "warning": 0,
                    "info": 0
                }
            summary[key][severity] = cnt

        return summary

    def export_to_csv(self, alerts: List[AlertRecord], filepath: str) -> int:
        """导出告警记录到CSV文件

        Args:
            alerts: 告警记录列表
            filepath: 输出CSV文件路径

        Returns:
            导出的记录数
        """
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "日期", "病种代码", "指标名称", "告警类型", "消息", "严重程度"
            ])
            for alert in alerts:
                writer.writerow([
                    alert.date,
                    alert.disease_code,
                    alert.metric_name,
                    alert.alert_type,
                    alert.message,
                    alert.severity
                ])
        return len(alerts)

    def clear_all(self) -> None:
        """清空所有告警"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM alerts")
        conn.commit()
        conn.close()

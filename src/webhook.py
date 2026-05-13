"""告警通知Webhook推送模块

支持钉钉、企业微信、飞书等平台的Webhooks格式。
当触发SPC告警时，自动将告警信息推送到配置的WebHook地址。
"""
import json
import yaml
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from .models import AlertRecord

logger = logging.getLogger(__name__)


class Webhookalerter:
    """Webhook告警推送器

    支持多种Webhooks格式：
    - 钉钉 (DingTalk): markdown消息格式
    - 企业微信 (WeCom): markdown消息格式
    - 飞书 (Feishu/Lark): markdown消息格式
    - 通用HTTP POST: JSON格式
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """初始化Webhook推送器

        Args:
            config_path: Webhook配置文件路径（YAML格式）
        """
        self.config_path = config_path
        self.webhooks: List[Dict[str, Any]] = []
        self.enabled = False
        self.min_severity = "info"  # 默认发送所有级别

        if config_path:
            self.load_config(config_path)

    def load_config(self, config_path: str) -> bool:
        """加载Webhook配置

        Args:
            config_path: 配置文件路径

        Returns:
            是否加载成功
        """
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                if not config:
                    logger.warning(f"Webhook配置文件为空: {config_path}")
                    return False

                # 加载全局设置
                self.enabled = config.get("enabled", True)
                self.min_severity = config.get("min_severity", "info")

                # 加载webhook列表
                webhooks_config = config.get("webhooks", [])
                for wh in webhooks_config:
                    self.webhooks.append({
                        "name": wh.get("name", "未命名"),
                        "url": wh.get("url", ""),
                        "type": wh.get("type", "generic"),  # dingtalk, wecom, feishu, generic
                        "enabled": wh.get("enabled", True),
                        "severity_filter": wh.get("severity_filter", []),  # 空表示全部
                    })

                logger.info(f"成功加载Webhook配置，共 {len(self.webhooks)} 个端点")
                return True

        except FileNotFoundError:
            logger.warning(f"Webhook配置文件不存在: {config_path}")
            return False
        except Exception as e:
            logger.error(f"加载Webhook配置失败: {e}")
            return False

    def _format_dingtalk(self, alerts: List[AlertRecord]) -> Dict[str, Any]:
        """格式化钉钉WebHook消息

        Args:
            alerts: 告警列表

        Returns:
            钉钉格式的请求体
        """
        # 按严重程度分组
        critical = [a for a in alerts if a.severity == "critical"]
        warning = [a for a in alerts if a.severity == "warning"]
        info = [a for a in alerts if a.severity == "info"]

        content_lines = ["### SPC告警通知\n"]
        content_lines.append(f"**触发时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        if critical:
            content_lines.append(f"\n🔴 **关键告警 ({len(critical)}条)**\n")
            for a in critical[:5]:  # 最多显示5条
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if warning:
            content_lines.append(f"\n🟡 **警告告警 ({len(warning)}条)**\n")
            for a in warning[:5]:
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if info:
            content_lines.append(f"\n🔵 **信息告警 ({len(info)}条)**\n")
            for a in info[:5]:
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if len(alerts) > 15:
            content_lines.append(f"\n*...还有 {len(alerts) - 15} 条告警*")

        return {
            "msgtype": "markdown",
            "markdown": {
                "title": "SPC告警通知",
                "text": "\n".join(content_lines)
            }
        }

    def _format_wecom(self, alerts: List[AlertRecord]) -> Dict[str, Any]:
        """格式化企业微信WebHook消息

        Args:
            alerts: 告警列表

        Returns:
            企业微信格式的请求体
        """
        # 企业微信使用与钉钉类似的markdown格式
        return self._format_dingtalk(alerts)

    def _format_feishu(self, alerts: List[AlertRecord]) -> Dict[str, Any]:
        """格式化飞书WebHook消息

        Args:
            alerts: 告警列表

        Returns:
            飞书格式的请求体
        """
        # 按严重程度分组
        critical = [a for a in alerts if a.severity == "critical"]
        warning = [a for a in alerts if a.severity == "warning"]
        info = [a for a in alerts if a.severity == "info"]

        content_lines = ["### SPC告警通知\n"]
        content_lines.append(f"**触发时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        if critical:
            content_lines.append(f"\n🔴 **关键告警 ({len(critical)}条)**\n")
            for a in critical[:5]:
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if warning:
            content_lines.append(f"\n🟡 **警告告警 ({len(warning)}条)**\n")
            for a in warning[:5]:
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if info:
            content_lines.append(f"\n🔵 **信息告警 ({len(info)}条)**\n")
            for a in info[:5]:
                content_lines.append(f"- **{a.disease_code}** {a.metric_name}: {a.message}")

        if len(alerts) > 15:
            content_lines.append(f"\n*...还有 {len(alerts) - 15} 条告警*")

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": "SPC告警通知"
                    },
                    "template": "red"
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": "\n".join(content_lines)
                    }
                ]
            }
        }

    def _format_generic(self, alerts: List[AlertRecord]) -> Dict[str, Any]:
        """格式化通用JSON消息

        Args:
            alerts: 告警列表

        Returns:
            通用JSON格式的请求体
        """
        return {
            "alert_count": len(alerts),
            "trigger_time": datetime.now().isoformat(),
            "alerts": [
                {
                    "date": a.date,
                    "disease_code": a.disease_code,
                    "metric_name": a.metric_name,
                    "alert_type": a.alert_type,
                    "message": a.message,
                    "severity": a.severity
                }
                for a in alerts
            ]
        }

    def _send_webhook(
        self,
        url: str,
        payload: Dict[str, Any],
        webhook_type: str
    ) -> bool:
        """发送WebHook请求

        Args:
            url: WebHook地址
            payload: 请求体
            webhook_type: WebHook类型

        Returns:
            是否发送成功
        """
        try:
            data = json.dumps(payload).encode("utf-8")

            if webhook_type == "dingtalk":
                # 钉钉需要特殊header
                req = Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"}
                )
            elif webhook_type == "wecom":
                # 企业微信
                req = Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"}
                )
            elif webhook_type == "feishu":
                # 飞书
                req = Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"}
                )
            else:
                # 通用
                req = Request(
                    url,
                    data=data,
                    headers={"Content-Type": "application/json"}
                )

            with urlopen(req, timeout=10) as response:
                response_body = response.read().decode("utf-8")
                if response.status >= 200 and response.status < 300:
                    logger.info(f"Webhook发送成功: {webhook_type}")
                    return True
                else:
                    logger.warning(
                        f"Webhook返回错误状态: {response.status}, "
                        f"响应: {response_body[:200]}"
                    )
                    return False

        except HTTPError as e:
            logger.error(f"Webhook HTTP错误: {e.code} - {e.reason}")
            return False
        except URLError as e:
            logger.error(f"Webhook URL错误: {e.reason}")
            return False
        except Exception as e:
            logger.error(f"Webhook发送异常: {e}")
            return False

    def send_alerts(self, alerts: List[AlertRecord]) -> Dict[str, bool]:
        """发送告警到所有已配置的WebHook

        Args:
            alerts: 告警列表

        Returns:
            各WebHook的发送结果字典
        """
        if not self.enabled:
            logger.debug("Webhook功能已禁用")
            return {}

        if not alerts:
            logger.debug("没有告警需要推送")
            return {}

        # 检查全局严重程度过滤
        severity_order = {"info": 0, "warning": 1, "critical": 2}
        min_level = severity_order.get(self.min_severity, 0)

        results = {}
        for webhook in self.webhooks:
            if not webhook.get("enabled", True):
                continue

            # 检查该webhook的严重程度过滤
            severity_filter = webhook.get("severity_filter", [])
            if severity_filter:
                # 只发送指定级别的告警
                filtered_alerts = [
                    a for a in alerts
                    if a.severity in severity_filter
                ]
            else:
                # 应用全局严重程度过滤
                filtered_alerts = [
                    a for a in alerts
                    if severity_order.get(a.severity, 0) >= min_level
                ]

            if not filtered_alerts:
                logger.debug(f"WebHook {webhook['name']} 无符合条件的告警")
                continue

            # 格式化消息
            webhook_type = webhook.get("type", "generic")
            if webhook_type == "dingtalk":
                payload = self._format_dingtalk(filtered_alerts)
            elif webhook_type == "wecom":
                payload = self._format_wecom(filtered_alerts)
            elif webhook_type == "feishu":
                payload = self._format_feishu(filtered_alerts)
            else:
                payload = self._format_generic(filtered_alerts)

            # 发送
            success = self._send_webhook(
                webhook["url"],
                payload,
                webhook_type
            )
            results[webhook["name"]] = success

        return results

    def test_webhook(self, webhook_name: Optional[str] = None) -> bool:
        """测试WebHook连接

        Args:
            webhook_name: 要测试的Webhook名称（None则测试第一个）

        Returns:
            是否测试成功
        """
        test_alert = AlertRecord(
            date=datetime.now().strftime("%Y-%m-%d"),
            disease_code="TEST",
            metric_name="测试指标",
            alert_type="Test-Webhook",
            message="这是一条测试告警，用于验证Webhook配置是否正确。",
            severity="warning"
        )

        if webhook_name:
            results = self.send_alerts([test_alert])
            return results.get(webhook_name, False)
        else:
            results = self.send_alerts([test_alert])
            return any(results.values())

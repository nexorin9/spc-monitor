"""CLI主框架 - 使用Click和Rich实现命令行工具"""
import click
import sys
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
from rich.syntax import Syntax
from rich import print as rprint

from .data_loader import CSVDataLoader
from .spc_engine import SPCEngine
from .alert_store import AlertStore, ThresholdAlertEngine
from .models import AlertRecord
from .webhook import Webhookalerter
from .i18n import t, get_messages, AVAILABLE_LANGUAGES, DEFAULT_LANGUAGE


console = Console()

# 全局语言设置
_current_lang = DEFAULT_LANGUAGE


def set_lang(lang: str) -> None:
    """设置全局语言"""
    global _current_lang
    if lang in AVAILABLE_LANGUAGES:
        _current_lang = lang
    else:
        _current_lang = DEFAULT_LANGUAGE


def get_lang() -> str:
    """获取当前语言"""
    return _current_lang


@click.group()
@click.version_option(version="1.0.0")
@click.option("--lang", "-l", "lang", default=DEFAULT_LANGUAGE,
              type=click.Choice(["zh_CN", "en_US", "zh", "en"]),
              help="界面语言 / Interface language")
def cli(lang: str):
    """单病种SPC实时监控仪表盘 - CLI工具

    用于监控医院单病种质量指标（平均住院日、均次费用、死亡率等），
    基于统计过程控制(SPC)方法论，及时发现系统性异常。
    """
    set_lang(lang)


@cli.command()
@click.argument("csv_file", type=click.Path(exists=True))
@click.option("--use-custom-baseline", is_flag=True, help="使用CSV中的自定义基线（ucl/lcl/cl列）而非自动计算")
@click.option("--threshold-config", default="config/alert_thresholds.yaml.example", help="告警阈值配置文件路径")
@click.option("--webhook-config", default="config/webhook.yaml.example", help="Webhook配置文件路径")
@click.option("--sheet", default=None, help="Excel文件中的Sheet名称或索引（仅对.xlsx/.xls文件有效）")
@click.option("--chart-type", "chart_type", type=click.Choice(["xbar_r", "p_chart", "c_chart"]), default="xbar_r", help="控制图类型：xbar_r（计量型）、p_chart（比例型）、c_chart（计数型）")
@click.option("--sample-size", "sample_size", type=int, default=100, help="p-chart样本量（每个时间点的总样本数）")
def import_data(csv_file: str, use_custom_baseline: bool, threshold_config: str, webhook_config: str, sheet: str, chart_type: str, sample_size: int):
    """导入CSV或Excel数据并执行SPC计算和告警检测

    该命令会：
    1. 读取CSV或Excel文件中的病种指标数据
    2. 执行SPC计算（X̄-R控制图）
    3. 检测Western Electric Rules告警规则
    4. 可选：检测自定义阈值告警
    5. 保存告警到SQLite数据库
    """
    lang = get_lang()
    console.print(Panel(f"[bold blue]{t(lang, 'import_data_title')}[/bold blue]"))

    # 加载数据（自动识别文件类型）
    loader = CSVDataLoader()
    try:
        if sheet:
            series_list = loader.load_from_excel(csv_file, sheet)
        else:
            series_list = loader.load(csv_file)
    except Exception as e:
        console.print(f"[red]{t(lang, 'import_data_error', error=str(e))}[/red]")
        sys.exit(1)

    if not series_list:
        console.print(f"[yellow]{t(lang, 'import_data_no_data')}[/yellow]")
        return

    # 初始化阈值引擎
    threshold_engine = None
    threshold_config_path = threshold_config if threshold_config.endswith(".example") else threshold_config
    # 尝试加载实际配置文件（如果不是.example）
    if threshold_config.endswith(".example"):
        # 对于.example，只记录不报错
        console.print(f"[dim]{t(lang, 'import_data_threshold_using_example', config=threshold_config)}[/dim]")
    else:
        threshold_engine = ThresholdAlertEngine(threshold_config)
        if threshold_engine.thresholds:
            console.print(f"[green]{t(lang, 'import_data_threshold_loaded', config=threshold_config)}[/green]")
        else:
            console.print(f"[yellow]{t(lang, 'import_data_threshold_failed')}[/yellow]")

    # 执行SPC计算和告警检测
    spc_engine = SPCEngine(n=5)
    alert_store = AlertStore()
    alert_store.clear_all()

    # 初始化Webhook推送器
    webhook_alerter = None
    webhook_config_path = webhook_config if webhook_config.endswith(".example") else webhook_config
    if webhook_config.endswith(".example"):
        console.print(f"[dim]使用Webhook示例配置: {webhook_config}（如需启用请复制为 config/webhook.yaml）[/dim]")
    else:
        webhook_alerter = Webhookalerter(webhook_config)
        if webhook_alerter.webhooks:
            console.print(f"[green]已加载Webhook配置: {len(webhook_alerter.webhooks)} 个端点[/green]")
        else:
            console.print(f"[yellow]Webhook配置加载失败或无可用端点[/yellow]")

    total_alerts = 0
    spc_alerts = 0
    threshold_alerts = 0
    all_alerts = []  # 收集所有告警用于Webhook推送

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task = progress.add_task(f"[cyan]{t(lang, 'import_data_processing')}", total=len(series_list))

        for series in series_list:
            # 检查是否有自定义基线
            custom_baseline = None
            if use_custom_baseline and series.has_custom_baseline():
                custom_baseline = series.get_custom_baseline()

            # 根据chart_type选择SPC计算方法
            if chart_type == "p_chart":
                # p-chart用于比例型指标（如死亡率）
                if custom_baseline:
                    spc_result = spc_engine.calculate_p_chart(
                        series.data_points,
                        n=sample_size,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_p_chart(
                        series.data_points,
                        n=sample_size
                    )
            elif chart_type == "c_chart":
                # c-chart用于计数型指标（如并发症数量）
                if custom_baseline:
                    spc_result = spc_engine.calculate_c_chart(
                        series.data_points,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_c_chart(series.data_points)
            else:
                # xbar_r chart（默认）用于计量型指标
                if custom_baseline:
                    spc_result = spc_engine.calculate_xbar_r_chart(
                        series.data_points,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_xbar_r_chart(series.data_points)
            spc_result.metric_name = series.metric_name
            alerts = spc_engine.check_western_electric_rules(series.data_points, spc_result)

            # 设置病种代码
            for alert in alerts:
                alert.disease_code = series.disease_code

            spc_alerts += len(alerts)

            # 检查自定义阈值
            if threshold_engine:
                threshold_alerts_list = threshold_engine.check_threshold_series(
                    series.disease_code,
                    series.metric_name,
                    series.data_points
                )
                for alert in threshold_alerts_list:
                    alert.disease_code = series.disease_code
                alerts.extend(threshold_alerts_list)
                threshold_alerts += len(threshold_alerts_list)

            if alerts:
                alert_store.save_alerts(alerts)
                total_alerts += len(alerts)
                all_alerts.extend(alerts)

            progress.update(task, advance=1)

    # 发送Webhook通知
    webhook_sent = 0
    webhook_failed = 0
    if webhook_alerter and all_alerts:
        try:
            results = webhook_alerter.send_alerts(all_alerts)
            for name, success in results.items():
                if success:
                    webhook_sent += 1
                else:
                    webhook_failed += 1
        except Exception as e:
            console.print(f"[yellow]Webhook发送异常: {str(e)}[/yellow]")

    # 显示结果
    table = Table(title=t(lang, "import_data_result_title"))
    table.add_column(t(lang, "import_data_item"), style="cyan")
    table.add_column(t(lang, "import_data_value"), style="green")

    baseline_mode = t(lang, "import_data_baseline_custom") if use_custom_baseline else t(lang, "import_data_baseline_auto")
    table.add_row(t(lang, "import_data_disease_metric"), str(len(series_list)))
    table.add_row(t(lang, "import_data_spc_alerts"), str(spc_alerts))
    table.add_row(t(lang, "import_data_threshold_alerts"), str(threshold_alerts))
    table.add_row(t(lang, "import_data_total_alerts"), str(total_alerts))
    table.add_row(t(lang, "import_data_baseline_mode"), baseline_mode)

    console.print(table)

    # 显示Webhook发送结果
    if webhook_alerter:
        if webhook_sent > 0:
            console.print(f"[green]✓ Webhook推送成功: {webhook_sent} 个端点[/green]")
        if webhook_failed > 0:
            console.print(f"[red]✗ Webhook推送失败: {webhook_failed} 个端点[/red]")


@cli.command("list-diseases")
@click.option("--metric", help="按指标名称过滤")
def list_diseases(metric: str):
    """列出已导入的病种和指标

    显示所有已导入的病种信息，包括：
    - 病种代码
    - 病种名称
    - 指标数量
    - 最新数据日期

    使用 --metric 选项可以过滤特定指标。
    """
    lang = get_lang()
    loader = CSVDataLoader()

    # 从data目录加载示例数据（如果存在）
    import os
    sample_file = "data/sample_data.csv"
    if os.path.exists(sample_file):
        series_list = loader.load_from_csv(sample_file)
    else:
        console.print(f"[yellow]{t(lang, 'list_diseases_no_data')}[/yellow]")
        return

    diseases = loader.get_all_diseases()

    table = Table(title=t(lang, "list_diseases_title"))
    table.add_column(t(lang, "list_diseases_code"), style="cyan")
    table.add_column(t(lang, "list_diseases_name"), style="green")
    table.add_column(t(lang, "list_diseases_metric_count"), style="yellow")
    table.add_column(t(lang, "list_diseases_latest_date"), style="magenta")

    for d in diseases:
        # 如果指定了 --metric 过滤，只显示有该指标的病种
        if metric:
            # 检查该病种是否有指定的指标
            has_metric = any(
                s.metric_name == metric
                for s in series_list
                if s.disease_code == d["disease_code"]
            )
            if not has_metric:
                continue
        table.add_row(
            d["disease_code"],
            d["disease_name"],
            str(d["metric_count"]),
            d["latest_date"]
        )

    console.print(table)


@cli.command("alerts")
@click.option("--disease", help="病种代码")
@click.option("--metric", help="指标名称")
@click.option("--severity", type=click.Choice(["info", "warning", "critical"]))
@click.option("--start-date", help="开始日期 YYYY-MM")
@click.option("--end-date", help="结束日期 YYYY-MM")
@click.option("--page", type=int, default=1, help="页码（从1开始）")
@click.option("--limit", type=int, default=20, help="每页记录数")
def alerts(disease: str, metric: str, severity: str, start_date: str, end_date: str, page: int, limit: int):
    """查询告警记录（支持分页）

    支持多种过滤条件：
    - --disease: 按病种代码过滤
    - --metric: 按指标名称过滤
    - --severity: 按严重程度过滤（info/warning/critical）
    - --start-date/--end-date: 按日期范围过滤

    结果支持分页查询，使用 --page 和 --limit 控制。
    """
    lang = get_lang()
    if page < 1:
        page = 1
    if limit < 1:
        limit = 20
    if limit > 500:
        limit = 500

    alert_store = AlertStore()
    offset = (page - 1) * limit

    # 获取总数
    total_count = alert_store.get_total_count(
        disease_code=disease,
        metric_name=metric,
        start_date=start_date,
        end_date=end_date,
        severity=severity
    )

    total_pages = (total_count + limit - 1) // limit if total_count > 0 else 1

    alert_list = alert_store.get_alerts(
        disease_code=disease,
        metric_name=metric,
        start_date=start_date,
        end_date=end_date,
        severity=severity,
        limit=limit,
        offset=offset
    )

    if not alert_list:
        console.print(f"[yellow]{t(lang, 'alerts_no_records')}[/yellow]")
        return

    # 显示分页信息
    start_item = offset + 1
    end_item = min(offset + len(alert_list), total_count)
    console.print(f"[dim]{t(lang, 'page_info', page=page, total_pages=total_pages, total_count=total_count, start=start_item, end=end_item)}[/dim]")

    table = Table(title=t(lang, "alerts_title"))
    table.add_column(t(lang, "alerts_date"), style="cyan")
    table.add_column(t(lang, "alerts_disease"), style="green")
    table.add_column(t(lang, "alerts_metric"), style="yellow")
    table.add_column(t(lang, "alerts_type"), style="magenta")
    table.add_column(t(lang, "alerts_severity"), style="red")
    table.add_column(t(lang, "alerts_message"), style="white")

    severity_colors = {
        "critical": "red",
        "warning": "yellow",
        "info": "blue"
    }

    for alert in alert_list:
        color = severity_colors.get(alert.severity, "white")
        msg = alert.message
        if len(msg) > 50:
            msg = msg[:50] + "..."
        # 使用 rich 内联标记高亮关键信息
        highlighted_msg = f"[yellow]{msg}[/yellow]"
        table.add_row(
            alert.date,
            alert.disease_code,
            alert.metric_name,
            alert.alert_type,
            f"[{color}]{alert.severity}[/{color}]",
            highlighted_msg
        )

    console.print(table)


@cli.command()
def summary():
    """输出各病种指标汇总

    显示各病种-指标组合的当前值、环比变化、趋势和告警统计。
    包含最新 metric value、month-over-month change、以及 critical/warning/info counts。
    """
    lang = get_lang()
    alert_store = AlertStore()

    # 加载实际数据以获取当前值和环比变化
    loader = CSVDataLoader()
    import os
    sample_file = "data/sample_data.csv"
    if not os.path.exists(sample_file):
        console.print(f"[yellow]{t(lang, 'summary_no_data')}[/yellow]")
        return

    series_list = loader.load_from_csv(sample_file)
    if not series_list:
        console.print(f"[yellow]{t(lang, 'summary_no_data')}[/yellow]")
        return

    # 获取告警汇总
    alert_summary = alert_store.get_alert_summary()

    # 构建每个病种-指标组合的汇总信息
    summary_rows = []
    for series in series_list:
        disease_code = series.disease_code
        metric_name = series.metric_name

        # 计算当前值（最新数据点）
        current_value = None
        if series.data_points:
            current_value = series.data_points[-1].value

        # 计算环比变化（与上一个周期对比）
        change_value = None
        change_percent = None
        change_direction = "flat"  # up, down, flat
        if len(series.data_points) >= 2:
            prev_value = series.data_points[-2].value
            current_value = series.data_points[-1].value
            change_value = current_value - prev_value
            if prev_value != 0:
                change_percent = (change_value / prev_value) * 100
                if change_percent > 0:
                    change_direction = "up"
                elif change_percent < 0:
                    change_direction = "down"
                else:
                    change_direction = "flat"

        # 获取该病种-指标的告警统计
        alert_key = f"{disease_code}_{metric_name}"
        alert_info = alert_summary.get(alert_key, {})
        critical_count = alert_info.get("critical", 0) if (alert_info and isinstance(alert_info, dict)) else 0
        warning_count = alert_info.get("warning", 0) if (alert_info and isinstance(alert_info, dict)) else 0
        info_count = alert_info.get("info", 0) if (alert_info and isinstance(alert_info, dict)) else 0

        # 判断告警严重程度（基于告警数量和趋势方向）
        severity = "normal"
        if critical_count > 0:
            severity = "critical"
        elif warning_count > 0:
            severity = "warning"
        elif info_count > 0:
            severity = "info"

        summary_rows.append({
            "disease_code": disease_code,
            "metric_name": metric_name,
            "current_value": current_value,
            "change_value": change_value,
            "change_percent": change_percent,
            "change_direction": change_direction,
            "critical": critical_count,
            "warning": warning_count,
            "info": info_count,
            "severity": severity,
        })

    if not summary_rows:
        console.print(f"[yellow]{t(lang, 'summary_no_data')}[/yellow]")
        return

    # 创建主表格：显示当前值、环比变化、告警统计
    table = Table(title=t(lang, "summary_title"))
    table.add_column(t(lang, "summary_disease_code"), style="cyan")
    table.add_column(t(lang, "summary_metric"), style="green")
    table.add_column(t(lang, "summary_current_value"), style="white", justify="right")
    table.add_column(t(lang, "summary_change"), style="yellow", justify="right")
    table.add_column(t(lang, "summary_trend"), style="cyan", justify="center")
    table.add_column(t(lang, "summary_alerts"), style="white", justify="center")

    # 用于趋势可视化的数据
    trend_max = 0

    for row in summary_rows:
        # 格式化当前值
        if row["current_value"] is not None:
            if row["metric_name"] == "mortality_rate":
                current_str = f"{row['current_value']:.2%}"
            elif row["metric_name"] == "avg_cost":
                current_str = f"¥{row['current_value']:.0f}"
            else:
                current_str = f"{row['current_value']:.2f}"
        else:
            current_str = "-"

        # 格式化环比变化
        if row["change_percent"] is not None:
            direction = t(lang, "summary_change_up") if row["change_direction"] == "up" else t(lang, "summary_change_down") if row["change_direction"] == "down" else t(lang, "summary_change_flat")
            change_str = f"{direction}{abs(row['change_percent']):.1f}%"
        else:
            change_str = "-"

        # 趋势指示（基于环比变化方向和告警严重程度）
        if row["change_direction"] == "up":
            if row["severity"] == "critical":
                trend_indicator = "[red]▲▲[/red]"  # 上升且有严重告警
            elif row["severity"] == "warning":
                trend_indicator = "[yellow]▲[/yellow]"
            else:
                trend_indicator = "[blue]▲[/blue]"  # 上升但正常
        elif row["change_direction"] == "down":
            if row["metric_name"] in ["avg_length_of_stay", "avg_cost", "mortality_rate"]:
                # 这些指标下降是好的
                if row["severity"] in ["critical", "warning"]:
                    trend_indicator = "[green]▼▼[/green]"
                else:
                    trend_indicator = "[green]▼[/green]"
            else:
                trend_indicator = "[yellow]▼[/yellow]"
        else:
            trend_indicator = "[dim]-[/dim]"

        # 告警统计（彩色显示）
        alert_parts = []
        if row["critical"] > 0:
            alert_parts.append(f"[red]{row['critical']}[/red]")
        if row["warning"] > 0:
            alert_parts.append(f"[yellow]{row['warning']}[/yellow]")
        if row["info"] > 0:
            alert_parts.append(f"[blue]{row['info']}[/blue]")
        if not alert_parts:
            alert_str = "[green]0[/green]"
        else:
            alert_str = " ".join(alert_parts)

        table.add_row(
            row["disease_code"],
            row["metric_name"],
            current_str,
            change_str,
            trend_indicator,
            alert_str
        )

    console.print(table)

    # 使用 Progress Bar 展示各病种-指标的相对趋势
    if summary_rows:
        console.print()
        console.print(Panel("[bold cyan]趋势可视化（基于环比变化率）[/bold cyan]"))

        # 收集所有环比变化率用于归一化
        changes = []
        for row in summary_rows:
            if row["change_percent"] is not None:
                changes.append(abs(row["change_percent"]))

        max_change = max(changes) if changes else 1
        if max_change == 0:
            max_change = 1

        from rich.progress import Progress, BarColumn, TextColumn

        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=20),
            TextColumn("[yellow]{task.fields[change]}[/yellow]"),
            console=console
        ) as progress:
            for row in summary_rows:
                if row["change_percent"] is not None:
                    bar_task = progress.add_task(
                        f"[cyan]{row['disease_code']}[/cyan] {row['metric_name']}: ",
                        completed=min(abs(row["change_percent"]) / max_change * 100, 100),
                        total=100,
                        change=f"{row['change_value']:+.2f}" if row["change_value"] else ""
                    )


@cli.command()
@click.argument("csv_file", type=click.Path(exists=True))
@click.option("--use-custom-baseline", is_flag=True, help="使用CSV中的自定义基线（ucl/lcl/cl列）而非自动计算")
@click.option("--threshold-config", default="config/alert_thresholds.yaml.example", help="告警阈值配置文件路径")
@click.option("--webhook-config", default="config/webhook.yaml.example", help="Webhook配置文件路径")
@click.option("--sheet", default=None, help="Excel文件中的Sheet名称或索引（仅对.xlsx/.xls文件有效）")
@click.option("--chart-type", "chart_type", type=click.Choice(["xbar_r", "p_chart", "c_chart"]), default="xbar_r", help="控制图类型：xbar_r（计量型）、p_chart（比例型）、c_chart（计数型）")
@click.option("--sample-size", "sample_size", type=int, default=100, help="p-chart样本量（每个时间点的总样本数）")
def recalculate(csv_file: str, use_custom_baseline: bool, threshold_config: str, webhook_config: str, sheet: str, chart_type: str, sample_size: int):
    """重新计算SPC参数和告警

    重新读取数据文件，清空旧告警，执行完整的SPC计算和告警检测流程。
    与 import-data 类似，但会先清空已有的告警记录。
    """
    lang = get_lang()
    console.print(Panel(f"[bold yellow]{t(lang, 'recalculate_title')}[/bold yellow]"))

    loader = CSVDataLoader()
    if sheet:
        series_list = loader.load_from_excel(csv_file, sheet)
    else:
        series_list = loader.load(csv_file)

    # 初始化阈值引擎
    threshold_engine = None
    if threshold_config.endswith(".example"):
        console.print(f"[dim]{t(lang, 'import_data_threshold_using_example', config=threshold_config)}[/dim]")
    else:
        threshold_engine = ThresholdAlertEngine(threshold_config)
        if threshold_engine.thresholds:
            console.print(f"[green]{t(lang, 'import_data_threshold_loaded', config=threshold_config)}[/green]")

    spc_engine = SPCEngine(n=5)
    alert_store = AlertStore()
    alert_store.clear_all()

    # 初始化Webhook推送器
    webhook_alerter = None
    if webhook_config.endswith(".example"):
        console.print(f"[dim]使用Webhook示例配置: {webhook_config}（如需启用请复制为 config/webhook.yaml）[/dim]")
    else:
        webhook_alerter = Webhookalerter(webhook_config)
        if webhook_alerter.webhooks:
            console.print(f"[green]已加载Webhook配置: {len(webhook_alerter.webhooks)} 个端点[/green]")

    total_alerts = 0
    threshold_alerts = 0
    all_alerts = []  # 收集所有告警用于Webhook推送

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[yellow]重新计算SPC...", total=len(series_list))

        for series in series_list:
            # 检查是否有自定义基线
            custom_baseline = None
            if use_custom_baseline and series.has_custom_baseline():
                custom_baseline = series.get_custom_baseline()

            # 根据chart_type选择SPC计算方法
            if chart_type == "p_chart":
                # p-chart用于比例型指标（如死亡率）
                if custom_baseline:
                    spc_result = spc_engine.calculate_p_chart(
                        series.data_points,
                        n=sample_size,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_p_chart(
                        series.data_points,
                        n=sample_size
                    )
            elif chart_type == "c_chart":
                # c-chart用于计数型指标（如并发症数量）
                if custom_baseline:
                    spc_result = spc_engine.calculate_c_chart(
                        series.data_points,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_c_chart(series.data_points)
            else:
                # xbar_r chart（默认）用于计量型指标
                if custom_baseline:
                    spc_result = spc_engine.calculate_xbar_r_chart(
                        series.data_points,
                        custom_ucl=custom_baseline["ucl"],
                        custom_lcl=custom_baseline["lcl"],
                        custom_cl=custom_baseline["cl"]
                    )
                else:
                    spc_result = spc_engine.calculate_xbar_r_chart(series.data_points)
            spc_result.metric_name = series.metric_name
            alerts = spc_engine.check_western_electric_rules(series.data_points, spc_result)

            for alert in alerts:
                alert.disease_code = series.disease_code

            # 检查自定义阈值
            if threshold_engine:
                threshold_alerts_list = threshold_engine.check_threshold_series(
                    series.disease_code,
                    series.metric_name,
                    series.data_points
                )
                for alert in threshold_alerts_list:
                    alert.disease_code = series.disease_code
                alerts.extend(threshold_alerts_list)
                threshold_alerts += len(threshold_alerts_list)

            if alerts:
                alert_store.save_alerts(alerts)
                total_alerts += len(alerts)
                all_alerts.extend(alerts)

            progress.update(task, advance=1)

    # 发送Webhook通知
    if webhook_alerter and all_alerts:
        try:
            results = webhook_alerter.send_alerts(all_alerts)
            for name, success in results.items():
                if success:
                    console.print(f"[green]✓ Webhook推送成功: {name}[/green]")
                else:
                    console.print(f"[red]✗ Webhook推送失败: {name}[/red]")
        except Exception as e:
            console.print(f"[yellow]Webhook发送异常: {str(e)}[/yellow]")

    console.print(f"[green]{t(lang, 'recalculate_complete', count=total_alerts, threshold_count=threshold_alerts)}[/green]")


@cli.command()
@click.argument("output_file", type=click.Path())
@click.option("--format", "output_format", type=click.Choice(["csv", "json"]), default="csv")
def export_report(output_file: str, output_format: str):
    """导出告警报告到文件

    将告警记录导出为CSV或JSON格式的文件。
    默认导出最近10000条告警记录。
    """
    lang = get_lang()
    alert_store = AlertStore()
    alert_list = alert_store.get_alerts(limit=10000)

    if not alert_list:
        console.print(f"[yellow]{t(lang, 'export_no_records')}[/yellow]")
        return

    if output_format == "csv":
        count = alert_store.export_to_csv(alert_list, output_file)
        console.print(f"[green]{t(lang, 'export_success', count=count, file=output_file)}[/green]")
    else:
        console.print(f"[yellow]{t(lang, 'export_json_not_impl')}[/yellow]")


@cli.command()
@click.option("--output", default="spc_dashboard.html")
@click.option("--open/--no-open", default=True)
@click.option("--export-pdf", "pdf_output", default=None, help="导出PDF文件路径（可选）")
def dashboard(output: str, open: bool, pdf_output: Optional[str]):
    """生成HTML仪表盘并打开浏览器

    使用 --export-pdf 参数可将仪表盘导出为PDF文件，便于汇报材料使用。
    """
    lang = get_lang()
    import webbrowser
    from .dashboard import DashboardGenerator
    from .alert_store import AlertStore

    console.print(Panel(f"[bold blue]{t(lang, 'dashboard_generating')}[/bold blue]"))

    # 加载数据
    loader = CSVDataLoader()
    sample_file = "data/sample_data.csv"
    if not loader.load_from_csv(sample_file):
        console.print(f"[yellow]{t(lang, 'dashboard_no_data')}[/yellow]")
        return

    # 加载告警
    alert_store = AlertStore()
    alerts = alert_store.get_alerts(limit=10000)

    # 生成仪表盘
    generator = DashboardGenerator()
    output_path = generator.generate_html(loader.series_list, alerts, output, lang=lang)

    console.print(f"[green]{t(lang, 'dashboard_generated', path=output_path)}[/green]")

    # 如果指定了PDF导出
    if pdf_output:
        console.print(Panel(f"[bold blue]{t(lang, 'dashboard_pdf_exporting')}[/bold blue]"))
        try:
            pdf_path = generator.export_pdf(loader.series_list, alerts, pdf_output, lang=lang)
            console.print(f"[green]{t(lang, 'dashboard_pdf_success', path=pdf_path)}[/green]")
        except Exception as e:
            console.print(f"[red]{t(lang, 'dashboard_pdf_failed', error=str(e))}[/red]")
            console.print(f"[dim]{t(lang, 'dashboard_pdf_hint')}[/dim]")

    if open:
        console.print(f"[dim]{t(lang, 'dashboard_opening')}[/dim]")
        webbrowser.open(f"file://{output_path}")


@cli.command("period-compare")
@click.option("--disease", required=True, help="病种代码")
@click.option("--metric", required=True, help="指标名称")
@click.option("--period1-start", required=True, help="第一周期开始日期 YYYY-MM")
@click.option("--period1-end", required=True, help="第一周期结束日期 YYYY-MM")
@click.option("--period2-start", required=True, help="第二周期开始日期 YYYY-MM")
@click.option("--period2-end", required=True, help="第二周期结束日期 YYYY-MM")
@click.option("--output", default="spc_comparison.html", help="输出HTML文件路径")
def period_compare(disease: str, metric: str, period1_start: str, period1_end: str, period2_start: str, period2_end: str, output: str):
    """同病种多周期对比分析

    选择两个时间段并排对比，展示同一病种指标在不同周期的SPC参数变化。
    用于分析指标的趋势变化或评估改进措施的效果。
    """
    lang = get_lang()
    from .dashboard import DashboardGenerator
    from .alert_store import AlertStore

    console.print(Panel(f"[bold blue]{t(lang, 'period_compare_title')}[/bold blue]"))

    # 加载数据
    loader = CSVDataLoader()
    sample_file = "data/sample_data.csv"
    if not loader.load_from_csv(sample_file):
        console.print(f"[yellow]{t(lang, 'dashboard_no_data')}[/yellow]")
        return

    # 获取指定病种和指标的数据
    series = loader.get_series(disease, metric)
    if not series:
        console.print(f"[red]未找到病种 {disease} 的指标 {metric}[/red]")
        return

    # 过滤两个周期
    def filter_period(series: DiseaseMetricSeries, start: str, end: str) -> DiseaseMetricSeries:
        filtered = DiseaseMetricSeries(
            disease_code=series.disease_code,
            disease_name=series.disease_name,
            metric_name=series.metric_name
        )
        for point in series.data_points:
            if start <= point.date <= end:
                filtered.add_point(point.date, point.value)
        return filtered

    period1_series = filter_period(series, period1_start, period1_end)
    period2_series = filter_period(series, period2_start, period2_end)

    if len(period1_series.data_points) < 2:
        console.print(f"[red]第一周期数据不足（需要至少2个数据点）[/red]")
        return
    if len(period2_series.data_points) < 2:
        console.print(f"[red]第二周期数据不足（需要至少2个数据点）[/red]")
        return

    # 加载告警
    alert_store = AlertStore()
    alerts = alert_store.get_alerts(
        disease_code=disease,
        metric_name=metric,
        limit=10000
    )

    # 生成对比仪表盘
    generator = DashboardGenerator()
    output_path = generator.period_comparison(
        [period1_series, period2_series],
        alerts,
        output,
        lang=lang
    )

    console.print(f"[green]{t(lang, 'period_compare_generated', path=output_path)}[/green]")
    console.print(f"[dim]第一周期: {period1_start} ~ {period1_end} ({len(period1_series.data_points)} 个点)[/dim]")
    console.print(f"[dim]第二周期: {period2_start} ~ {period2_end} ({len(period2_series.data_points)} 个点)[/dim]")


@cli.command("set-threshold")
@click.option("--disease", required=True, help="病种代码")
@click.option("--metric", required=True, help="指标名称")
@click.option("--critical", type=float, required=True, help="关键阈值（critical）")
@click.option("--warning", type=float, required=True, help="警告阈值（warning）")
@click.option("--config", default="config/alert_thresholds.yaml", help="阈值配置文件路径")
def set_threshold(disease: str, metric: str, critical: float, warning: float, config: str):
    """设置特定病种/指标的自定义告警阈值（实际写入配置文件暂不支持，仅展示配置用法）"""
    lang = get_lang()
    console.print(Panel(f"[bold green]{t(lang, 'set_threshold_example')}[/bold green]"))
    console.print(f"[cyan]{t(lang, 'set_threshold_disease')}[/cyan]{disease}")
    console.print(f"[cyan]{t(lang, 'set_threshold_metric')}[/cyan]{metric}")
    console.print(f"[red]{t(lang, 'set_threshold_critical')}[/red]{critical}")
    console.print(f"[yellow]{t(lang, 'set_threshold_warning')}[/yellow]{warning}")
    console.print()
    console.print(f"[dim]{t(lang, 'set_threshold_hint')}[/dim]")
    console.print(f"[dim]{t(lang, 'set_threshold_config_hint')}[/dim]")
    console.print(f"""
disease_thresholds:
  {disease}:
    {metric}:
      critical: {critical}
      warning: {warning}
""")
    # 检查配置文件是否存在
    import os
    config_file = config if os.path.exists(config) else "config/alert_thresholds.yaml.example"
    console.print(f"[dim]{t(lang, 'set_threshold_reference', config=config_file)}[/dim]")


@cli.command("test-webhook")
@click.option("--config", default="config/webhook.yaml.example", help="Webhook配置文件路径")
@click.option("--name", default=None, help="指定要测试的Webhook名称（默认测试第一个）")
def test_webhook(config: str, name: str):
    """测试Webhook配置是否正确

    发送一条测试告警到已配置的Webhook端点，
    验证连接和配置是否有效。
    """
    lang = get_lang()
    console.print(Panel(f"[bold blue]{t(lang, 'test_webhook_title')}[/bold blue]"))

    if config.endswith(".example"):
        console.print(f"[yellow]Webhook配置文件使用示例配置，如需测试请先复制为 config/webhook.yaml 并配置真实URL[/yellow]")
        console.print(f"[dim]示例配置路径: {config}[/dim]")
        return

    webhook_alerter = Webhookalerter(config)

    if not webhook_alerter.webhooks:
        console.print(f"[red]未找到可用的Webhook配置[/red]")
        return

    console.print(f"[cyan]找到 {len(webhook_alerter.webhooks)} 个Webhook端点[/cyan]")

    # 测试指定的webhook或第一个
    target_name = name
    if target_name:
        console.print(f"[cyan]测试指定Webhook: {target_name}[/cyan]")
        success = webhook_alerter.test_webhook(target_name)
        if success:
            console.print(f"[green]✓ Webhook {target_name} 测试成功[/green]")
        else:
            console.print(f"[red]✗ Webhook {target_name} 测试失败[/red]")
    else:
        # 测试所有启用的webhook
        success_count = 0
        fail_count = 0
        for wh in webhook_alerter.webhooks:
            if wh.get("enabled", True):
                console.print(f"[cyan]测试: {wh['name']} ({wh['type']})[/cyan]")
                success = webhook_alerter.test_webhook(wh["name"])
                if success:
                    console.print(f"[green]✓ {wh['name']} 测试成功[/green]")
                    success_count += 1
                else:
                    console.print(f"[red]✗ {wh['name']} 测试失败[/red]")
                    fail_count += 1

        console.print(f"\n[cyan]测试完成: {success_count} 成功, {fail_count} 失败[/cyan]")


if __name__ == "__main__":
    cli()

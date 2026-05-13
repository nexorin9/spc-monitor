# 单病种SPC实时监控仪表盘

用统计过程控制（SPC）图实时监控单病种质量指标（平均住院日、均次费用、死亡率等），突破控制限时立即报警，比月报提前发现系统性下滑。

## 核心功能

- **SPC控制图**：X̄-R控制图，支持均值、上限(UCL)、下限(LCL)、中心线(CL)自动计算
- **Western Electric Rules告警**：8种SPC异常模式自动检测
- **多病种支持**：支持AMI、CHF、Stroke、COPD、糖尿病、肺炎等病种
- **多指标监控**：平均住院日、术前平均住院日、均次费用、死亡率
- **CLI工具**：完整命令行界面，支持数据导入、告警查询、报告导出
- **HTML仪表盘**：基于ECharts的可视化仪表盘，支持交互式探索

## 技术栈

- Python 3.10+
- Click + Rich（CLI框架）
- Pandas + Scipy（SPC计算）
- Jinja2（HTML模板）
- ECharts 5.x（可视化）

## 目录结构

```
spc-monitor/
├── src/
│   ├── models.py        # 数据模型
│   ├── data_loader.py   # CSV数据导入器
│   ├── spc_engine.py    # SPC计算引擎
│   ├── alert_store.py   # 告警历史存储
│   ├── dashboard.py     # HTML仪表盘生成器
│   └── cli.py           # CLI主程序
├── templates/
│   └── spc_chart.html   # ECharts控制图模板
├── data/
│   └── sample_data.csv  # 示例数据集
├── .gitignore
├── requirements.txt
└── README.md
```

## 快速开始

### 安装

```bash
# 安装项目及依赖
pip install -e .

# 或仅安装运行时依赖
pip install rich click pandas scipy jinja2
```

### 数据导入

```bash
# 导入示例数据
spc-monitor import-data data/sample_data.csv

# 导入Excel多Sheet数据
spc-monitor import-data data/sample_data.xlsx --sheet "AMI"

# 使用自定义基线
spc-monitor import-data data/sample_data.csv --use-custom-baseline
```

**预期输出示例：**
```
┌─────────────────────┬────────┐
│ 项目                │ 数值   │
├─────────────────────┼────────┤
│ 成功导入病种-指标组合│ 24     │
│ SPC告警数           │ 5      │
│ 阈值告警数          │ 0      │
│ 告警总数            │ 5      │
│ 基线模式            │ 自动计算│
└─────────────────────┴────────┘
```

### 查询告警

```bash
# 查看所有告警
spc-monitor alerts

# 按病种筛选
spc-monitor alerts --disease AMI

# 按严重程度筛选
spc-monitor alerts --severity critical

# 按时间范围筛选
spc-monitor alerts --start-date 2026-01 --end-date 2026-03

# 分页查询
spc-monitor alerts --page 2 --limit 10
```

**预期输出示例：**
```
第 1/3 页，共 45 条记录（显示 1-20 条）
┌──────────┬────────┬────────────┬──────────┬────────────┬────────────────────────────────────┐
│ 日期     │ 病种   │ 指标       │ 类型     │ 严重程度   │ 消息                               │
├──────────┼────────┼────────────┼──────────┼────────────┼────────────────────────────────────┤
│ 2026-03  │ AMI    │ avg_cost   │ WE-Rule-1 │ critical   │ 数据点超出控制限（值=12500，...   │
│ 2026-04  │ CHF    │ mortality_ │ WE-Rule-2 │ warning    │ 连续9点在中心线同一侧（2026-04... │
└──────────┴────────┴────────────┴──────────┴────────────┴────────────────────────────────────┘
```

### 查看病种列表

```bash
# 查看所有病种
spc-monitor list-diseases

# 按指标过滤
spc-monitor list-diseases --metric avg_length_of_stay
```

### 汇总统计

```bash
spc-monitor summary
```

### 重新计算

```bash
# 重新导入并计算（会清空旧告警）
spc-monitor recalculate data/sample_data.csv
```

### 导出报告

```bash
# 导出告警为CSV
spc-monitor export-report alerts_2026.csv --format csv

# 导出为JSON（暂未实现）
spc-monitor export-report alerts_2026.json --format json
```

### 生成仪表盘

```bash
# 生成HTML仪表盘并自动打开浏览器
spc-monitor dashboard

# 生成到指定路径但不打开
spc-monitor dashboard --output my_dashboard.html --no-open

# 生成仪表盘并导出PDF
spc-monitor dashboard --export-pdf report.pdf
```

## 仪表盘预览

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    单病种SPC实时监控仪表盘                               │
├─────────────────────────────────────────────────────────────────────────┤
│  [AMI] [CHF] [Stroke] [COPD] [Diabetes] [Pneumonia]   ▼ 指标选择       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│    12.5 ┤                           ─ ─ ─ ─ UCL                        │
│        ┤                      ●                                          │
│    11.0 ┤            ──●───                        ──── CL              │
│        ┤     ────●───                                                 │
│     9.5 ┤                  ────                                         │
│        ┤                         ─ ─ ─ LCL                              │
│     8.0 ┼────────────────────────────────────────────────────────────  │
│        │  06  07  08  09  10  11  12  01  02  03  04  05               │
│                                                                         │
├─────────────────────────────────────────────────────────────────────────┤
│  ⚠️ 告警列表                                          🔔 共 5 条告警    │
├─────────────────────────────────────────────────────────────────────────┤
│  [CRITICAL] AMI avg_cost  2026-03 超UCL (12500 > 11800)              │
│  [WARNING]   CHF mortality 2026-04 连续9点偏向上侧                    │
│  [INFO]      Stroke pre_op  2026-05 连续15点在C区内                   │
└─────────────────────────────────────────────────────────────────────────┘
```

### 自定义阈值设置

```bash
# 查看阈值配置示例
spc-monitor set-threshold --disease AMI --metric avg_cost --critical 15000 --warning 13000
```

## FAQ常见问题

**Q: 提示"暂无已导入的数据"怎么办？**
A: 先执行 `spc-monitor import-data data/sample_data.csv` 导入数据。

**Q: 如何添加新的病种数据？**
A: 按 sample_data.csv 格式准备CSV文件，字段：date, disease_code, disease_name, avg_length_of_stay, pre_op_los, avg_cost, mortality_rate。

**Q: SPC告警和阈值告警有什么区别？**
A: SPC告警基于统计过程控制规则（Western Electric Rules）自动计算；阈值告警需要配置 `config/alert_thresholds.yaml`。

**Q: 仪表盘在移动端显示效果如何？**
A: 仪表盘采用响应式设计，支持 iPad/手机端查看，但建议在桌面端进行数据分析。

**Q: 如何处理大量数据（>10000条）？**
A: 使用 `--limit` 参数分页查询告警；SPC引擎已进行向量化优化，计算性能良好。

**Q: PDF导出失败怎么办？**
A: 确保已安装 playwright：`pip install playwright && playwright install`

**Q: 自定义基线如何使用？**
A: CSV文件需包含 ucl, lcl, cl 三列，执行时加 `--use-custom-baseline` 参数。

**Q: 如何在CI/CD流程中使用？**
A: 建议使用 `--no-open` 参数生成仪表盘，配合 `--export-pdf` 导出报告用于自动化归档。

## SPC算法说明

### X̄-R控制图计算公式

**基本统计量：**
- **X̄（总体均值）**：所有子组均值的算术平均
  ```
  X̄ = ΣX̄ᵢ / k  （k为子组数量）
  ```
- **R̄（平均极差）**：所有子组极差的算术平均
  ```
  R̄ = ΣRᵢ / k  （Rᵢ = max(Xᵢ) - min(Xᵢ)）
  ```

**控制限计算：**
- **UCL（上限）**：UCL = CL + A2 × R̄
- **LCL（下限）**：LCL = CL - A2 × R̄
- **CL（中心线）**：CL = X̄

**标准差估计：**
```
σ = R̄ / d₂
```

其中 d₂ 为样本量为 n 时的系数（见下表）。

### A2系数表（子组大小 n → A2）

| n | A2   | d₂   | D3  | D4   |
|---|------|------|-----|------|
| 2 | 0.577| 1.128| 0   | 3.267|
| 3 | 0.404| 1.693| 0   | 2.574|
| 4 | 0.273| 2.059| 0   | 2.282|
| 5 | 0.223| 2.326| 0   | 2.114|
| 6 | 0.177| 2.534| 0   | 2.004|
| 7 | 0.153| 2.704| 0   | 1.924|
| 8 | 0.134| 2.847| 0   | 1.864|
| 9 | 0.119| 2.970| 0   | 1.816|
| 10| 0.106| 3.078| 0   | 1.777|

### Western Electric Rules（8条告警规则）

| 规则 | 描述 | 严重程度 | 判断条件 |
|------|------|----------|----------|
| 1 | 1个点超出UCL或LCL | critical | value > UCL 或 value < LCL |
| 2 | 连续9点在中心线同一侧 | warning | 连续9点满足 all > CL 或 all < CL |
| 3 | 连续6点递增或递减 | warning | 连续6点单调递增/递减 |
| 4 | 连续14点交替上下 | warning | 连续14点围绕CL交替 |
| 5 | 连续2点中有1点在A区外 | warning | 2点中至少1点在3σ外 |
| 6 | 连续4点中有3点在B区外 | warning | 4点中至少3点在2σ外 |
| 7 | 连续15点在C区内 | info | 连续15点都在1σ内（过度调整） |
| 8 | 连续8点在C区外 | info | 连续8点都在1σ外 |

**σ区域划分：**
- A区（3σ）：CL ± 3σ 以外
- B区（2σ）：CL ± 2σ 至 CL ± 3σ 之间
- C区（1σ）：CL ± 1σ 至 CL ± 2σ 之间

### 控制图类型选择

根据指标类型选择合适的控制图：

| 控制图类型 | 适用场景 | 指标示例 | 数据要求 |
|-----------|---------|---------|---------|
| **X̄-R控制图** | 计量型数据（连续值） | 平均住院日、均次费用 | 连续型数据，可分组 |
| **p-chart** | 比例型数据（比率/百分比） | 死亡率、并发症发生率 | 每个时间点需提供样本量n |
| **c-chart** | 计数型数据（事件次数） | 手术不良事件数、再入院次数 | 事件服从泊松分布 |

**使用示例：**

```bash
# 使用X̄-R控制图（默认，适用于计量型指标）
spc-monitor import-data data/sample_data.csv --chart-type xbar_r

# 使用p-chart（适用于死亡率等比例型指标）
# 需要通过 --sample-size 指定每个时间点的样本量
spc-monitor import-data data/sample_data.csv --chart-type p_chart --sample-size 500

# 使用c-chart（适用于并发症数量等计数型指标）
spc-monitor import-data data/sample_data.csv --chart-type c_chart
```

**p-chart 计算公式：**
- p̄（平均比例）：所有时间点比例的均值
- UCL = p̄ + 3 × √(p̄ × (1 - p̄) / n)
- LCL = max(0, p̄ - 3 × √(p̄ × (1 - p̄) / n))
- CL = p̄

**c-chart 计算公式：**
- c̄（平均计数）：所有时间点计数的均值
- UCL = c̄ + 3 × √c̄
- LCL = max(0, c̄ - 3 × √c̄)
- CL = c̄

---

## 技术架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI 交互层                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │import-   │ │ list-    │ │ alerts   │ │summary   │ │dashboard │ │
│  │data      │ │diseases  │ │          │ │          │ │          │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ │
└───────┼────────────┼───────────┼───────────┼───────────┼────────┘
        │            │           │           │           │
┌───────┴────────────┴───────────┴───────────┴───────────┴────────┐
│                        业务逻辑层                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │  CSVDataLoader  │  │   SPCEngine     │  │  AlertEngine    │   │
│  │  数据导入解析    │  │  SPC计算/向量化 │  │  告警规则检测   │   │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘   │
└───────────┼───────────────────┼──────────────────┼────────────┘
            │                   │                  │
┌───────────┴───────────────────┴──────────────────┴────────────┐
│                         数据层                                  │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│  │ MetricPoint     │  │  SPCResult      │  │  AlertStore     │   │
│  │ 病种指标数据点   │  │  SPC计算结果    │  │  SQLite存储     │   │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
            │                   │                  │
┌───────────┴───────────────────┴──────────────────┴────────────┐
│                      可视化层                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │            DashboardGenerator + ECharts                  │   │
│  │                  HTML仪表盘生成                          │   │
│  └─────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

### 核心模块说明

| 模块 | 文件 | 职责 |
|------|------|------|
| models | `src/models.py` | 数据模型定义（MetricPoint、SPCResult、AlertRecord等） |
| data_loader | `src/data_loader.py` | CSV/Excel数据导入、字段映射、数据校验 |
| spc_engine | `src/spc_engine.py` | X̄-R控制图计算、Western Electric Rules检测 |
| alert_store | `src/alert_store.py` | SQLite告警存储、分页查询、CSV导出 |
| dashboard | `src/dashboard.py` | HTML仪表盘生成、ECharts图表渲染 |
| cli | `src/cli.py` | Click CLI框架、各子命令实现 |

### 数据流向

```
CSV/Excel文件
    ↓
CSVDataLoader.load_from_csv() / load_from_excel()
    ↓
List[DiseaseMetricSeries]
    ↓
SPCEngine.calculate_xbar_r_chart_vectorized()
    ↓
SPCResult (xbar, rbar, ucl, lcl, cl)
    ↓
SPCEngine.check_western_electric_rules_vectorized()
    ↓
List[AlertRecord]
    ↓
AlertStore.save_alert()
    ↓
SQLite数据库 / HTML仪表盘 / Rich CLI输出
```

---

## 扩展指南

### 添加新的指标类型

1. **修改数据模型**（`src/models.py`）：
```python
class MetricPoint(BaseModel):
    date: str
    value: float
    # 可选：添加自定义字段
    custom_field: Optional[str] = None
```

2. **更新数据加载器**（`src/data_loader.py`）：
```python
# 在 load_from_csv() 中添加新字段支持
ALLOWED_METRICS = [
    'avg_length_of_stay',
    'pre_op_los',
    'avg_cost',
    'mortality_rate',
    'your_new_metric'  # 添加新指标
]
```

3. **更新CLI命令**（`src/cli.py`）：
```python
@click.option('--metric', help='指标名称', type=click.Choice(ALLOWED_METRICS))
```

### 支持其他控制图类型

如需支持 p-chart（比例型指标）或 c-chart（计数型指标），可在 `spc_engine.py` 中添加：

```python
def calculate_p_chart(self, data_points: List[MetricPoint], n: int) -> SPCResult:
    """p-chart 用于比例型指标（如死亡率）"""
    # 实现 p-chart 计算逻辑
    pass

def calculate_c_chart(self, data_points: List[MetricPoint]) -> SPCResult:
    """c-chart 用于计数型指标（如并发症数）"""
    # 实现 c-chart 计算逻辑
    pass
```

### 添加新的数据源

实现新的数据加载器类：

```python
class JSONDataLoader:
    """JSON格式数据导入器"""
    def load_from_json(self, filepath: str) -> List[DiseaseMetricSeries]:
        # 实现JSON解析逻辑
        pass
```

---

## 配置文件格式

### alert_thresholds.yaml（自定义告警阈值）

```yaml
# 病种级别阈值配置
disease_thresholds:
  AMI:
    avg_cost:
      critical: 15000
      warning: 13000
    mortality_rate:
      critical: 0.08
      warning: 0.05
  CHF:
    avg_cost:
      critical: 12000
      warning: 10000

# 全局阈值（当病种未配置时使用）
global_thresholds:
  avg_length_of_stay:
    critical: 15
    warning: 12
  pre_op_los:
    critical: 5
    warning: 3
```

### webhook.yaml（告警推送配置）

```yaml
webhook:
  enabled: true
  url: "https://oapi.dingtalk.com/robot/send?access_token=xxx"
  type: "dingtalk"  # 支持: dingtalk, wecom, feishu

  # 消息模板
  template: |
    【SPC告警】{disease_code} - {metric_name}
    告警类型：{alert_type}
    严重程度：{severity}
    消息：{message}
    时间：{date}
```

### 数据文件格式

**CSV格式要求：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| date | string | 是 | 日期，格式 YYYY-MM 或 YYYY-MM-DD |
| disease_code | string | 是 | 病种代码（如AMI、CHF） |
| disease_name | string | 是 | 病种名称（如急性心肌梗死） |
| avg_length_of_stay | float | 否 | 平均住院日 |
| pre_op_los | float | 否 | 术前平均住院日 |
| avg_cost | float | 否 | 均次费用 |
| mortality_rate | float | 否 | 死亡率 |
| ucl | float | 否 | 自定义上限（配合--use-custom-baseline） |
| lcl | float | 否 | 自定义下限（配合--use-custom-baseline） |
| cl | float | 否 | 自定义中心线（配合--use-custom-baseline） |

**Excel多Sheet格式：**

- 每个Sheet对应一个病种
- Sheet名称建议使用病种代码（如"AMI"、"CHF"）
- 列标题与CSV格式相同

---

## 使用场景

- **质控办**：实时监控单病种质量指标，提前发现系统性下滑
- **医务科**：追踪重点病种治疗效果，支持临床路径优化
- **医保办**：监控均次费用异常，配合DRG/DIP付费改革
- **院领导**：掌握全院病种质量态势，支撑管理决策

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |

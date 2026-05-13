"""测试CSV数据加载器"""
import os
import pytest
import tempfile
from src.data_loader import CSVDataLoader


class TestCSVDataLoader:
    """测试 CSVDataLoader 类"""

    def test_load_from_csv_basic(self):
        """测试基本CSV加载"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,pre_op_los,avg_cost,mortality_rate
2026-01,AMI,急性心肌梗死,8.5,2.1,25000,0.05
2026-02,AMI,急性心肌梗死,9.0,2.3,26000,0.04
2026-03,AMI,急性心肌梗死,8.8,2.2,25500,0.045
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)

            assert len(series_list) == 4  # 4个指标
            # 找到 avg_length_of_stay 序列
            ami_los = None
            for s in series_list:
                if s.metric_name == "avg_length_of_stay" and s.disease_code == "AMI":
                    ami_los = s
                    break
            assert ami_los is not None
            assert ami_los.disease_name == "急性心肌梗死"
            assert len(ami_los.data_points) == 3
            assert ami_los.data_points[0].value == 8.5
            assert ami_los.data_points[1].value == 9.0
            assert ami_los.data_points[2].value == 8.8
        finally:
            os.unlink(temp_path)

    def test_load_from_csv_missing_fields(self):
        """测试CSV中缺少字段"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay
2026-01,AMI,急性心肌梗死,8.5
2026-02,AMI,急性心肌梗死,9.0
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)

            # 只有 avg_length_of_stay 序列
            assert len(series_list) == 1
            assert series_list[0].metric_name == "avg_length_of_stay"
        finally:
            os.unlink(temp_path)

    def test_load_from_csv_invalid_date(self):
        """测试无效日期被跳过"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay
invalid-date,AMI,急性心肌梗死,8.5
2026-01,AMI,急性心肌梗死,9.0
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)

            # 只有一条有效记录
            assert len(series_list) == 1
            assert len(series_list[0].data_points) == 1
            assert series_list[0].data_points[0].date == "2026-01"
        finally:
            os.unlink(temp_path)

    def test_load_from_csv_with_custom_baseline(self):
        """测试带自定义基线的CSV加载"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,ucl,lcl,cl
2026-01,AMI,急性心肌梗死,8.5,12.0,6.0,9.0
2026-02,AMI,急性心肌梗死,9.0,12.0,6.0,9.0
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)

            assert len(series_list) == 1
            series = series_list[0]
            assert series.has_custom_baseline() is True
            baseline = series.get_custom_baseline()
            assert baseline["ucl"] == 12.0
            assert baseline["lcl"] == 6.0
            assert baseline["cl"] == 9.0
        finally:
            os.unlink(temp_path)

    def test_load_auto_detect_csv(self):
        """测试自动识别CSV文件"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay
2026-01,AMI,急性心肌梗死,8.5
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load(temp_path)
            assert len(series_list) == 1
        finally:
            os.unlink(temp_path)

    def test_get_series(self):
        """测试获取指定序列"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,avg_cost
2026-01,AMI,急性心肌梗死,8.5,25000
2026-02,AMI,急性心肌梗死,9.0,26000
2026-01,CHF,心力衰竭,7.5,20000
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            loader.load_from_csv(temp_path)

            ami_los = loader.get_series("AMI", "avg_length_of_stay")
            assert ami_los is not None
            assert ami_los.disease_code == "AMI"
            assert ami_los.metric_name == "avg_length_of_stay"

            chf_cost = loader.get_series("CHF", "avg_cost")
            assert chf_cost is not None
            assert chf_cost.disease_code == "CHF"

            not_exist = loader.get_series("XXX", "YYY")
            assert not_exist is None
        finally:
            os.unlink(temp_path)

    def test_get_all_diseases(self):
        """测试获取所有病种"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,avg_cost
2026-01,AMI,急性心肌梗死,8.5,25000
2026-02,AMI,急性心肌梗死,9.0,26000
2026-01,CHF,心力衰竭,7.5,20000
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            loader.load_from_csv(temp_path)

            diseases = loader.get_all_diseases()
            assert len(diseases) == 2

            ami = next(d for d in diseases if d["disease_code"] == "AMI")
            assert ami["disease_name"] == "急性心肌梗死"
            assert ami["metric_count"] == 2  # avg_length_of_stay 和 avg_cost
            assert ami["latest_date"] == "2026-02"
        finally:
            os.unlink(temp_path)

    def test_load_empty_csv(self):
        """测试加载空CSV文件"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)
            assert len(series_list) == 0
        finally:
            os.unlink(temp_path)

    def test_load_with_invalid_metric_value(self):
        """测试跳过无效的指标值"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,avg_cost
2026-01,AMI,急性心肌梗死,invalid,25000
2026-02,AMI,急性心肌梗死,8.5,not_a_number
2026-03,AMI,急性心肌梗死,9.0,26000
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)
            # 2026-01的avg_cost=25000和2026-03的avg_cost=26000是有效数值
            # 2026-02的avg_cost=not_a_number是无效的
            ami_cost = loader.get_series("AMI", "avg_cost")
            assert ami_cost is not None
            assert len(ami_cost.data_points) == 2
            assert ami_cost.data_points[0].value == 25000
            assert ami_cost.data_points[1].value == 26000

            # 对于avg_length_of_stay，只有2026-02和2026-03是有效数值
            ami_los = loader.get_series("AMI", "avg_length_of_stay")
            assert ami_los is not None
            assert len(ami_los.data_points) == 2
            assert ami_los.data_points[0].value == 8.5  # 2026-02
            assert ami_los.data_points[1].value == 9.0  # 2026-03
        finally:
            os.unlink(temp_path)

    def test_load_with_invalid_baseline_value(self):
        """测试跳过无效的自定义基线值"""
        csv_content = """date,disease_code,disease_name,avg_length_of_stay,ucl,lcl,cl
2026-01,AMI,急性心肌梗死,8.5,not_float,6.0,9.0
2026-02,AMI,急性心肌梗死,9.0,12.0,not_float,9.0
2026-03,AMI,急性心肌梗死,8.8,12.0,6.0,9.0
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8-sig') as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            loader = CSVDataLoader()
            series_list = loader.load_from_csv(temp_path)
            # 只有2026-03有完整有效的自定义基线
            ami_los = loader.get_series("AMI", "avg_length_of_stay")
            assert ami_los is not None
            # 注意：由于是按病种+指标分组，只要有一条有效数据就会创建序列
            # 但只有2026-03有完整的自定义基线
            assert len(ami_los.data_points) == 3
        finally:
            os.unlink(temp_path)


class TestExcelDataLoader:
    """测试Excel数据加载"""

    def test_load_from_excel_basic(self):
        """测试基本Excel加载"""
        import pandas as pd
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        # 创建测试Excel文件
        df = pd.DataFrame({
            "date": ["2026-01", "2026-02", "2026-03"],
            "disease_code": ["AMI", "AMI", "AMI"],
            "disease_name": ["急性心肌梗死", "急性心肌梗死", "急性心肌梗死"],
            "avg_length_of_stay": [8.5, 9.0, 8.8],
            "pre_op_los": [2.1, 2.3, 2.2],
            "avg_cost": [25000, 26000, 25500],
            "mortality_rate": [0.05, 0.04, 0.045],
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False, engine="openpyxl")

            loader = CSVDataLoader()
            series_list = loader.load_from_excel(temp_path)

            assert len(series_list) == 4  # 4个指标
            ami_los = loader.get_series("AMI", "avg_length_of_stay")
            assert ami_los is not None
            assert len(ami_los.data_points) == 3
            assert ami_los.data_points[0].value == 8.5
        finally:
            os.unlink(temp_path)

    def test_load_from_excel_with_sheet_name(self):
        """测试指定sheet名称加载"""
        import pandas as pd
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        df = pd.DataFrame({
            "date": ["2026-01", "2026-02"],
            "disease_code": ["CHF", "CHF"],
            "disease_name": ["心力衰竭", "心力衰竭"],
            "avg_length_of_stay": [7.5, 7.8],
            "pre_op_los": [1.5, 1.6],
            "avg_cost": [20000, 21000],
            "mortality_rate": [0.03, 0.035],
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
                df.to_excel(writer, sheet_name="心力衰竭数据", index=False)

            loader = CSVDataLoader()
            series_list = loader.load_from_excel(temp_path, sheet_name="心力衰竭数据")

            chf_los = loader.get_series("CHF", "avg_length_of_stay")
            assert chf_los is not None
            assert len(chf_los.data_points) == 2
        finally:
            os.unlink(temp_path)

    def test_load_auto_detect_excel(self):
        """测试自动识别Excel文件"""
        import pandas as pd
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        df = pd.DataFrame({
            "date": ["2026-01", "2026-02"],
            "disease_code": ["COPD", "COPD"],
            "disease_name": ["慢阻肺", "慢阻肺"],
            "avg_length_of_stay": [9.0, 9.2],
            "pre_op_los": [2.0, 2.1],
            "avg_cost": [18000, 18500],
            "mortality_rate": [0.04, 0.045],
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False, engine="openpyxl")

            loader = CSVDataLoader()
            series_list = loader.load(temp_path)

            assert len(series_list) == 4
        finally:
            os.unlink(temp_path)

    def test_load_from_excel_with_chinese_column_names(self):
        """测试中文列名支持"""
        import pandas as pd
        try:
            import openpyxl
        except ImportError:
            pytest.skip("openpyxl not installed")

        # 使用中文列名
        df = pd.DataFrame({
            "日期": ["2026-01", "2026-02"],
            "病种代码": ["PN", "PN"],
            "病种名称": ["肺炎", "肺炎"],
            "平均住院日": [6.5, 6.8],
            "术前住院日": [1.5, 1.6],
            "均次费用": [15000, 15500],
            "死亡率": [0.02, 0.025],
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            temp_path = f.name

        try:
            df.to_excel(temp_path, index=False, engine="openpyxl")

            loader = CSVDataLoader()
            series_list = loader.load_from_excel(temp_path)

            pn_los = loader.get_series("PN", "avg_length_of_stay")
            assert pn_los is not None
            assert len(pn_los.data_points) == 2
            assert pn_los.data_points[0].value == 6.5
        finally:
            os.unlink(temp_path)

# -*- coding: utf-8 -*-
"""
ESG Data Loader - 数据加载与预处理模块
功能：读取ESG提取结果，合并为DataFrame，处理空值，生成数据质量报告
作者：ESG Analysis System v1.0
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from project_paths import INDICATOR_FILE, PROJECT_ROOT
import warnings
warnings.filterwarnings('ignore')


class ESGDataLoader:
    """ESG数据加载器类"""
    
    def __init__(self, data_dir: str | Path = PROJECT_ROOT / "ESG_Extracted",
                 indicator_file: str | Path = INDICATOR_FILE):
        """
        初始化数据加载器
        
        Args:
            data_dir: JSON提取结果文件目录
            indicator_file: 指标体系JSON文件路径
        """
        self.data_dir = Path(data_dir)
        self.indicator_file = Path(indicator_file)
        self.master_df = None
        self.indicators = []
        
        # 维度定义
        self.dimension_map = {
            'E': 'Environment (环境)',
            'S': 'Social (社会)',
            'G': 'Governance (治理)'
        }
        
        print(f"[OK] DataLoader initialized")
        print(f"  Data directory: {self.data_dir.absolute()}")
        print(f"  Indicator file: {self.indicator_file.absolute()}")
    
    def load_indicators(self) -> Dict:
        """加载指标体系定义"""
        if not self.indicator_file.exists():
            raise FileNotFoundError(f"Indicator file not found: {self.indicator_file}")
        
        with open(self.indicator_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.indicators = data.get('indicators', [])
        print(f"\n[OK] Loaded indicator system: {len(self.indicators)} indicators")
        print(f"  E (Environment): {data.get('dimension_summary', {}).get('E', 0)}")
        print(f"  S (Social): {data.get('dimension_summary', {}).get('S', 0)}")
        print(f"  G (Governance): {data.get('dimension_summary', {}).get('G', 0)}")
        
        return data
    
    def load_all_reports(self) -> pd.DataFrame:
        """
        加载所有ESG报告JSON文件并合并为DataFrame
        
        Returns:
            合并后的DataFrame，每个指标一列
        """
        json_files = list(self.data_dir.glob("*.json"))
        
        if not json_files:
            raise FileNotFoundError(f"No JSON files found in {self.data_dir}")
        
        print(f"\n[OK][OK] Loading {len(json_files)} ESG reports...")
        
        records = []
        import re
        
        for file_path in json_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 增强元数据提取 - 从多个可能的字段获取
                meta = data.get('metadata', {})
                company = (meta.get('company_name') or meta.get('company') or 
                          data.get('company_name') or data.get('company'))
                
                year = (meta.get('report_year') or meta.get('year') or 
                       data.get('report_year') or data.get('year'))
                
                # 从文件名提取后备方案
                filename = file_path.stem
                if not company or pd.isna(company) or str(company).strip() == 'Unknown':
                    # 尝试多种文件名格式
                    # 格式1: reextracted_股票代码_年份_#ESG_公司名_其他信息
                    match = re.search(r'reextracted_\d+_\d+_#ESG_(.+?)_(.+)', filename)
                    if match:
                        company = match.group(1).replace('_', ' ')  # 替换下划线为空格
                    else:
                        # 格式2: reextracted_股票代码_年份_公司名
                        match = re.search(r'reextracted_\d+_\d+_(.+)', filename)
                        if match:
                            company = match.group(1).replace('_', ' ')
                        else:
                            # 格式3: reextracted_股票代码_年份
                            match = re.search(r'reextracted_(\d+)', filename)
                            if match:
                                company = match.group(1)
                            else:
                                # 最后的后备方案：使用文件名去掉前缀
                                company = filename.replace("reextracted_", "").replace("_", " ")
                
                if not year or pd.isna(year) or str(year).strip() == 'Unknown':
                    # 从文件名提取年份 - 寻找4位数的年份
                    # 格式: reextracted_股票代码_年份_...
                    # 年份通常是第2个数字段
                    matches = re.findall(r'\d{4}', filename)
                    if len(matches) >= 2:
                        # 第一个是股票代码，第二个是年份
                        year = matches[1]
                    elif len(matches) == 1:
                        year = matches[0]
                    else:
                        year = '2025'
                
                # 转换为字符串，确保不为空
                company = str(company) if company and str(company).strip() != 'Unknown' else filename.replace("reextracted_", "")
                year = str(year) if year and str(year).strip() != 'Unknown' else '2025'
                
                # 提取基本信息
                record = {
                    'file_name': filename,
                    'company_name': company,
                    'report_year': year,
                    'timestamp': data.get('timestamp', ''),
                    'version': data.get('version', 'v4.0')
                }
                
                # 提取各指标值
                indicators = data.get('extracted_indicators', {})
                for ind_id, ind_data in indicators.items():
                    value = ind_data.get('value')
                    # 将None、空字符串等统一转为NaN
                    if value is None or value == '' or str(value).strip() == '':
                        record[ind_id] = np.nan
                    else:
                        record[ind_id] = value
                
                # 添加元数据
                if 'extraction_stats' in data:
                    stats = data['extraction_stats']
                    record['total_indicators'] = stats.get('total_indicators', np.nan)
                    record['non_null_count'] = stats.get('non_null_count', np.nan)
                    record['coverage_rate'] = stats.get('coverage_rate', np.nan)
                    
                    # 各维度覆盖率
                    dim_breakdown = stats.get('dimension_breakdown', {})
                    for dim in ['E', 'S', 'G']:
                        if dim in dim_breakdown:
                            record[f'{dim}_coverage'] = dim_breakdown[dim].get('coverage', np.nan)
                
                records.append(record)
                
            except Exception as e:
                print(f"  [OK] Error loading {file_path.name}: {e}")
        
        # 创建DataFrame
        self.master_df = pd.DataFrame(records)
        
        print(f"  [OK] Loaded {len(records)} reports successfully")
        print(f"  [OK] DataFrame shape: {self.master_df.shape}")
        
        return self.master_df
    
    def clean_data(self) -> pd.DataFrame:
        """
        数据清理：处理空值、标准化格式
        
        Returns:
            清理后的DataFrame
        """
        if self.master_df is None:
            raise ValueError("No data loaded. Call load_all_reports() first.")
        
        print("\n[OK][OK] Cleaning data...")
        
        # 标识数值列和定性列
        numeric_cols = []
        qualitative_cols = []
        
        for col in self.master_df.columns:
            if col.startswith('E') or col.startswith('S') or col.startswith('G'):
                if self.indicators:
                    ind_id = col
                    ind_info = next((i for i in self.indicators if i['id'] == ind_id), None)
                    if ind_info and ind_info.get('type') == 'Qualitative':
                        qualitative_cols.append(col)
                    else:
                        numeric_cols.append(col)
                else:
                    numeric_cols.append(col)  # 默认为数值列
        
        # 转换数值列为float
        for col in numeric_cols:
            if col in self.master_df.columns:
                self.master_df[col] = pd.to_numeric(self.master_df[col], errors='coerce')
        
        print(f"  [OK] Identified {len(numeric_cols)} numeric columns")
        print(f"  [OK] Identified {len(qualitative_cols)} qualitative columns")
        
        return self.master_df
    
    def save_master_csv(self, filename: str = "master_data.csv") -> str:
        """
        保存主数据为CSV文件
        
        Args:
            filename: 输出文件名
        
        Returns:
            保存的文件路径
        """
        if self.master_df is None:
            raise ValueError("No data to save. Call load_all_reports() and clean_data() first.")
        
        output_path = Path(filename)
        self.master_df.to_csv(output_path, index=False, encoding='utf-8-sig')
        
        print(f"\n[OK][OK] Saved master data to: {output_path.absolute()}")
        return str(output_path)
    
    def generate_quality_report(self) -> Dict:
        """
        生成数据质量报告
        
        Returns:
            包含质量统计的字典
        """
        if self.master_df is None:
            raise ValueError("No data available. Generate data first.")
        
        print("\n[OK][OK] Generating Data Quality Report...")
        
        total_companies = len(self.master_df)
        total_indicators = len([col for col in self.master_df.columns if col.startswith(('E', 'S', 'G'))])
        
        # 计算各指标覆盖率
        indicator_coverage = {}
        for col in self.master_df.columns:
            if col.startswith(('E', 'S', 'G')):
                non_null = self.master_df[col].notna().sum()
                coverage = (non_null / total_companies) * 100
                indicator_coverage[col] = coverage
        
        # 维度统计
        e_cols = [col for col in self.master_df.columns if col.startswith('E')]
        s_cols = [col for col in self.master_df.columns if col.startswith('S')]
        g_cols = [col for col in self.master_df.columns if col.startswith('G')]
        
        e_avg_coverage = np.mean([indicator_coverage[c] for c in e_cols]) if e_cols else 0
        s_avg_coverage = np.mean([indicator_coverage[c] for c in s_cols]) if s_cols else 0
        g_avg_coverage = np.mean([indicator_coverage[c] for c in g_cols]) if g_cols else 0
        
        # 整体覆盖率（使用coverage_rate列，如果存在的话）
        if 'coverage_rate' in self.master_df.columns:
            overall_avg = self.master_df['coverage_rate'].mean()
        else:
            overall_avg = np.mean(list(indicator_coverage.values()))
        
        # 空值统计
        null_stats = {
            'total_cells': total_companies * total_indicators,
            'null_cells': self.master_df[e_cols + s_cols + g_cols].isna().sum().sum(),
            'null_percentage': (self.master_df[e_cols + s_cols + g_cols].isna().sum().sum() / 
                              (total_companies * total_indicators)) * 100
        }
        
        # 覆盖率分布
        coverage_dist = {
            'high_coverage': len([c for c in indicator_coverage.values() if c >= 80]),
            'medium_coverage': len([c for c in indicator_coverage.values() if 50 <= c < 80]),
            'low_coverage': len([c for c in indicator_coverage.values() if c < 50])
        }
        
        report = {
            'summary': {
                'total_companies': int(total_companies),
                'total_indicators': int(total_indicators),
                'overall_coverage': round(float(overall_avg), 2),
                'e_coverage': round(float(e_avg_coverage), 2),
                's_coverage': round(float(s_avg_coverage), 2),
                'g_coverage': round(float(g_avg_coverage), 2)
            },
            'null_statistics': {
                'total_cells': int(null_stats['total_cells']),
                'null_cells': int(null_stats['null_cells']),
                'null_percentage': round(float(null_stats['null_percentage']), 2)
            },
            'coverage_distribution': coverage_dist,
            'indicator_coverage': {k: float(v) for k, v in indicator_coverage.items()}
        }
        
        print(f"\n  [OK][OK] Data Quality Summary:")
        print(f"    Total Companies: {total_companies}")
        print(f"    Total Indicators: {total_indicators}")
        print(f"    Overall Coverage: {overall_avg:.2f}%")
        print(f"    E (Environment): {e_avg_coverage:.2f}%")
        print(f"    S (Social): {s_avg_coverage:.2f}%")
        print(f"    G (Governance): {g_avg_coverage:.2f}%")
        print(f"    Null Cells: {null_stats['null_cells']:,} ({null_stats['null_percentage']:.2f}%)")
        
        return report
    
    def save_quality_report(self, report: Dict, filename: str = "data_quality_report.json"):
        """保存数据质量报告到JSON文件"""
        output_path = Path(filename)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"\n[OK][OK] Saved quality report to: {output_path.absolute()}")
    
    def get_coverage_data(self) -> pd.DataFrame:
        """
        获取各公司覆盖率数据（用于可视化）
        
        Returns:
            包含公司名和各维度覆盖率的DataFrame
        """
        if self.master_df is None:
            raise ValueError("No data available")
        
        coverage_df = self.master_df[['file_name', 'company_name', 'report_year', 
                                       'coverage_rate', 'E_coverage', 'S_coverage', 'G_coverage']].copy()
        coverage_df = coverage_df.fillna(0)
        
        return coverage_df
    
    def get_dimension_data(self, dimension: str) -> pd.DataFrame:
        """
        获取指定维度的数据
        
        Args:
            dimension: 'E', 'S', or 'G'
        
        Returns:
            该维度的指标数据
        """
        if self.master_df is None:
            raise ValueError("No data available")
        
        if dimension not in ['E', 'S', 'G']:
            raise ValueError("Dimension must be 'E', 'S', or 'G'")
        
        cols = [col for col in self.master_df.columns if col.startswith(dimension)]
        return self.master_df[['file_name', 'company_name'] + cols].copy()


def main():
    """主函数：测试数据加载器"""
    loader = ESGDataLoader()
    
    # 加载数据
    loader.load_indicators()
    loader.load_all_reports()
    loader.clean_data()
    
    # 保存和报告
    loader.save_master_csv()
    report = loader.generate_quality_report()
    loader.save_quality_report(report)
    
    print("\n[OK] Data loading completed successfully!")


if __name__ == "__main__":
    main()


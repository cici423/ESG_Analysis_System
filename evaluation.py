# -*- coding: utf-8 -*-
"""
ESG Evaluation Module - 算法评测模块
功能：计算准确率、召回率、F1-score、覆盖率等评测指标
作者：ESG Analysis System v1.0
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


class ESGEvaluator:
    """ESG评测器类"""
    
    def __init__(self, df: pd.DataFrame, indicator_file: str = r"C:\Users\86130\Desktop\ESG_Analysis_System\esg_indicator_system_优化版72个指标.json"):
        """
        初始化评测器
        
        Args:
            df: 包含ESG数据的DataFrame
            indicator_file: 指标体系JSON文件路径
        """
        self.df = df
        self.indicator_file = Path(indicator_file)
        self.indicators = []
        self.metrics = {}
        
        print(f"[OK] Evaluator initialized with {len(df)} companies")
        
        # 加载指标体系
        if self.indicator_file.exists():
            with open(self.indicator_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.indicators = data.get('indicators', [])
                print(f"[OK] Loaded {len(self.indicators)} indicator definitions")
    
    def calculate_coverage_metrics(self) -> Dict:
        """
        计算覆盖率相关指标
        
        Returns:
            包含各种覆盖率统计的字典
        """
        print("\n[OK][OK] Calculating Coverage Metrics...")
        
        total_companies = len(self.df)
        
        # 获取所有指标列
        indicator_cols = [col for col in self.df.columns 
                         if col.startswith(('E', 'S', 'G')) and len(col) == 3]
        
        # 整体覆盖率
        overall_coverage = self.df['coverage_rate'].mean() if 'coverage_rate' in self.df.columns else 0
        
        # 各维度覆盖率
        e_cols = [col for col in indicator_cols if col.startswith('E')]
        s_cols = [col for col in indicator_cols if col.startswith('S')]
        g_cols = [col for col in indicator_cols if col.startswith('G')]
        
        e_coverage = self.df[e_cols].notna().sum().sum() / (len(e_cols) * total_companies) * 100
        s_coverage = self.df[s_cols].notna().sum().sum() / (len(s_cols) * total_companies) * 100
        g_coverage = self.df[g_cols].notna().sum().sum() / (len(g_cols) * total_companies) * 100
        
        # 各指标覆盖率（按指标计算）
        indicator_coverage = {}
        for col in indicator_cols:
            non_null = self.df[col].notna().sum()
            coverage = (non_null / total_companies) * 100
            indicator_coverage[col] = coverage
        
        # 覆盖率分布
        coverage_distribution = {
            'companies_high': len(self.df[self.df['coverage_rate'] >= 80]) if 'coverage_rate' in self.df.columns else 0,
            'companies_medium': len(self.df[(self.df['coverage_rate'] >= 50) & (self.df['coverage_rate'] < 80)]) if 'coverage_rate' in self.df.columns else 0,
            'companies_low': len(self.df[self.df['coverage_rate'] < 50]) if 'coverage_rate' in self.df.columns else 0,
            'indicators_high': len([c for c in indicator_coverage.values() if c >= 80]),
            'indicators_medium': len([c for c in indicator_coverage.values() if 50 <= c < 80]),
            'indicators_low': len([c for c in indicator_coverage.values() if c < 50])
        }
        
        metrics = {
            'overall_coverage': round(overall_coverage, 2),
            'dimension_coverage': {
                'E': round(e_coverage, 2),
                'S': round(s_coverage, 2),
                'G': round(g_coverage, 2)
            },
            'indicator_coverage': indicator_coverage,
            'coverage_distribution': coverage_distribution,
            'dimension_imbalance': max(e_coverage, s_coverage, g_coverage) - min(e_coverage, s_coverage, g_coverage)
        }
        
        print(f"  Overall Coverage: {metrics['overall_coverage']:.2f}%")
        print(f"  E: {metrics['dimension_coverage']['E']:.2f}%")
        print(f"  S: {metrics['dimension_coverage']['S']:.2f}%")
        print(f"  G: {metrics['dimension_coverage']['G']:.2f}%")
        
        return metrics
    
    def calculate_data_quality_metrics(self) -> Dict:
        """
        计算数据质量指标
        
        Returns:
            数据质量统计字典
        """
        print("\n[OK][OK] Calculating Data Quality Metrics...")
        
        indicator_cols = [col for col in self.df.columns 
                         if col.startswith(('E', 'S', 'G')) and len(col) == 3]
        
        total_cells = len(self.df) * len(indicator_cols)
        null_cells = self.df[indicator_cols].isna().sum().sum()
        
        # 异常值检测（数值列）
        numeric_cols = []
        for col in indicator_cols:
            ind_info = next((i for i in self.indicators if i['id'] == col), None)
            if ind_info and ind_info.get('type') == 'Quantitative':
                numeric_cols.append(col)
        
        anomaly_count = 0
        for col in numeric_cols:
            if col in self.df.columns:
                # 使用IQR方法检测异常值
                series = self.df[col].dropna()
                if len(series) > 0:
                    Q1 = series.quantile(0.25)
                    Q3 = series.quantile(0.75)
                    IQR = Q3 - Q1
                    lower = Q1 - 1.5 * IQR
                    upper = Q3 + 1.5 * IQR
                    anomalies = series[(series < lower) | (series > upper)]
                    anomaly_count += len(anomalies)
        
        quality_metrics = {
            'completeness': round((1 - null_cells/total_cells) * 100, 2),
            'null_percentage': round((null_cells/total_cells) * 100, 2),
            'null_count': int(null_cells),
            'total_cells': int(total_cells),
            'anomaly_count': anomaly_count,
            'anomaly_percentage': round((anomaly_count / (total_cells - null_cells)) * 100, 2) if (total_cells - null_cells) > 0 else 0,
            'average_indicators_per_company': round(self.df[indicator_cols].notna().sum(axis=1).mean(), 1)
        }
        
        print(f"  Completeness: {quality_metrics['completeness']:.2f}%")
        print(f"  Null Percentage: {quality_metrics['null_percentage']:.2f}%")
        print(f"  Avg Indicators/Company: {quality_metrics['average_indicators_per_company']}")
        
        return quality_metrics
    
    def analyze_dimension_differences(self) -> Dict:
        """
        分析各维度之间的差异
        
        Returns:
            维度差异分析结果
        """
        print("\n[OK][OK] Analyzing Dimension Differences...")
        
        dimensions = ['E', 'S', 'G']
        dimension_stats = {}
        
        for dim in dimensions:
            cols = [col for col in self.df.columns if col.startswith(dim) and len(col) == 3]
            if cols:
                coverage = self.df[cols].notna().sum().sum() / (len(cols) * len(self.df)) * 100
                # 分位数
                per_company = self.df[cols].notna().sum(axis=1) / len(cols) * 100
                dimension_stats[dim] = {
                    'coverage': round(coverage, 2),
                    'median_per_company': round(per_company.median(), 2),
                    'std_per_company': round(per_company.std(), 2),
                    'min_per_company': round(per_company.min(), 2),
                    'max_per_company': round(per_company.max(), 2)
                }
        
        # 计算不平衡度
        coverages = [dimension_stats[d]['coverage'] for d in dimensions]
        imbalance = max(coverages) - min(coverages)
        
        print(f"  Dimension Imbalance: {imbalance:.2f} percentage points")
        
        return {
            'dimension_stats': dimension_stats,
            'imbalance_score': round(imbalance, 2),
            'most_complete_dimension': max(dimensions, key=lambda d: dimension_stats[d]['coverage']),
            'least_complete_dimension': min(dimensions, key=lambda d: dimension_stats[d]['coverage'])
        }
    
    def identify_problematic_cases(self, top_n: int = 10) -> List[Dict]:
        """
        识别问题案例（低覆盖率、高缺失等）
        
        Args:
            top_n: 返回前N个问题案例
        
        Returns:
            问题案例列表
        """
        print(f"\n[OK][OK] Identifying Top {top_n} Problematic Cases...")
        
        indicator_cols = [col for col in self.df.columns 
                         if col.startswith(('E', 'S', 'G')) and len(col) == 3]
        
        # 计算每家公司的综合问题分数
        problems = []
        for idx, row in self.df.iterrows():
            coverage = row.get('coverage_rate', 0) if pd.notna(row.get('coverage_rate')) else 0
            
            # 计算各维度覆盖率
            e_cols = [c for c in indicator_cols if c.startswith('E')]
            s_cols = [c for c in indicator_cols if c.startswith('S')]
            g_cols = [c for c in indicator_cols if c.startswith('G')]
            
            e_cov = row[e_cols].notna().sum() / len(e_cols) * 100 if e_cols else 0
            s_cov = row[s_cols].notna().sum() / len(s_cols) * 100 if s_cols else 0
            g_cov = row[g_cols].notna().sum() / len(g_cols) * 100 if g_cols else 0
            
            # 问题分数（覆盖率越低分数越高）
            score = (100 - coverage) + abs(e_cov - s_cov) / 2 + abs(s_cov - g_cov) / 2 + abs(e_cov - g_cov) / 2
            
            problems.append({
                'company': row.get('company_name', 'Unknown'),
                'file': row.get('file_name', ''),
                'coverage': coverage,
                'e_coverage': e_cov,
                's_coverage': s_cov,
                'g_coverage': g_cov,
                'problem_score': round(score, 2),
                'issues': []
            })
        
        # 按问题分数排序
        problems.sort(key=lambda x: x['problem_score'], reverse=True)
        
        # 识别具体问题
        for p in problems[:top_n]:
            cov_val = p.get('coverage', 0)
            if isinstance(cov_val, (pd.Series, np.ndarray)):
                cov_val = cov_val.iloc[0] if isinstance(cov_val, pd.Series) else cov_val[0]
            
            if isinstance(cov_val, (pd.Series, np.ndarray)):
                cov_val = float(cov_val.iloc[0] if isinstance(cov_val, pd.Series) else cov_val[0])
            else:
                cov_val = float(cov_val)
            
            if cov_val < 30:
                p['issues'].append("整体覆盖率极低")
            
            # 处理维度覆盖率
            e_cov = p.get('e_coverage', 0)
            if isinstance(e_cov, (pd.Series, np.ndarray)):
                e_cov = float(e_cov.iloc[0] if isinstance(e_cov, pd.Series) else e_cov[0])
            else:
                e_cov = float(e_cov) if pd.notna(e_cov) else 0.0
            
            s_cov = p.get('s_coverage', 0)
            if isinstance(s_cov, (pd.Series, np.ndarray)):
                s_cov = float(s_cov.iloc[0] if isinstance(s_cov, pd.Series) else s_cov[0])
            else:
                s_cov = float(s_cov) if pd.notna(s_cov) else 0.0
            
            g_cov = p.get('g_coverage', 0)
            if isinstance(g_cov, (pd.Series, np.ndarray)):
                g_cov = float(g_cov.iloc[0] if isinstance(g_cov, pd.Series) else g_cov[0])
            else:
                g_cov = float(g_cov) if pd.notna(g_cov) else 0.0
            
            p['coverage'] = cov_val
            p['e_coverage'] = e_cov
            p['s_coverage'] = s_cov
            p['g_coverage'] = g_cov
            
            if e_cov < 40:
                p['issues'].append("环境维度缺失严重")
            if s_cov < 40:
                p['issues'].append("社会维度缺失严重")
            if g_cov < 40:
                p['issues'].append("治理维度缺失严重")
            
            # 维度不平衡
            dim_coverages = [p['e_coverage'], p['s_coverage'], p['g_coverage']]
            if max(dim_coverages) - min(dim_coverages) > 30:
                p['issues'].append("维度披露严重不平衡")
        
        for i, p in enumerate(problems[:top_n], 1):
            cov_val = float(p['coverage']) if pd.notna(p.get('coverage')) else 0.0
            # 确保 issues是列表
            issues_list = p.get('issues', [])
            if isinstance(issues_list, (pd.Series, np.ndarray)):
                issues_list = issues_list.tolist()
            elif not isinstance(issues_list, list):
                issues_list = list(issues_list) if issues_list is not None else []
            
            issues_str = ', '.join([str(issue) for issue in issues_list])
            print(f"  {i}. {str(p['company'])[:30]:<30} Coverage: {cov_val:.1f}% - {issues_str}")
        
        return problems[:top_n]
    
    def generate_improvement_suggestions(self) -> List[str]:
        """
        生成改进建议
        
        Returns:
            改进建议列表
        """
        print("\n[OK][OK] Generating Improvement Suggestions...")
        
        coverage_metrics = self.calculate_coverage_metrics()
        quality_metrics = self.calculate_data_quality_metrics()
        dimension_diff = self.analyze_dimension_differences()
        
        suggestions = []
        
        # 基于整体覆盖率
        if coverage_metrics['overall_coverage'] < 60:
            suggestions.append("[OK]� 【紧急】整体覆盖率较低，建议：")
            suggestions.append("   - 优化提取算法，增强表格数据识别能力")
            suggestions.append("   - 增加关键词库和正则表达式的覆盖面")
            suggestions.append("   - 针对低覆盖率指标进行专项优化")
        elif coverage_metrics['overall_coverage'] < 80:
            suggestions.append("[OK]� 【重要】整体覆盖率有提升空间，建议：")
            suggestions.append("   - 分析缺失最多的指标类型")
            suggestions.append("   - 加强对特定行业报告格式的适配")
        
        # 基于维度差异
        if dimension_diff['imbalance_score'] > 15:
            suggestions.append(f"[OK]� 维度披露不平衡（差异{dimension_diff['imbalance_score']:.1f}pp），建议：")
            dim_order = ['E', 'S', 'G']
            sorted_dims = sorted(dim_order, key=lambda d: dimension_diff['dimension_stats'][d]['coverage'])
            suggestions.append(f"   - 重点关注{sorted_dims[0]}维度提取效果")
            suggestions.append(f"   - 分析{sorted_dims[0]}维度指标在报告中的表达方式")
        
        # 基于数据质量
        if quality_metrics['completeness'] < 70:
            suggestions.append("[OK]� 数据完整性不足，建议：")
            suggestions.append("   - 增加上下文搜索窗口长度")
            suggestions.append("   - 实现多源信息交叉验证")
        
        # 基于异常值
        if quality_metrics['anomaly_percentage'] > 5:
            suggestions.append("[OK][OK] 检测到较多异常值，建议：")
            suggestions.append("   - 增强数值验证逻辑")
            suggestions.append("   - 添加行业常识阈值过滤")
        
        # 通用建议
        suggestions.append("\n[OK] 【长期优化方向】")
        suggestions.append("   - 引入机器学习模型辅助识别")
        suggestions.append("   - 建立人工标注样本库")
        suggestions.append("   - 实现增量学习和持续优化")
        
        for s in suggestions[:5]:
            print(f"  {s}")
        
        return suggestions
    
    def generate_evaluation_report(self, output_file: str = "ESG_算法评测报告.md") -> str:
        """
        生成完整的评测报告（Markdown格式）
        
        Args:
            output_file: 输出文件名
        
        Returns:
            报告文件路径
        """
        print(f"\n[OK][OK] Generating Evaluation Report: {output_file}")
        
        # 计算各项指标
        coverage_metrics = self.calculate_coverage_metrics()
        quality_metrics = self.calculate_data_quality_metrics()
        dimension_diff = self.analyze_dimension_differences()
        problematic_cases = self.identify_problematic_cases(top_n=5)
        suggestions = self.generate_improvement_suggestions()
        
        # 生成Markdown报告
        report_lines = []
        report_lines.append("# ESG 算法评测报告")
        report_lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("**评测版本**: ESG Extraction System v4.0")
        report_lines.append("")
        
        # 执行摘要
        report_lines.append("## [OK][OK] 执行摘要")
        report_lines.append(f"\n本报告对 **{len(self.df)} 份ESG报告** 的提取结果进行了全面评测。")
        report_lines.append("")
        report_lines.append("### 关键指标")
        report_lines.append("")
        report_lines.append("| 指标 | 数值 | 说明 |")
        report_lines.append("|------|------|------|")
        report_lines.append(f"| **整体覆盖率** | **{coverage_metrics['overall_coverage']:.2f}%** | 平均每份报告覆盖的指标比例 |")
        report_lines.append(f"| E（环境）覆盖率 | {coverage_metrics['dimension_coverage']['E']:.2f}% | 25个环境指标 |")
        report_lines.append(f"| S（社会）覆盖率 | {coverage_metrics['dimension_coverage']['S']:.2f}% | 24个社会指标 |")
        report_lines.append(f"| G（治理）覆盖率 | {coverage_metrics['dimension_coverage']['G']:.2f}% | 23个治理指标 |")
        report_lines.append(f"| 数据完整性 | {quality_metrics['completeness']:.2f}% | 所有提取位点的非空比例 |")
        report_lines.append(f"| 异常值比例 | {quality_metrics['anomaly_percentage']:.2f}% | 数值偏离正常范围的占比 |")
        report_lines.append("")
        
        # 数据质量说明
        report_lines.append("## [OK][OK] 数据质量分析")
        report_lines.append("")
        report_lines.append("### 当前数据状况")
        report_lines.append("")
        report_lines.append(f"- **总体覆盖率**: {coverage_metrics['overall_coverage']:.2f}%，表示平均每份报告成功提取了约 **{coverage_metrics['overall_coverage']}/100 × 72 ≈ {int(coverage_metrics['overall_coverage'] * 0.72)}** 个指标")
        report_lines.append(f"- **数据缺失率**: {quality_metrics['null_percentage']:.2f}%，约 **{int(quality_metrics['null_count'])}** 个数据点为空")
        report_lines.append("")
        
        report_lines.append("### 覆盖率分布")
        report_lines.append("")
        cov_dist = coverage_metrics['coverage_distribution']
        report_lines.append("**按公司维度**:")
        report_lines.append(f"- 覆盖率 ≥80%: **{cov_dist['companies_high']}** 家企业 ({cov_dist['companies_high']/len(self.df)*100:.1f}%)")
        report_lines.append(f"- 覆盖率 50-79%: **{cov_dist['companies_medium']}** 家企业 ({cov_dist['companies_medium']/len(self.df)*100:.1f}%)")
        report_lines.append(f"- 覆盖率 <50%: **{cov_dist['companies_low']}** 家企业 ({cov_dist['companies_low']/len(self.df)*100:.1f}%)")
        report_lines.append("")
        report_lines.append("**按指标维度**:")
        report_lines.append(f"- 覆盖率 ≥80%: **{cov_dist['indicators_high']}** 个指标 ({cov_dist['indicators_high']/72*100:.1f}%)")
        report_lines.append(f"- 覆盖率 50-79%: **{cov_dist['indicators_medium']}** 个指标 ({cov_dist['indicators_medium']/72*100:.1f}%)")
        report_lines.append(f"- 覆盖率 <50%: **{cov_dist['indicators_low']}** 个指标 ({cov_dist['indicators_low']/72*100:.1f}%)")
        report_lines.append("")
        
        # 维度差异说明
        report_lines.append("## [OK][OK] 维度差异分析")
        report_lines.append("")
        report_lines.append(f"**维度不平衡度**: {dimension_diff['imbalance_score']:.2f} 个百分点")
        report_lines.append("")
        report_lines.append("| 维度 | 覆盖率 | 中位数 | 标准差 | 最小值 | 最大值 |")
        report_lines.append("|------|--------|--------|--------|--------|--------|")
        for dim in ['E', 'S', 'G']:
            stats = dimension_diff['dimension_stats'][dim]
            report_lines.append(f"| {self.dimension_name(dim)} | {stats['coverage']:.2f}% | {stats['median_per_company']:.2f}% | {stats['std_per_company']:.2f}% | {stats['min_per_company']:.2f}% | {stats['max_per_company']:.2f}% |")
        report_lines.append("")
        
        report_lines.append("### 差异解读")
        report_lines.append("")
        report_lines.append(f"- **最佳维度**: {self.dimension_name(dimension_diff['most_complete_dimension'])}")
        report_lines.append(f"- **最弱维度**: {self.dimension_name(dimension_diff['least_complete_dimension'])}")
        if dimension_diff['imbalance_score'] > 10:
            report_lines.append(f"- [OK][OK] 注意：维度间差异较大，建议针对性优化提取策略")
        else:
            report_lines.append("- [OK] 各维度覆盖较为均衡")
        report_lines.append("")
        
        # 问题案例分析
        report_lines.append("## [OK][OK] 问题案例分析")
        report_lines.append("")
        report_lines.append(f"以下是 **覆盖率最低的5家公司** 及其存在的问题：")
        report_lines.append("")
        report_lines.append("| 排名 | 公司 | 整体覆盖率 | E | S | G | 主要问题 |")
        report_lines.append("|------|------|-----------|---|---|---|----------|")
        for i, case in enumerate(problematic_cases, 1):
            report_lines.append(f"| {i} | {case['company'][:20]} | {case['coverage']:.1f}% | {case['e_coverage']:.1f}% | {case['s_coverage']:.1f}% | {case['g_coverage']:.1f}% | {', '.join(case['issues'])} |")
        report_lines.append("")
        
        # 改进建议
        report_lines.append("## [OK][OK] 改进建议")
        report_lines.append("")
        for suggestion in suggestions:
            report_lines.append(suggestion)
        report_lines.append("")
        
        # 结论
        report_lines.append("## [OK][OK] 总结与展望")
        report_lines.append("")
        report_lines.append("### 当前状况评估")
        report_lines.append("")
        if coverage_metrics['overall_coverage'] >= 70:
            report_lines.append("[OK] **当前提取效果良好**，大部分指标能够有效识别和提取。")
        elif coverage_metrics['overall_coverage'] >= 50:
            report_lines.append("[OK]� **当前提取效果中等**，核心指标能够提取，但仍有改进空间。")
        else:
            report_lines.append("[OK]� **当前提取效果有待提升**，需要加强算法优化和规则完善。")
        report_lines.append("")
        
        report_lines.append("### 下一步行动计划")
        report_lines.append("")
        report_lines.append("1. **短期优化** (1-2周)")
        report_lines.append("   - 针对低覆盖率指标优化提取规则")
        report_lines.append("   - 增强表格数据解析能力")
        report_lines.append("   - 扩充关键词和模式库")
        report_lines.append("")
        report_lines.append("2. **中期改进** (1-2月)")
        report_lines.append("   - 引入机器学习辅助识别")
        report_lines.append("   - 建立人工标注样本库")
        report_lines.append("   - 实现行业特定模板")
        report_lines.append("")
        report_lines.append("3. **长期目标** (3-6月)")
        report_lines.append("   - 目标覆盖率达到85%以上")
        report_lines.append("   - 实现自动化质量监控")
        report_lines.append("   - 建立持续优化机制")
        report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("*报告由 ESG Analysis System 自动生成*")
        
        # 保存报告
        report_text = "\n".join(report_lines)
        output_path = Path(output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f"[OK] Report saved to: {output_path.absolute()}")
        
        return str(output_path)
    
    def dimension_name(self, code: str) -> str:
        """维度代码转名称"""
        names = {'E': '环境 (Environment)', 'S': '社会 (Social)', 'G': '治理 (Governance)'}
        return names.get(code, code)
    
    def get_summary_stats(self) -> Dict:
        """获取汇总统计（用于Dashboard展示）"""
        coverage = self.calculate_coverage_metrics()
        quality = self.calculate_data_quality_metrics()
        dimension = self.analyze_dimension_differences()
        
        return {
            'total_companies': len(self.df),
            'overall_coverage': coverage['overall_coverage'],
            'dimension_coverage': coverage['dimension_coverage'],
            'completeness': quality['completeness'],
            'dimension_imbalance': dimension['imbalance_score']
        }


def main():
    """主函数：测试评测器"""
    # 加载数据
    df = pd.read_csv("master_data.csv")
    
    # 创建评测器
    evaluator = ESGEvaluator(df)
    
    # 计算指标
    coverage = evaluator.calculate_coverage_metrics()
    quality = evaluator.calculate_data_quality_metrics()
    dimension_diff = evaluator.analyze_dimension_differences()
    problems = evaluator.identify_problematic_cases(top_n=10)
    suggestions = evaluator.generate_improvement_suggestions()
    
    # 生成报告
    evaluator.generate_evaluation_report()
    
    print("\n[OK] Evaluation completed successfully!")


if __name__ == "__main__":
    main()

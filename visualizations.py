# -*- coding: utf-8 -*-
"""
ESG Visualization Module - 可视化模块
功能：生成雷达图、热力图、趋势图、对比表格等
注意：支持空值处理，所有图表都有覆盖率标注
作者：ESG Analysis System v1.0
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.figure_factory as ff
from pathlib import Path
from typing import Dict, List, Optional
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# 设置样式
sns.set_style("whitegrid")
sns.set_palette("husl")


class ESGVisualizer:
    """ESG可视化器类"""
    
    def __init__(self, df: pd.DataFrame):
        """
        初始化可视化器
        
        Args:
            df: ESG数据DataFrame
        """
        self.df = df
        self.indicator_cols = [col for col in df.columns 
                              if col.startswith(('E', 'S', 'G')) and len(col) == 3]
        self.dimension_map = {
            'E': 'Environment (环境)',
            'S': 'Social (社会)',
            'G': 'Governance (治理)'
        }
        
        print(f"[OK] Visualizer initialized with {len(df)} companies")
        print(f"  Available indicators: {len(self.indicator_cols)}")
    
    def create_coverage_radar(self, companies: Optional[List[str]] = None, 
                               save_path: Optional[str] = None) -> go.Figure:
        """
        创建ESG覆盖率雷达图（支持多公司对比）
        
        Args:
            companies: 要显示的公司列表（默认为覆盖率最高的5家）
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print("\n[OK][OK] Creating Coverage Radar Chart...")
        
        # 选择公司
        if companies is None:
            companies = self.df.nlargest(5, 'coverage_rate')['company_name'].tolist()
        
        # 准备数据
        dimensions = ['E_coverage', 'S_coverage', 'G_coverage']
        theta = ['环境 (E)', '社会 (S)', '治理 (G)']
        
        fig = go.Figure()
        
        for company in companies:
            company_data = self.df[self.df['company_name'] == company].iloc[0]
            values = [company_data.get(dim, 0) for dim in dimensions]
            
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=theta,
                fill='toself',
                name=company[:20],  # 限制名称长度
                hovertemplate='<b>%{theta}</b><br>覆盖率: %{r:.1f}%<extra></extra>'
            ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    ticksuffix='%'
                )),
            showlegend=True,
            title={
                'text': 'ESG维度覆盖率对比<br><sub>虚线表示100%完整度</sub>',
                'x': 0.5,
                'xanchor': 'center'
            },
            height=500,
            width=700
        )
        
        # 添加平均覆盖率参考线
        if len(self.df) > 0:
            avg_values = [self.df['E_coverage'].mean(), 
                         self.df['S_coverage'].mean(), 
                         self.df['G_coverage'].mean()]
            fig.add_trace(go.Scatterpolar(
                r=avg_values,
                theta=theta,
                fill='toself',
                name='平均值',
                line=dict(dash='dash', color='gray', width=2),
                opacity=0.5
            ))
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_coverage_heatmap(self, dimension: str = 'ALL', 
                                save_path: Optional[str] = None) -> go.Figure:
        """
        创建覆盖率热力图（公司×指标）
        
        Args:
            dimension: 'E', 'S', 'G', or 'ALL'
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print(f"\n[OK][OK] Creating Coverage Heatmap ({dimension})...")
        
        # 选择指标
        if dimension == 'ALL':
            cols = self.indicator_cols
            title = 'ESG指标覆盖率热力图'
        else:
            cols = [col for col in self.indicator_cols if col.startswith(dimension)]
            title = f'{self.dimension_map[dimension]} 指标覆盖率热力图'
        
        if not cols:
            print(f"  [OK] No indicators found for dimension {dimension}")
            return None
        
        # 准备数据
        heatmap_data = self.df[['company_name'] + cols].copy()
        heatmap_data = heatmap_data.set_index('company_name')
        
        # 计算覆盖率（非空计数/总数）
        coverage_matrix = heatmap_data.notna().astype(int) * 100
        
        # 转置以便更好地显示
        coverage_matrix = coverage_matrix.T
        
        # 创建热力图
        fig = go.Figure(data=go.Heatmap(
            z=coverage_matrix.values,
            x=[c[:20] for c in coverage_matrix.columns],  # 限制公司名长度
            y=coverage_matrix.index,
            colorscale='RdYlGn',
            colorbar=dict(title='覆盖率 (%)'),
            hoverongestcols=False,
            hovertemplate='指标: %{y}<br>公司: %{x}<br>覆盖率: %{z:.1f}%<extra></extra>'
        ))
        
        fig.update_layout(
            title=f'{title}<br><sub>绿色=高覆盖率，红色=低覆盖率</sub>',
            title_x=0.5,
            xaxis_title='公司',
            yaxis_title='指标',
            height=max(400, len(cols) * 30),
            width=1000
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_dimension_trend(self, save_path: Optional[str] = None) -> go.Figure:
        """
        创建各维度覆盖率趋势/分布图
        
        Args:
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print("\n[OK][OK] Creating Dimension Trend/Distribution...")
        
        # 按覆盖率排序公司
        sorted_df = self.df.sort_values('coverage_rate').reset_index(drop=True)
        
        fig = go.Figure()
        
        # 添加各维度覆盖率线
        dims = ['E_coverage', 'S_coverage', 'G_coverage']
        colors = ['#2ecc71', '#3498db', '#e74c3c']
        
        for dim, color in zip(dims, colors):
            fig.add_trace(go.Scatter(
                y=sorted_df[dim],
                mode='lines+markers',
                name=dim.replace('_coverage', ''),
                line=dict(color=color, width=2),
                marker=dict(size=6),
                hovertemplate=f'{dim.replace("_coverage", "")}: %{{y:.1f}}%<extra></extra>'
            ))
        
        # 添加平均线
        for dim, color in zip(dims, colors):
            avg_val = sorted_df[dim].mean()
            fig.add_hline(
                y=avg_val,
                line_dash="dash",
                line_color=color,
                annotation_text=f"平均 {avg_val:.1f}%",
                annotation_position="left",
                opacity=0.5
            )
        
        fig.update_layout(
            title='ESG各维度覆盖率分布<br><sub>按整体覆盖率从低到高排序，虚线为平均值</sub>',
            title_x=0.5,
            xaxis_title='公司（按整体覆盖率排序）',
            yaxis_title='覆盖率 (%)',
            yaxis_range=[0, 105],
            height=500,
            width=900,
            hovermode='x unified'
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_indicator_coverage_bar(self, top_n: int = 20,
                                       save_path: Optional[str] = None) -> go.Figure:
        """
        创建指标覆盖率柱状图（显示最容易和最难提取的指标）
        
        Args:
            top_n: 显示的指标数量
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print(f"\n[OK][OK] Creating Indicator Coverage Bar Chart (Top {top_n})...")
        
        # 计算每个指标的覆盖率
        indicator_coverage = {}
        for col in self.indicator_cols:
            coverage = self.df[col].notna().sum() / len(self.df) * 100
            indicator_coverage[col] = coverage
        
        # 排序
        sorted_indicators = sorted(indicator_coverage.items(), key=lambda x: x[1], reverse=True)
        
        # 取前top_n个
        top_indicators = sorted_indicators[:top_n]
        
        # 准备数据
        labels = [ind[0] for ind in top_indicators]
        values = [ind[1] for ind in top_indicators]
        
        # 根据维度着色
        colors = []
        for label in labels:
            if label.startswith('E'):
                colors.append('#2ecc71')
            elif label.startswith('S'):
                colors.append('#3498db')
            else:
                colors.append('#e74c3c')
        
        fig = go.Figure(data=[go.Bar(
            x=values,
            y=labels,
            orientation='h',
            marker_color=colors,
            text=[f'{v:.1f}%' for v in values],
            textposition='outside',
            hovertemplate='<b>%{y}</b><br>覆盖率: %{x:.1f}%<extra></extra>'
        )])
        
        fig.update_layout(
            title=f'ESG指标覆盖率 TOP {top_n}<br><sub>绿色=E（环境），蓝色=S（社会），红色=G（治理）</sub>',
            title_x=0.5,
            xaxis_title='覆盖率 (%)',
            yaxis_title='指标',
            xaxis_range=[0, 105],
            height=max(400, top_n * 35),
            width=900
        )
        
        # 添加平均线
        avg_coverage = np.mean(values)
        fig.add_vline(
            x=avg_coverage,
            line_dash="dash",
            line_color="gray",
            annotation_text=f"TOP{top_n}平均 {avg_coverage:.1f}%",
            annotation_position="top",
            opacity=0.5
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_company_comparison_table(self, df: pd.DataFrame, max_indicators: int = 50) -> pd.DataFrame:
        """
        创建公司对比表格 - 默认显示前50个指标
        
        Args:
            df: 要显示的DataFrame
            max_indicators: 最大显示指标数量（默认50个）
        
        Returns:
            Pandas DataFrame 对象
        """
        print(f"\n[OK][OK] Creating Company Comparison Table (max indicators: {max_indicators})...")
        
        # 空数据防护
        if df is None or df.empty:
            print("  [WARNING] Empty or invalid DataFrame")
            return pd.DataFrame({"提示": ["没有找到匹配的公司数据"]})
        
        # 基础列
        key_cols = ['company_name', 'report_year', 'coverage_rate']
        
        # 获取所有指标列（排除元数据列）
        indicator_cols = [col for col in df.columns 
                         if col not in ['company_name', 'report_year', 'coverage_rate']]
        
        # 显示前50个指标
        display_cols = key_cols + indicator_cols[:max_indicators]
        
        # 确保所有列都存在
        available_cols = [col for col in display_cols if col in df.columns]
        if not available_cols:
            return pd.DataFrame({"提示": ["没有可显示的列"]})
        
        table_df = df[available_cols].copy()
        
        # 美化显示
        table_df = table_df.round(3)  # 保留3位小数
        table_df = table_df.fillna("未提取")
        
        # 对覆盖率列进行特殊处理（添加百分号）
        if 'coverage_rate' in table_df.columns:
            table_df['coverage_rate'] = table_df['coverage_rate'].apply(
                lambda x: f"{x:.1f}%" if x != "未提取" else "未提取"
            )
        
        return table_df
    
    def create_missing_data_analysis(self, save_path: Optional[str] = None) -> go.Figure:
        """
        创建缺失数据分析图（展示各指标的数据可用性）
        
        Args:
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print("\n[OK][OK] Creating Missing Data Analysis Chart...")
        
        # 计算各指标的数据可用性
        availability = []
        for col in self.indicator_cols:
            total = len(self.df)
            available = self.df[col].notna().sum()
            missing = total - available
            
            availability.append({
                'indicator': col,
                'dimension': col[0],
                'available': available,
                'missing': missing,
                'coverage': (available / total) * 100
            })
        
        df_avail = pd.DataFrame(availability)
        
        # 按维度分组
        dims = ['E', 'S', 'G']
        colors = ['#2ecc71', '#3498db', '#e74c3c']
        
        fig = go.Figure()
        
        for dim, color in zip(dims, colors):
            dim_data = df_avail[df_avail['dimension'] == dim].sort_values('coverage', ascending=True)
            
            fig.add_trace(go.Bar(
                y=dim_data['indicator'],
                x=dim_data['available'],
                orientation='h',
                name=f'{self.dimension_map[dim]}',
                marker_color=color,
                text=[f'{v:.0f}' for v in dim_data['available']],
                textposition='outside',
                hovertemplate='<b>%{y}</b><br>可用: %{x}<br>缺失: %{customdata[0]}<br>覆盖率: %{customdata[1]:.1f}%<extra></extra>',
                customdata=np.stack([dim_data['missing'], dim_data['coverage']], axis=-1)
            ))
        
        fig.update_layout(
            barmode='group',
            title='ESG指标数据可用性分析<br><sub>显示各指标的成功提取数量</sub>',
            title_x=0.5,
            xaxis_title='可用数据点数量',
            yaxis_title='指标',
            height=max(500, len(self.indicator_cols) * 20),
            width=1000,
            hovermode='y unified'
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_coverage_distribution(self, save_path: Optional[str] = None) -> go.Figure:
        """
        创建覆盖率分布图（直方图+密度曲线）
        
        Args:
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print("\n[OK][OK] Creating Coverage Distribution Chart...")
        
        coverage = self.df['coverage_rate'].dropna()
        
        fig = go.Figure()
        
        # 直方图
        fig.add_trace(go.Histogram(
            x=coverage,
            nbinsx=20,
            name='公司数量',
            marker_color='#3498db',
            opacity=0.7,
            hovertemplate='覆盖率范围: %{x}<br>公司数: %{y}<extra></extra>'
        ))
        
        # 密度曲线
        fig.add_trace(go.Scatter(
            x=[i * (coverage.max() - coverage.min()) / 100 + coverage.min() for i in range(100)],
            y=[],
            mode='lines',
            name='密度曲线',
            line=dict(color='red', width=2),
            yaxis='y2'
        ))
        
        fig.update_layout(
            title='ESG报告覆盖率分布<br><sub>显示所有公司的覆盖率分布情况</sub>',
            title_x=0.5,
            xaxis_title='覆盖率 (%)',
            yaxis_title='公司数量',
            yaxis2=dict(
                title='密度',
                overlaying='y',
                side='right',
                showgrid=False
            ),
            height=450,
            width=800
        )
        
        # 添加关键统计线
        stats = coverage.describe()
        fig.add_vline(x=stats['mean'], line_dash="dash", line_color="green",
                      annotation_text=f"平均: {stats['mean']:.1f}%")
        fig.add_vline(x=stats['50%'], line_dash="dash", line_color="orange",
                      annotation_text=f"中位数: {stats['50%']:.1f}%")
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_dimension_comparison_box(self, save_path: Optional[str] = None) -> go.Figure:
        """
        创建维度对比箱线图（显示各维度覆盖率的分布）
        
        Args:
            save_path: 保存路径
        
        Returns:
            Plotly Figure对象
        """
        print("\n[OK][OK] Creating Dimension Comparison Box Plot...")
        
        # 准备数据
        box_data = []
        for dim in ['E', 'S', 'G']:
            col = f'{dim}_coverage'
            values = self.df[col].dropna()
            box_data.append(values)
        
        fig = go.Figure()
        
        for dim, values, color in zip(['E', 'S', 'G'], box_data, ['#2ecc71', '#3498db', '#e74c3c']):
            fig.add_trace(go.Box(
                y=values,
                name=f'{self.dimension_map[dim]}',
                marker_color=color,
                boxpoints='all',
                jitter=0.3,
                pointpos=-1.8,
                hovertemplate=f'<b>{self.dimension_map[dim]}</b><br>中位数: %{{q2:.1f}}%<br>Q1: %{{q1:.1f}}%<br>Q3: %{{q3:.1f}}%<extra></extra>'
            ))
        
        fig.update_layout(
            title='ESG各维度覆盖率分布对比<br><sub>箱线图显示分布情况，点表示各公司实际值</sub>',
            title_x=0.5,
            yaxis_title='覆盖率 (%)',
            yaxis_range=[0, 105],
            height=500,
            width=600,
            showlegend=True
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"  [OK] Saved to: {save_path}")
        
        return fig
    
    def create_dashboard_summary(self) -> Dict:
        """
        创建Dashboard摘要数据
        
        Returns:
            包含关键指标的字典
        """
        summary = {
            'total_companies': len(self.df),
            'overall_coverage': self.df['coverage_rate'].mean(),
            'e_coverage': self.df['E_coverage'].mean(),
            's_coverage': self.df['S_coverage'].mean(),
            'g_coverage': self.df['G_coverage'].mean(),
            'high_coverage_companies': len(self.df[self.df['coverage_rate'] >= 80]),
            'low_coverage_companies': len(self.df[self.df['coverage_rate'] < 50]),
            'avg_indicators_extracted': self.df['non_null_count'].mean()
        }
        
        return summary
    
    # ==================== 方法别名（兼容 app.py 中的调用） ====================
    
    def create_coverage_distribution_chart(self, df=None) -> go.Figure:
        """创建覆盖率分布图（方法别名）"""
        if df is not None:
            # 如果传入数据框，使用传入的
            temp_df = self.df
            self.df = df
            result = self.create_coverage_distribution()
            self.df = temp_df
        else:
            result = self.create_coverage_distribution()
        return result
    
    def create_indicator_coverage_bar_chart(self, top_n=20, save_path=None) -> go.Figure:
        """创建指标覆盖率条形图（方法别名）"""
        return self.create_indicator_coverage_bar(top_n=top_n, save_path=save_path)
    
    def create_dimension_comparison_box_plot(self, save_path=None) -> go.Figure:
        """创建维度对比箱线图（方法别名）"""
        return self.create_dimension_comparison_box(save_path=save_path)
    
    def create_dimension_trend_chart(self, save_path=None) -> go.Figure:
        """创建维度趋势图（方法别名）"""
        return self.create_dimension_trend(save_path=save_path)
    
    def create_indicator_dictionary_table(self) -> pd.DataFrame:
        """创建指标名称对照表"""
        try:
            import json
            # 使用项目中实际的指标文件路径
            indicator_file = r"C:\Users\86130\Desktop\ESG_Analysis_System\esg_indicator_system_优化版72个指标.json"
            
            with open(indicator_file, 'r', encoding='utf-8') as f:
                system = json.load(f)
            
            records = []
            for ind in system.get('indicators', []):
                records.append({
                    '指标ID': ind.get('id', ''),
                    '指标名称': ind.get('name', ''),
                    '维度': ind.get('category', ind.get('dimension', '')),
                    '类型': ind.get('type', ''),
                    '单位': ind.get('unit', '—'),
                    '描述': ind.get('description', '')
                })
            
            df = pd.DataFrame(records)
            if not df.empty:
                print(f"[OK] Loaded {len(df)} indicators from dictionary")
                return df
            else:
                print("[WARNING] No indicators found in dictionary")
                return pd.DataFrame({"提示": ["指标字典为空"]})
                
        except FileNotFoundError:
            print(f"[ERROR] Indicator file not found: {indicator_file}")
            return pd.DataFrame({"提示": ["指标字典文件未找到"]})
        except Exception as e:
            print(f"[ERROR] Failed to load indicator dictionary: {e}")
            return pd.DataFrame({"提示": ["指标字典加载失败"]})


def main():
    """主函数：测试可视化器"""
    # 加载数据
    df = pd.read_csv("master_data.csv")
    
    # 创建可视化器
    viz = ESGVisualizer(df)
    
    # 创建各种图表
    viz.create_coverage_radar(save_path="coverage_radar.html")
    viz.create_coverage_heatmap(save_path="coverage_heatmap.html")
    viz.create_dimension_trend(save_path="dimension_trend.html")
    viz.create_indicator_coverage_bar(save_path="indicator_coverage_bar.html")
    viz.create_company_comparison_table(save_path="company_comparison_table.html")
    viz.create_missing_data_analysis(save_path="missing_data_analysis.html")
    viz.create_coverage_distribution(save_path="coverage_distribution.html")
    viz.create_dimension_comparison_box(save_path="dimension_comparison_box.html")
    
    print("\n✅ Visualizations created successfully!")


if __name__ == "__main__":
    main()

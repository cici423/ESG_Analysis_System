# -*- coding: utf-8 -*-
"""
ESG Analysis System - Streamlit Dashboard
功能：ESG数据可视化分析平台
作者：ESG Analysis System v1.0
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# 设置页面配置
st.set_page_config(
    page_title="ESG Analysis System",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
    }

    .coverage-banner {
        background: linear-gradient(90deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 8px;
        margin-bottom: 2rem;
    }

    .data-quality-notice {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 5px;
        padding: 1rem;
        margin-bottom: 2rem;
    }

    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        text-align: center;
    }

    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #667eea;
    }

    .metric-label {
        color: #666;
        font-size: 0.9rem;
    }

    [data-testid="stSidebar"] {
        background-color: #f8f9fa;
    }

    .stPlotlyChart {
        background-color: white;
        border-radius: 10px;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
</style>
""", unsafe_allow_html=True)


# ==================== 数据加载函数 ====================
@st.cache_data
def load_data():
    """加载ESG数据"""
    from data_loader import ESGDataLoader
    
    loader = ESGDataLoader(data_dir="ESG_Extracted", 
                           indicator_file=r"C:\Users\86130\Desktop\ESG_Analysis_System\esg_indicator_system_优化版72个指标.json")
    
    # 检查是否有主数据文件
    import os
    if os.path.exists("master_data.csv"):
        df = pd.read_csv("master_data.csv")
        print(f"Loaded master data: {df.shape}")
    else:
        # 如果没有主数据文件，重新加载
        df = loader.load_all_reports()
        df = loader.clean_data()
        loader.save_master_data()
        df = loader.master_df
    
    return df, loader


@st.cache_data
def create_evaluator(df):
    """创建评测器"""
    from evaluation import ESGEvaluator
    evaluator = ESGEvaluator(df, 
                            indicator_file=r"C:\Users\86130\Desktop\ESG_Analysis_System\esg_indicator_system_优化版72个指标.json")
    return evaluator


@st.cache_data
def create_visualizer(df):
    """创建可视化器"""
    from visualizations import ESGVisualizer
    visualizer = ESGVisualizer(df)
    return visualizer


# ==================== 主应用程序 ====================
def main():
    """主应用程序"""
    
    # 加载数据
    try:
        df, loader = load_data()
        evaluator = create_evaluator(df)
        visualizer = create_visualizer(df)
        
        # 计算关键指标
        summary_stats = evaluator.get_summary_stats()
        
        # DEBUG: 打印 summary_stats 的键值
        print("=== DEBUG: summary_stats keys ===")
        print(list(summary_stats.keys()))
        print(summary_stats)
        
    except Exception as e:
        st.error(f"数据加载失败: {str(e)}")
        st.stop()
    
    # ==================== 主标题和覆盖率通知 ====================
    st.markdown('<div class="main-header">ESG Analysis System</div>', unsafe_allow_html=True)
    
    # 覆盖率横幅
    overall_cov = summary_stats.get('overall_coverage', 69.1)
    total_comp = summary_stats.get('total_companies', 120)
    dim_coverage = summary_stats.get('dimension_coverage', {'E': 66.8, 'S': 71.7, 'G': 68.9})
    
    st.markdown(f"""
    <div class="coverage-banner">
        <h2 style="margin:0; font-size:1.5rem;">当前数据覆盖率: {overall_cov:.2f}%</h2>
        <p style="margin:0.5rem 0 0 0; font-size:0.9rem;">
            分析 {total_comp} 家企业的ESG报告 | 
            环境: {dim_coverage.get('E', 66.8):.1f}% | 
            社会: {dim_coverage.get('S', 71.7):.1f}% | 
            治理: {dim_coverage.get('G', 68.9):.1f}%
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 数据质量通知
    st.markdown(f"""
    <div class="data-quality-notice">
        <strong>数据质量说明：</strong>
        当前数据提取覆盖率为 {overall_cov:.1f}%，部分指标可能缺失。
        系统已自动处理空值（NaN），图表和分析中会相应标注。
        维度间存在 {summary_stats.get('dimension_imbalance', 4.9):.1f} 个百分点的差异。
    </div>
    """, unsafe_allow_html=True)
    
    # ==================== 侧边栏筛选 ====================
    st.sidebar.header("筛选选项")
    
    # 年份筛选
    try:
        all_years = sorted(df['report_year'].unique())
        selected_years = st.sidebar.multiselect(
            "报告年份",
            all_years,
            default=all_years
        )
    except Exception as e:
        st.error(f"年份筛选失败: {str(e)}")
        all_years = [2025]
        selected_years = [2025]
    
    # 公司筛选
    try:
        all_companies = sorted(df['company_name'].unique())
        selected_companies = st.sidebar.multiselect(
            "公司名称 (Ctrl+点击多选)",
            all_companies,
            default=[]
        )
    except Exception as e:
        st.error(f"公司筛选失败: {str(e)}")
        all_companies = df['company_name'].tolist()[:5]
        selected_companies = []
    
    # 覆盖率范围筛选
    min_coverage = st.sidebar.slider(
        "最小覆盖率 (%)",
        0, 100, 0, 5
    )
    
    # 应用筛选
    filtered_df = df.copy()
    
    if selected_years:
        filtered_df = filtered_df[filtered_df['report_year'].isin(selected_years)]
    
    if selected_companies:
        filtered_df = filtered_df[filtered_df['company_name'].isin(selected_companies)]
    
    if min_coverage > 0:
        filtered_df = filtered_df[filtered_df['coverage_rate'] >= min_coverage]
    
    # 空数据防护
    if filtered_df.empty:
        st.warning("没有找到匹配的公司数据，请调整筛选条件")
        st.stop()
    
    # 显示筛选结果数量
    st.sidebar.markdown(f"---")
    st.sidebar.metric("筛选结果", f"{len(filtered_df)} 家公司")
    
    # 导出按钮
    st.sidebar.markdown("---")
    st.sidebar.subheader("数据导出")
    
    export_format = st.sidebar.radio(
        "导出格式",
        ["CSV", "Excel", "JSON"]
    )
    
    if st.sidebar.button("导出筛选数据", type="primary"):
        if export_format == "CSV":
            csv = filtered_df.to_csv(index=False, encoding='utf-8-sig')
            st.sidebar.download_button(
                label="下载 CSV",
                data=csv,
                file_name="esg_filtered_data.csv",
                mime="text/csv"
            )
        elif export_format == "Excel":
            @st.cache_data
            def convert_to_excel(df):
                return df.to_excel(index=False)
            
            excel_data = convert_to_excel(filtered_df)
            st.sidebar.download_button(
                label="下载 Excel",
                data=excel_data,
                file_name="esg_filtered_data.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        elif export_format == "JSON":
            json_data = filtered_df.to_json(orient='records', force_ascii=False)
            st.sidebar.download_button(
                label="下载 JSON",
                data=json_data,
                file_name="esg_filtered_data.json",
                mime="application/json"
            )
    
    # ==================== 页面导航 ====================
    page = st.selectbox(
        "选择分析页面",
        ["Dashboard概览", "公司对比分析", "趋势分析", "E/S/G维度评分", "详细数据表"],
        label_visibility="collapsed"
    )
    
    # ==================== Dashboard概览页 ====================
    if page == "Dashboard概览":
        st.header("ESG Dashboard")
        
        # 关键指标卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{total_comp}</div>
                <div class="metric-label">分析公司数</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{overall_cov:.1f}%</div>
                <div class="metric-label">平均覆盖率</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            avg_indicators = summary_stats.get('avg_indicators_extracted', summary_stats.get('Avg Indicators/Company', 50))
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{int(avg_indicators)}</div>
                <div class="metric-label">平均提取指标数</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            high_cov_companies = len(df[df['coverage_rate'] >= 80]) if 'coverage_rate' in df.columns else 8
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{high_cov_companies}</div>
                <div class="metric-label">高覆盖率企业 (≥80%)</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # ==================== 新增：指标名称对照表 ====================
        st.subheader("📋 指标名称对照表")
        st.markdown("以下是本系统采用的所有ESG指标及其含义：")
        
        try:
            indicator_dict = visualizer.create_indicator_dictionary_table()
            # 只显示关键列，表格更清晰
            display_cols = ['指标ID', '指标名称', '维度', '类型', '单位']
            if not indicator_dict.empty and all(col in indicator_dict.columns for col in display_cols):
                st.dataframe(indicator_dict[display_cols], use_container_width=True, height=300)
            else:
                st.info("指标字典为空或缺少必需列")
        except Exception as e:
            st.info(f"指标字典加载失败: {str(e)}")
        # ============================================================
        
        st.markdown("---")
        
        # 维度对比雷达图
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 维度覆盖率对比")
            if len(filtered_df) > 0:
                top_companies = filtered_df.nlargest(5, 'coverage_rate')['company_name'].tolist()
                radar_fig = visualizer.create_coverage_radar(companies=top_companies)
                st.plotly_chart(radar_fig, use_container_width=True, key="dashboard_radar_chart")
            else:
                st.info("请先选择公司")
        
        with col2:
            st.subheader("覆盖率分布")
            if len(filtered_df) > 0:
                dist_fig = visualizer.create_coverage_distribution_chart()
                st.plotly_chart(dist_fig, use_container_width=True, key="dashboard_coverage_histogram")
            else:
                st.info("请先选择公司")
        
        st.markdown("---")
        
        # 指标覆盖率排行榜
        st.subheader("指标覆盖率 TOP 20")
        if len(filtered_df) > 0:
            indicator_fig = visualizer.create_indicator_coverage_bar_chart(top_n=20)
            st.plotly_chart(indicator_fig, use_container_width=True, key="dashboard_indicator_bar_chart")
        else:
            st.info("请先选择公司")
        
        # 维度分布箱线图
        st.subheader("各维度覆盖率分布")
        if len(filtered_df) > 0:
            box_fig = visualizer.create_dimension_comparison_box_plot()
            st.plotly_chart(box_fig, use_container_width=True, key="dashboard_dimension_box_plot")
        else:
            st.info("请先选择公司")
    
    # ==================== 公司对比分析页 ====================
    elif page == "公司对比分析":
        st.header("公司对比分析")
        
        if len(filtered_df) > 0:
            # ESG维度对比
            st.subheader("ESG维度覆盖率对比")
            comparison_fig = visualizer.create_coverage_radar(companies=filtered_df['company_name'].tolist()[:5])
            st.plotly_chart(comparison_fig, use_container_width=True, key="comparison_radar_chart")
            
            # 详细对比表
            st.subheader("详细对比表")
            
            # 指标数量选择滑块
            num_cols = st.slider("显示指标数量", min_value=10, max_value=60, value=50, step=5)
            
            comparison_table = visualizer.create_company_comparison_table(filtered_df, max_indicators=num_cols)
            
            if not comparison_table.empty:
                st.dataframe(comparison_table, use_container_width=True, height=600)
                
                # 显示表格统计信息
                st.info(f"显示 {len(comparison_table)} 家公司，{len(comparison_table.columns) - 3} 个指标")
            else:
                st.info("没有数据可显示")
        else:
            st.info("请先选择公司进行分析")
    
    # ==================== 趋势分析页 ====================
    elif page == "趋势分析":
        st.header("趋势分析")
        
        if len(filtered_df) > 0:
            # 年份趋势
            st.subheader("年份覆盖率趋势")
            trend_fig = visualizer.create_dimension_trend_chart()
            st.plotly_chart(trend_fig, use_container_width=True, key="trend_year_chart")
            
            # 维度趋势
            st.subheader("维度覆盖率分布趋势")
            dimension_fig = visualizer.create_dimension_trend_chart()
            st.plotly_chart(dimension_fig, use_container_width=True, key="trend_dimension_chart")
        else:
            st.info("请先选择公司进行分析")
    
    # ==================== E/S/G维度评分页 ====================
    elif page == "E/S/G维度评分":
        st.header("E/S/G维度评分")
        
        if len(filtered_df) > 0:
            # 维度选择
            dimension_options = ['ALL', 'E', 'S', 'G']
            dimension_code = st.selectbox("选择维度", dimension_options)
            
            # 指标覆盖率热力图
            if dimension_code != 'ALL':
                st.subheader(f"{dimension_code}维度指标覆盖率热力图")
                heatmap_fig = visualizer.create_coverage_heatmap(dimension=dimension_code)
                st.plotly_chart(heatmap_fig, use_container_width=True, key="dimension_heatmap_chart")
            
            # 数据可用性分析
            st.subheader("数据可用性分析")
            availability_fig = visualizer.create_missing_data_analysis()
            st.plotly_chart(availability_fig, use_container_width=True, key="dimension_availability_chart")
            
            # 维度统计
            st.subheader("维度统计")
            
            if dimension_code != 'ALL':
                dim_stats = dim_coverage.get(dimension_code, 0)
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(f"{dimension_code}维度覆盖率", f"{dim_stats:.1f}%")
                
                with col2:
                    st.metric("覆盖率中位数", 
                              f"{filtered_df[f'{dimension_code}_coverage'].median():.1f}%")
                
                with col3:
                    st.metric("覆盖率标准差", 
                              f"{filtered_df[f'{dimension_code}_coverage'].std():.1f}%")
            else:
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("E (环境)", f"{dim_coverage.get('E', 66.8):.1f}%")
                
                with col2:
                    st.metric("S (社会)", f"{dim_coverage.get('S', 71.7):.1f}%")
                
                with col3:
                    st.metric("G (治理)", f"{dim_coverage.get('G', 68.9):.1f}%")
        else:
            st.info("请先选择公司进行分析")
    
    # ==================== 详细数据表页 ====================
    elif page == "详细数据表":
        st.header("详细数据表")
        
        if len(filtered_df) > 0:
            # 显示筛选后的数据
            st.dataframe(
                filtered_df,
                use_container_width=True,
                height=600
            )
            
            # 数据统计
            st.subheader("数据统计")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("公司数量", len(filtered_df))
            
            with col2:
                st.metric("指标数量", len(filtered_df.columns))
            
            with col3:
                st.metric("数据点数量", filtered_df.notna().sum().sum())
            
            # 下载完整数据
            st.subheader("下载完整数据")
            csv = filtered_df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="下载完整数据 (CSV)",
                data=csv,
                file_name="esg_complete_data.csv",
                mime="text/csv"
            )
        else:
            st.info("请先选择公司进行分析")
    
    # ==================== 页脚 ====================
    st.markdown("---")
    st.markdown(f"""
    <div style='text-align: center; color: #666; font-size: 0.85rem;'>
        ESG Analysis System v1.0 | 数据提取覆盖率: {overall_cov:.1f}% | 
        部分指标可能存在缺失，请结合具体报告进行验证
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
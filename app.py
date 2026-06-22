"""Streamlit 前端页面（终极美化版）"""
import time
import base64
import streamlit as st

import search_engine
import ranker
import summarizer

# ── 加载 GIF ──
_GIF_B64 = ""
_gif_path = r"d:\nuantong\research-agent\橘雪莉1.gif"
try:
    with open(_gif_path, "rb") as f:
        _GIF_B64 = base64.b64encode(f.read()).decode()
except Exception:
    pass

# ─── 页面配置 ───
st.set_page_config(
    page_title="研究搜索智能体",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── 全局 CSS ───
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

* { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

/* ─── 动画 ─── */
@keyframes float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-20px); }
}
@keyframes pulse-glow {
    0%, 100% { opacity: 0.4; }
    50% { opacity: 0.8; }
}
@keyframes slide-up {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}
@keyframes gradient-rotate {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* ─── 背景（图片23配色）- 浅蓝渐变 ─── */
.stApp {
    background: linear-gradient(135deg, #e4fcfc 0%, #cce4fc 25%, #b4ccfc 50%, #cce4fc 75%, #e4fcfc 100%);
    background-size: 400% 400%;
    animation: gradient-rotate 18s ease infinite;
    background-attachment: fixed;
}
.stApp::before {
    content: '';
    position: fixed; top: -50%; left: -50%; width: 200%; height: 200%;
    background:
        radial-gradient(ellipse at 20% 30%, rgba(180,204,252,0.25) 0%, transparent 50%),
        radial-gradient(ellipse at 80% 70%, rgba(204,228,252,0.20) 0%, transparent 50%),
        radial-gradient(ellipse at 50% 50%, rgba(228,252,252,0.15) 0%, transparent 50%);
    pointer-events: none;
    z-index: 0;
}
.main > div { padding: 0 2rem 2rem; }

/* ─── 自定义滚动条 ─── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #c0c8d4; border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: #a0aab8; }

/* ─── 导航条 ─── */
.navbar {
    background: rgba(255,255,255,0.72);
    backdrop-filter: blur(24px);
    -webkit-backdrop-filter: blur(24px);
    border-bottom: 1px solid rgba(0,0,0,0.05);
    padding: 0.6rem 2.5rem;
    margin: 0 -2rem 1.5rem;
    display: flex; align-items: center; justify-content: space-between;
    position: sticky; top: 0; z-index: 999;
}
.navbar-brand {
    font-size: 1.2rem; font-weight: 800;
    background: linear-gradient(135deg, #4a8af4, #6c9cf0);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.3px;
}
.navbar-right { display: flex; align-items: center; gap: 0.8rem; }
.navbar-badge {
    font-size: 0.65rem; font-weight: 600;
    color: #5a7a9a; background: rgba(204,228,252,0.5);
    padding: 0.2rem 0.7rem; border-radius: 20px;
    letter-spacing: 0.3px;
}
.navbar-dot {
    width: 6px; height: 6px; border-radius: 50%;
    background: #4a8af4; display: inline-block;
    animation: pulse-glow 2s ease infinite;
}

/* ─── 主标题 ─── */
.hero-section {
    text-align: center;
    padding: 1rem 0 0.5rem;
    animation: slide-up 0.6s ease;
}
.hero-icon {
    font-size: 3rem; margin-bottom: 0.3rem;
    display: block;
    animation: float 4s ease-in-out infinite;
}
.hero-title {
    font-size: 2.6rem; font-weight: 900;
    background: linear-gradient(135deg, #1a3a6a 0%, #4a8af4 40%, #6c9cf0 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -1px;
    margin-bottom: 0.3rem;
}
.hero-sub {
    color: #868e96;
    font-size: 0.9rem; font-weight: 400;
    letter-spacing: 0.5px;
}
.hero-sub .sep { color: #d0d5db; padding: 0 0.4rem; }

/* ─── 查询卡片 ─── */
.search-card {
    background: rgba(255,255,255,0.85);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-radius: 20px;
    padding: 1.8rem 2.2rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.06), inset 0 1px 0 rgba(255,255,255,0.6);
    border: 1px solid rgba(255,255,255,0.5);
    margin-bottom: 1.5rem;
    transition: all 0.3s;
}
.search-card:hover {
    box-shadow: 0 12px 48px rgba(0,0,0,0.08);
}
.search-card .label {
    font-size: 0.8rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: 1px; color: #868e96; margin-bottom: 0.8rem;
}

/* ─── 按钮 ─── */
.stButton > button {
    border-radius: 12px !important;
    font-weight: 700 !important;
    height: 3rem !important;
    font-size: 1rem !important;
    background: linear-gradient(135deg, #4a8af4, #6c9cf0) !important;
    border: none !important;
    box-shadow: 0 4px 20px rgba(74,138,244,0.3) !important;
    transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) !important;
    letter-spacing: 0.5px;
    position: relative !important;
    overflow: hidden !important;
}
.stButton > button::after {
    content: '';
    position: absolute; top: 0; left: -200%; width: 200%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
    transition: left 0.5s;
}
.stButton > button:hover {
    transform: translateY(-3px) scale(1.01) !important;
    box-shadow: 0 8px 30px rgba(74,138,244,0.4) !important;
}
.stButton > button:hover::after { left: 200%; }
.stButton > button:active { transform: translateY(0) scale(0.99) !important; }

/* ─── 输入框 ─── */
.stTextInput input, .stNumberInput input {
    border-radius: 12px !important;
    border: 2px solid #e9ecef !important;
    padding: 0.65rem 1rem !important;
    font-size: 0.95rem !important;
    transition: all 0.25s !important;
    background: rgba(255,255,255,0.8) !important;
}
.stTextInput input:focus, .stNumberInput input:focus {
    border-color: #4a8af4 !important;
    box-shadow: 0 0 0 4px rgba(74,138,244,0.1) !important;
    background: white !important;
}

/* ─── 指标卡片 ─── */
.metric-card {
    background: rgba(255,255,255,0.85);
    backdrop-filter: blur(12px);
    border-radius: 16px;
    padding: 1.1rem 0.6rem;
    text-align: center;
    box-shadow: 0 2px 16px rgba(0,0,0,0.04);
    border: 1px solid rgba(255,255,255,0.6);
    transition: all 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
    height: 100%;
    animation: slide-up 0.5s ease;
}
.metric-card:hover {
    transform: translateY(-6px) scale(1.02);
    box-shadow: 0 12px 32px rgba(74,108,247,0.12);
}
.metric-card .icon { font-size: 1.6rem; margin-bottom: 0.2rem; }
.metric-card .value {
    font-size: 1.6rem; font-weight: 800;
    background: linear-gradient(135deg, #1a1a2e, #4a6cf7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
}
.metric-card .label {
    font-size: 0.72rem; color: #868e96;
    font-weight: 500; text-transform: uppercase;
    letter-spacing: 0.5px; margin-top: 0.15rem;
}

/* ─── 小报卡片 ─── */
.report-card {
    background: linear-gradient(135deg, #0f0c29 0%, #1a1a2e 30%, #2d3561 70%, #4a6cf7 100%);
    border-radius: 20px;
    padding: 2.2rem 2.8rem;
    color: rgba(255,255,255,0.9);
    margin-bottom: 1.5rem;
    box-shadow: 0 12px 48px rgba(74,108,247,0.2), inset 0 1px 0 rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.06);
    position: relative;
    overflow: hidden;
    animation: slide-up 0.6s ease;
}
.report-card::before {
    content: '';
    position: absolute; top: -50%; right: -50%; width: 100%; height: 100%;
    background: radial-gradient(circle, rgba(255,255,255,0.03) 0%, transparent 70%);
    pointer-events: none;
}
.report-card h1, .report-card h2, .report-card h3 { color: white !important; }
.report-card h1 {
    font-size: 1.4rem !important; font-weight: 800 !important;
    letter-spacing: -0.3px !important;
}
.report-card h2 {
    font-size: 1.1rem !important; font-weight: 700 !important;
    margin-top: 1rem !important;
    padding-bottom: 0.3rem !important;
    border-bottom: 1px solid rgba(255,255,255,0.1) !important;
}
.report-card a { color: #ffd700 !important; }
.report-card hr { border-color: rgba(255,255,255,0.08) !important; margin: 0.8rem 0 !important; }
.report-card p { line-height: 1.6 !important; }
.report-card strong { color: #ffd700 !important; font-weight: 700 !important; }
.report-card ul { padding-left: 1.2rem !important; }
.report-card li { margin-bottom: 0.3rem !important; line-height: 1.5 !important; }

/* ─── 搜索结果卡片 ─── */
.result-card {
    background: white;
    border-radius: 14px;
    padding: 1.1rem 1.5rem;
    margin-bottom: 0.7rem;
    border: 1px solid #eef0f4;
    box-shadow: 0 1px 6px rgba(0,0,0,0.02);
    transition: all 0.25s;
    cursor: pointer;
    animation: slide-up 0.4s ease;
}
.result-card:hover {
    border-color: #d0d5e0;
    box-shadow: 0 4px 20px rgba(0,0,0,0.06);
    transform: translateX(4px);
}
.result-card .top-row {
    display: flex; align-items: flex-start; gap: 0.8rem;
}
.result-card .rank-num {
    flex-shrink: 0; width: 28px; height: 28px;
    background: linear-gradient(135deg, #4a6cf7, #6c3ce0);
    color: white; font-weight: 700; font-size: 0.8rem;
    border-radius: 8px; display: flex; align-items: center; justify-content: center;
}
.result-card .title-area { flex: 1; min-width: 0; }
.result-card .result-title {
    font-size: 0.95rem; font-weight: 600; color: #1a1a2e;
    margin-bottom: 0.2rem; line-height: 1.4;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.result-card .result-meta {
    font-size: 0.72rem; color: #868e96;
    display: flex; flex-wrap: wrap; gap: 0.3rem 0.8rem; align-items: center;
}
.result-card .result-domain { color: #adb5bd; }
.result-card .result-domain::before { content: '🔗 '; }

/* ─── 评分条 ─── */
.score-bar-wrap {
    display: flex; align-items: center; gap: 0.5rem;
    margin-top: 0.3rem;
}
.score-bar {
    flex: 1; height: 4px; background: #e9ecef;
    border-radius: 10px; overflow: hidden;
}
.score-bar-fill {
    height: 100%; border-radius: 10px;
    transition: width 0.8s cubic-bezier(0.34, 1.56, 0.64, 1);
}
.score-text { font-size: 0.72rem; font-weight: 600; color: #868e96; white-space: nowrap; }

/* ─── 展开内容 ─── */
.streamlit-expanderHeader {
    border-radius: 14px !important;
    background: white !important;
    border: 1px solid #eef0f4 !important;
    padding: 0.6rem 1.2rem !important;
    font-weight: 500 !important;
    transition: all 0.2s !important;
}
.streamlit-expanderHeader:hover {
    border-color: #c0c8d4 !important;
    box-shadow: 0 2px 12px rgba(0,0,0,0.04) !important;
}
.streamlit-expanderContent {
    background: white;
    border: 1px solid #eef0f4; border-top: none;
    border-radius: 0 0 14px 14px;
    padding: 0.5rem 1.2rem 1.2rem !important;
}

/* ─── 来源标签 ─── */
.source-tag {
    display: inline-flex; align-items: center; gap: 0.2rem;
    padding: 0.1rem 0.5rem; border-radius: 6px;
    font-size: 0.68rem; font-weight: 600; white-space: nowrap;
}
.source-tag.gov { background: #e7f5ff; color: #1971c2; }
.source-tag.edu { background: #ebfbee; color: #2f9e44; }
.source-tag.research { background: #f3f0ff; color: #7048e8; }
.source-tag.journal { background: #fff3bf; color: #e67700; }
.source-tag.industry { background: #fff5f5; color: #e03131; }
.source-tag.news { background: #f1f3f5; color: #495057; }

/* ─── 读取状态标签 ─── */
.read-badge {
    display: inline-flex; align-items: center; gap: 0.2rem;
    font-size: 0.68rem; font-weight: 600; padding: 0.1rem 0.4rem;
    border-radius: 4px;
}
.read-badge.yes { background: #ebfbee; color: #2f9e44; }
.read-badge.no { background: #fff5f5; color: #e03131; }

/* ─── 进度条 ─── */
.stProgress > div {
    background: rgba(0,0,0,0.06) !important;
    border-radius: 20px !important; height: 5px !important;
}
.stProgress > div > div {
    background: linear-gradient(90deg, #4a6cf7, #6c3ce0, #a855f7) !important;
    background-size: 200% 100% !important;
    animation: shimmer 2s ease infinite !important;
    border-radius: 20px !important;
}

/* ─── 区域标题 ─── */
.section-header {
    font-size: 1.2rem; font-weight: 700;
    color: #1a3a6a; margin: 1.2rem 0 0.8rem;
    display: flex; align-items: center; gap: 0.6rem;
}
.section-header .accent-bar {
    display: inline-block; width: 4px; height: 22px;
    background: linear-gradient(180deg, #4a8af4, #6c9cf0, #84b4fc);
    border-radius: 4px;
}

/* ─── Footer ─── */
.footer {
    text-align: center; padding: 2rem 0 1rem;
    color: #adb5bd; font-size: 0.72rem;
    border-top: 1px solid rgba(0,0,0,0.04); margin-top: 1rem;
    letter-spacing: 0.3px;
}

/* ─── 消息 ─── */
.stAlert { border-radius: 12px !important; border: none !important; }
.element-container:has(.stAlert) { animation: slide-up 0.3s ease; }

/* ─── 隐藏 Streamlit 品牌 ─── */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.appview-container .main .block-container { padding-top: 0 !important; }
</style>
""", unsafe_allow_html=True)

# ─── 导航条 ───
gif_data_uri = f"data:image/gif;base64,{_GIF_B64}"
st.markdown(
    '<div class="navbar">'
    '<div class="navbar-brand">'
    f'<img src="{gif_data_uri}" style="height:26px;width:auto;vertical-align:middle;border-radius:4px;margin-right:8px;"> 研究搜索智能体'
    '</div>'
    '<div class="navbar-right">'
    '<span class="navbar-dot"></span>'
    '<span class="navbar-badge">v1.0 · 实时搜索</span>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)


# ─── 主标题 ───
st.markdown(
    '<div class="hero-section">'
    f'<img src="{gif_data_uri}" style="height:48px;width:auto;vertical-align:middle;border-radius:6px;margin-bottom:8px;">'
    '<div class="hero-title">研究搜索智能体</div>'
    '<div class="hero-sub">'
    '真实联网搜索 <span class="sep">·</span> '
    '智能筛选 <span class="sep">·</span> '
    '自动总结小报</div>'
    '</div>',
    unsafe_allow_html=True,
)

# ─── 1. 查询输入区 ───
st.markdown('<div class="search-card">', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown('<div style="font-size:0.9rem;color:#868e96;font-weight:600;margin-bottom:0.3rem;">🔎 查询关键词</div>', unsafe_allow_html=True)
    query = st.text_input("", placeholder="例如：热泵、太阳能、机器学习...", label_visibility="collapsed")

with col2:
    st.markdown('<div style="font-size:0.9rem;color:#868e96;font-weight:600;margin-bottom:0.3rem;">📄 搜索数量</div>', unsafe_allow_html=True)
    search_top_n = st.number_input(
        "", min_value=5, max_value=50, value=20, step=5,
        label_visibility="collapsed",
        help="从搜索引擎获取的最大结果数量",
    )

with col3:
    st.markdown('<div style="font-size:0.9rem;color:#868e96;font-weight:600;margin-bottom:0.3rem;">📖 读取正文</div>', unsafe_allow_html=True)
    read_top_k = st.number_input(
        "读取正文", min_value=1, max_value=20, value=15, step=1,
        label_visibility="collapsed",
        help="尝试读取正文的前 N 条结果",
    )

_, btn_col, _ = st.columns([1, 2, 1])
with btn_col:
    search_clicked = st.button("🚀 开始搜索", type="primary", use_container_width=True)

st.markdown('</div>', unsafe_allow_html=True)

# ─── 主搜索逻辑 ───
if search_clicked and query:
    status_placeholder = st.empty()
    progress_bar = st.progress(0)
    _t0 = time.time()

    try:
        status_placeholder.info("📡 步骤 1/4 · 调用 OpenAlex API 搜索...")
        raw_results = search_engine.search_openalex(query, top_n=search_top_n)
        progress_bar.progress(15)

        if not raw_results:
            st.error("❌ OpenAlex API 未返回任何结果，请检查网络连接或稍后重试。")
            st.stop()

        status_placeholder.info(f"📋 步骤 2/4 · 解析 {len(raw_results)} 条搜索结果...")
        parsed_results = search_engine.parse_results(raw_results, top_n=search_top_n)
        progress_bar.progress(30)

        if not parsed_results:
            st.error("❌ 解析后无有效结果。")
            st.stop()

        status_placeholder.info(f"📖 步骤 3/4 · 并行读取前 {read_top_k} 条正文...")
        filtered_results, debug_info = ranker.rank_and_filter(
            parsed_results, query, read_top_k=read_top_k
        )
        progress_bar.progress(70)

        status_placeholder.info("📝 步骤 4/4 · 生成总结小报...")
        report = summarizer.generate_summary(query, parsed_results, filtered_results, debug_info)
        progress_bar.progress(90)

        _elapsed = time.time() - _t0
        status_placeholder.success(f"✅ 搜索完成！（耗时 {_elapsed:.1f} 秒）")
        debug_info["elapsed_seconds"] = round(_elapsed, 1)
        progress_bar.progress(100)
        time.sleep(0.3)
        status_placeholder.empty()
        progress_bar.empty()

    except Exception as e:
        st.error(f"❌ 搜索过程出错: {str(e)}")
        st.stop()

    # ─── 2. 搜索状态区 ───
    st.markdown(
        '<div class="section-header">'
        '<span class="accent-bar"></span> 📊 搜索状态'
        '</div>',
        unsafe_allow_html=True,
    )
    status_cols = st.columns(5)
    metrics = [
        ("🎯", query, "当前查询"),
        ("📄", debug_info.get("total_before_filter", 0), "搜索结果"),
        ("📖", sum(1 for r in filtered_results if r.content_read_success), "成功读取"),
        ("✅", len(filtered_results), "最终保留"),
        ("⚡", f"{debug_info.get('elapsed_seconds', '?')}s", "总耗时"),
    ]
    for col, (icon, value, label) in zip(status_cols, metrics):
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="icon">{icon}</div>'
                f'<div class="value">{value}</div><div class="label">{label}</div></div>',
                unsafe_allow_html=True,
            )

    # ─── 3. 总结小报区 ───
    st.markdown(
        '<div class="section-header">'
        '<span class="accent-bar"></span> 📰 总结小报'
        '</div>',
        unsafe_allow_html=True,
    )
    report_text = summarizer.format_summary_report(report)
    st.markdown(f'<div class="report-card">{report_text}</div>', unsafe_allow_html=True)

    # ─── 4. 搜索结果区 ───
    st.markdown(
        '<div class="section-header">'
        '<span class="accent-bar"></span> 📄 搜索结果明细'
        '</div>',
        unsafe_allow_html=True,
    )

    if filtered_results:
        for i, r in enumerate(filtered_results):
            # 来源标签（使用 search_engine 自动分类的标签）
            style_map = {
                "government": "gov", "education": "edu", "research": "research",
                "journal": "journal", "industry": "industry", "news": "news",
            }
            css_cls = style_map.get(r.source_type, "other")
            type_label = r.source_type_label or r.source_type
            read_cls = "yes" if r.content_read_success else "no"
            read_txt = "✅ 已读取" if r.content_read_success else "❌ 未读取"

            # 评分颜色
            score = r.relevance_score
            if score >= 8: color = "#2f9e44"
            elif score >= 5: color = "#4a6cf7"
            elif score >= 3: color = "#e67700"
            else: color = "#868e96"
            bar_w = min(score / 12 * 100, 100)

            st.markdown(
                f'<div class="result-card">'
                f'<div class="top-row">'
                f'<div class="rank-num">{r.rank}</div>'
                f'<div class="title-area">'
                f'<div class="result-title">{r.title}</div>'
                f'<div class="result-meta">'
                f'<span class="source-tag {css_cls}">{type_label}</span>'
                f'<span class="read-badge {read_cls}">{read_txt}</span>'
                f'<span class="result-domain">{r.domain}</span>'
                f'</div>'
                f'<div class="score-bar-wrap">'
                f'<div class="score-bar"><div class="score-bar-fill" style="width:{bar_w}%;background:{color};"></div></div>'
                f'<span class="score-text">{score}</span>'
                f'</div>'
                f'</div></div></div>',
                unsafe_allow_html=True,
            )

            with st.expander("详情", expanded=False):
                st.markdown(f"**标题**：{r.title}")
                st.markdown(f"**URL**：[{r.url}]({r.url})")
                st.markdown(f"**域名**：`{r.domain}`")

                # 元信息行
                meta_parts = []
                if r.publication_year:
                    meta_parts.append(f"📅 {r.publication_year}")
                if r.authors:
                    meta_parts.append(f"👤 {r.authors}")
                if r.cited_by_count:
                    meta_parts.append(f"📊 被引{r.cited_by_count}次")
                if meta_parts:
                    st.markdown(" · ".join(meta_parts))

                cols = st.columns(4)
                cols[0].markdown(f"**来源**  \n{type_label}")
                cols[1].markdown(f"**评分**  \n**{r.relevance_score}**")
                cols[2].markdown(f"**排序**  \n#{r.rank}")
                cols[3].markdown(f"**正文**  \n{'✅ 已读取' if r.content_read_success else '❌ 未读取'}")
                st.markdown("**摘要**")
                st.markdown(f"> {r.snippet[:300]}{'...' if len(r.snippet) > 300 else ''}")
                if r.content_read_success:
                    st.markdown("**正文预览**")
                    cp = r.content[:500] if r.content else ""
                    st.text(cp + ("..." if r.content and len(r.content) > 500 else ""))
                else:
                    reason = r.content_read_fail_reason or "未尝试读取"
                    st.info(f"⚠️ {reason}")
    else:
        st.warning("没有可展示的搜索结果。")

    # ─── 4.5 结论与建议区 ───
    st.markdown(
        '<div class="section-header">'
        '<span class="accent-bar"></span> 💡 当前结论 · 不确定点 · 后续建议'
        '</div>',
        unsafe_allow_html=True,
    )
    conc_cols = st.columns(3)
    card_style = (
        "background:white;border-radius:8px;padding:1rem 1.2rem;"
        "box-shadow:0 1px 4px rgba(0,0,0,0.08);height:100%;"
    )
    with conc_cols[0]:
        st.markdown(
            f'<div style="{card_style}border-left:5px solid #2f9e44;">'
            f'<h4 style="color:#2f9e44;margin:0 0 0.5rem 0;font-size:1rem;">📋 当前结论</h4>'
            f'<p style="font-size:0.85rem;color:#333;line-height:1.7;margin:0;">{report.conclusion}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with conc_cols[1]:
        st.markdown(
            f'<div style="{card_style}border-left:5px solid #e67700;">'
            f'<h4 style="color:#e67700;margin:0 0 0.5rem 0;font-size:1rem;">⚠️ 不确定点</h4>'
            f'<p style="font-size:0.85rem;color:#333;line-height:1.7;margin:0;">{report.uncertainties}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with conc_cols[2]:
        st.markdown(
            f'<div style="{card_style}border-left:5px solid #4a6cf7;">'
            f'<h4 style="color:#4a6cf7;margin:0 0 0.5rem 0;font-size:1rem;">🚀 后续建议</h4>'
            f'<p style="font-size:0.85rem;color:#333;line-height:1.7;margin:0;">{report.suggestions}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # ─── 5. 调试信息区 ───
    with st.expander("🔧 调试信息", expanded=False):
        st.markdown("**搜索引擎**：OpenAlex")
        st.code(f"总耗时: {debug_info.get('elapsed_seconds', '?')}s")
        st.markdown("**查询关键词**")
        st.code(f"关键词列表: {debug_info.get('query_keywords', [])}")
        st.code(f"关键词数量: {debug_info.get('keyword_count', 0)}")
        st.markdown("**命中情况**")
        st.code(
            f"标题命中关键词: {debug_info.get('title_match_count', 0)}\n"
            f"摘要命中关键词: {debug_info.get('snippet_match_count', 0)}"
        )
        st.markdown("**排序依据**")
        st.code(
            "1. 标题关键词命中: +3分/个\n"
            "2. 摘要关键词命中: +2分/个\n"
            "3. 正文关键词命中: +1分/个\n"
            "4. 被引次数加分: min(被引/20, 3)\n"
            "5. 来源可信度权重: 政府x2.0~新闻x0.8"
        )
        cite_stats = debug_info.get("citation_stats", {})
        if cite_stats:
            st.markdown("**被引统计**")
            st.code(
                f"总被引: {cite_stats.get('total_citations', 0)}\n"
                f"最高被引: {cite_stats.get('max_citations', 0)}\n"
                f"平均被引: {cite_stats.get('avg_citations', 0)}"
            )
        st.markdown("**失败读取原因**")
        failed = [r for r in filtered_results if not r.content_read_success and r.content_read_fail_reason]
        if failed:
            for r in failed[:10]:
                st.code(f"[#{r.rank}] {r.title[:50]}: {r.content_read_fail_reason}")
        else:
            st.code("无读取失败的记录")

elif search_clicked and not query:
    st.warning("⚠️ 请输入搜索关键词")

# ─── Footer ───
st.markdown(
    '<div class="footer">'
    '研究搜索智能体 · 数据来源 OpenAlex · 真实联网搜索 · 自动总结生成'
    '</div>',
    unsafe_allow_html=True,
)

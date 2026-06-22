"""
生成大作业汇报 PPT — 研究型搜索智能体（新版：OpenAlex + 多轮优化历程）
三个部分：1. 智能体的介绍  2. 智能体是如何优化的  3. 做这个智能体的心得体会
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
import os

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# ── 明亮的配色方案 ──
PAGE_BG      = RGBColor(0xFF, 0xFF, 0xFF)   # 纯白背景
ACCENT       = RGBColor(0xE8, 0xA0, 0x00)   # 暖金色（标题/装饰）
TITLE_CLR    = RGBColor(0x1A, 0x3A, 0x6A)   # 深蓝（正文标题）
DARK_TEXT    = RGBColor(0x22, 0x22, 0x22)   # 正文文字
MED_GRAY     = RGBColor(0x66, 0x66, 0x66)   # 副标题/说明
YELLOW_TAG   = RGBColor(0xFF, 0xD9, 0x3D)   # 亮黄高亮
RED_TAG      = RGBColor(0xE0, 0x4D, 0x4D)   # 红色强调

# 卡片底色（柔和浅色）
CARD_BLUE    = RGBColor(0xEB, 0xF3, 0xFF)   # 浅蓝
CARD_YELLOW  = RGBColor(0xFF, 0xF6, 0xE0)   # 浅黄
CARD_TEAL    = RGBColor(0xE0, 0xF5, 0xF2)   # 浅青
CARD_PURPLE  = RGBColor(0xF3, 0xEE, 0xFF)   # 浅紫
CARD_PINK    = RGBColor(0xFF, 0xED, 0xF0)   # 浅粉
CARD_GREEN   = RGBColor(0xE8, 0xF5, 0xE9)   # 浅绿

# 旧名称兼容（指向明亮配色，无需逐个修改引用）
DARK_BG      = PAGE_BG      # 背景统一纯白
LIGHT_GRAY   = MED_GRAY     # 副标题用中灰
CARD_DARK    = CARD_BLUE    # 暗色卡片改用浅蓝
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)  # 纯白


# ── 工具函数 ──
def set_slide_bg(slide, color=PAGE_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_title_shape(slide, text, left=0.5, top=0.3, width=12.3, height=0.8,
                    font_size=36, color=ACCENT):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top),
                                     Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = True
    return txBox


def add_subtitle_shape(slide, text, left=0.5, top=1.1, width=12.3, height=0.5,
                       font_size=18, color=MED_GRAY):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top),
                                     Inches(width), Inches(height))
    tf = txBox.text_frame
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    return txBox


def add_body_text(slide, lines, left=0.7, top=1.8, width=11.9, height=5.0,
                  font_size=16, color=DARK_TEXT):
    """带内边距的正文文本框"""
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top),
                                     Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(180000)
    tf.margin_right = Emu(180000)
    tf.margin_top = Emu(120000)
    tf.margin_bottom = Emu(120000)
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.space_after = Pt(6)
    return txBox


def add_card(slide, title, content_lines, left, top, width, height,
             title_color=ACCENT, content_color=DARK_TEXT, bg_color=None,
             title_size=16, content_size=14):
    """带内边距的卡片，文字严格在框内部"""
    if bg_color:
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(left), Inches(top), Inches(width), Inches(height))
        shape.fill.solid()
        shape.fill.fore_color.rgb = bg_color
        shape.line.fill.background()
    # 标题（距顶部 0.12，左边距 0.18）
    margin_lr = 0.18
    txBox = slide.shapes.add_textbox(Inches(left + margin_lr), Inches(top + 0.10),
                                     Inches(width - margin_lr * 2), Inches(0.35))
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(title_size)
    p.font.bold = True
    p.font.color.rgb = title_color
    # 内容（紧接标题下方）
    content_top = top + 0.45
    content_h = height - 0.55
    txBox2 = slide.shapes.add_textbox(Inches(left + margin_lr), Inches(content_top),
                                      Inches(width - margin_lr * 2), Inches(content_h))
    tf2 = txBox2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = Emu(0)
    tf2.margin_right = Emu(0)
    tf2.margin_top = Emu(0)
    tf2.margin_bottom = Emu(0)
    for i, line in enumerate(content_lines):
        p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        p.text = line
        p.font.size = Pt(content_size)
        p.font.color.rgb = content_color
        p.space_after = Pt(3)
        p.space_before = Pt(0)


def add_box(slide, text, left, top, width, height, fill_color=ACCENT,
            font_color=DARK_TEXT, font_size=12):
    """带内边距和垂直居中，文字在框内部"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(120000)    # ~0.12 inch
    tf.margin_right = Emu(120000)
    tf.margin_top = Emu(60000)
    tf.margin_bottom = Emu(60000)
    tf.auto_size = None  # 禁止自动扩展
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = font_color
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER


def add_arrow(slide, left, top, width=0.3, height=0.3):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top),
                                     Inches(width), Inches(height))
    tf = txBox.text_frame
    p = tf.paragraphs[0]
    p.text = "→"
    p.font.size = Pt(24)
    p.font.color.rgb = ACCENT
    p.font.bold = True
    p.alignment = PP_ALIGN.CENTER


# ═══════════════════════════════════════════════
# ═══ Part 1: 智能体的介绍 ═══
# ═══════════════════════════════════════════════

# -- Slide 1: 封面 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, PAGE_BG)
add_title_shape(slide, "研究型搜索智能体", left=1, top=1.5,
                font_size=48, color=ACCENT)
add_subtitle_shape(slide, "真实联网搜索 → 智能筛选排序 → 自动总结小报",
                   left=1, top=2.4, font_size=22)
add_body_text(slide, [
    "第二部分 · 大作业汇报",
    "",
    "汇报日期：2025年6月",
    "开发工具：Python + Streamlit + OpenAlex API + Trafilatura",
], left=1, top=3.2, font_size=18)
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                               Inches(1), Inches(2.15),
                               Inches(3), Inches(0.04))
shape.fill.solid()
shape.fill.fore_color.rgb = ACCENT
shape.line.fill.background()

# -- Slide 2: 目录 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "汇报大纲")
add_body_text(slide, [
    "第一部分：智能体的介绍",
    "    1.1  项目背景与目标",
    "    1.2  系统架构设计与模块说明",
    "    1.3  核心功能概览",
    "",
    "第二部分：智能体是如何优化的",
    "    2.1  速度优化（288s → 40s）",
    "    2.2  读取成功率优化（多URL降级 + 并行架构）",
    "    2.3  数据质量优化（被引次数 + 来源分类 + 元信息）",
    "",
    "第三部分：做这个智能体的心得体会",
    "    3.1  技术层面的收获",
    "    3.2  工程思维的转变",
], left=1.5, top=1.8, font_size=20)

# -- Slide 3: 第一部分 标题页 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "第一部分", left=1, top=2.0,
                font_size=36, color=LIGHT_GRAY)
add_title_shape(slide, "智能体的介绍", left=1, top=2.7,
                font_size=48, color=ACCENT)
add_body_text(slide, [
    "OpenAlex 学术搜索 → 智能筛选排序 → 自动总结小报",
], left=1, top=3.8, font_size=22, color=YELLOW_TAG)
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                               Inches(1), Inches(3.65),
                               Inches(3), Inches(0.04))
shape.fill.solid()
shape.fill.fore_color.rgb = ACCENT
shape.line.fill.background()

# -- Slide 4: 项目背景与目标 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "1.1 项目背景与目标")
add_card(slide, "项目背景", [
    "□ 传统搜索引擎结果繁杂，需要人工逐一筛选和阅读",
    "□ 信息获取效率低，难以快速形成结构化认知",
    "□ 缺乏来源可信度自动评估机制",
    "□ 需要一款能「搜索→筛选→总结」一键完成的智能工具",
], left=0.5, top=1.8, width=5.8, height=2.5, bg_color=CARD_BLUE)
add_card(slide, "项目目标", [
    "▣ 基于 OpenAlex 学术数据库实现真实联网搜索",
    "▣ 智能相关性评分 + 来源可信度加权 + 被引次数加权",
    "▣ 多URL降级自动抓取网页正文",
    "▣ 生成结构化总结小报（发现/结论/建议）",
    "▣ 直观的 Web 交互界面（Streamlit）",
], left=6.8, top=1.8, width=5.8, height=2.5, bg_color=CARD_TEAL)
add_card(slide, "技术栈", [
    "• 搜索引擎：OpenAlex API（免费学术开放目录）",
    "• 前端框架：Streamlit",
    "• 正文提取：Trafilatura + BeautifulSoup（降级）",
    "• HTTP 请求：Requests",
    "• 并发架构：ThreadPoolExecutor + as_completed",
    "• 数据模型：Python dataclass",
], left=0.5, top=4.7, width=12.3, height=2.5, bg_color=CARD_PURPLE)

# -- Slide 5: 系统架构 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "1.2 系统架构设计与模块说明")

arch_modules = [
    ("搜索层\nsearch_engine.py\nOpenAlex API", ACCENT),
    ("筛选层\nranker.py\n评分+过滤+排序", RGBColor(0xEB, 0xA0, 0x00)),
    ("读取层\nranker.py\n并行URL降级", RGBColor(0x00, 0x8B, 0x8B)),
    ("总结层\nsummarizer.py\n生成小报", RGBColor(0x6A, 0x5A, 0xCD)),
]
for i, (text, color) in enumerate(arch_modules):
    add_box(slide, text, 0.5 + i * 3.2, 1.8, 2.8, 1.4,
            fill_color=color, font_color=RGBColor(0xFF, 0xFF, 0xFF))
    if i < 3:
        add_arrow(slide, 3.35 + i * 3.2, 2.2)

add_card(slide, "① 搜索层", [
    "• 调用 OpenAlex API (https://api.openalex.org/works)",
    "• 参数：search 关键词 + sort=relevance_score:desc",
    "• 解析 response.json() 提取标题/摘要/URL/被引等",
    "• 倒排索引解码 → 可读摘要文本",
], left=0.5, top=3.8, width=2.9, height=2.5, bg_color=CARD_DARK)
add_card(slide, "② 筛选层", [
    "• 自动排除无效页面（登录页/导航页/广告页）",
    "• 关键词命中评分：标题+3/摘要+2/正文+1",
    "• 被引次数加分：min(被引/20, 3)",
    "• 来源可信度加权：政府×2.0 ~ 新闻×0.8",
], left=3.6, top=3.8, width=2.9, height=2.5, bg_color=CARD_DARK)
add_card(slide, "③ 读取层", [
    "• ThreadPoolExecutor 并行读取（最多 8 线程）",
    "• 每篇最多试 6 个候选 URL，预算 6s",
    "• 全局硬截止时间 40s，shutdown(wait=False)",
    "• Trafilatura 优先 + BeautifulSoup 降级",
], left=6.7, top=3.8, width=2.9, height=2.5, bg_color=CARD_DARK)
add_card(slide, "④ 总结层", [
    "• 基于正文做词频统计发现核心主题",
    "• 列出重要来源（带被引/年份/作者信息）",
    "• 生成基于真实数据的结论",
    "• 给出不确定项和后续搜索建议",
], left=9.8, top=3.8, width=2.9, height=2.5, bg_color=CARD_DARK)

# -- Slide 6: 核心功能概览 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "1.3 核心功能概览")
add_card(slide, "Web 交互界面（Streamlit）", [
    "• 搜索栏：输入关键词即可发起搜索",
    "• 参数调节：搜索数量(1-50)、读取正文数(1-20) 实时可调",
    "• 状态指标：总结果数、成功读取数、保留数、总耗时",
    "• 结果卡片：来源标签 + 评分进度条 + 已读/未读标识",
    "• 展开详情：发表年份、作者、被引次数、摘要全文",
], left=0.5, top=1.8, width=5.8, height=2.5, bg_color=CARD_BLUE)
add_card(slide, "自动总结小报", [
    "• 搜索概况：总结果数、读取数、保留数",
    "• 来源分布：政府/教育/研究/期刊/行业/新闻",
    "• 被引统计：总被引、最高被引、平均被引",
    "• 核心发现：基于真实正文的词频分析",
    "• 结论：时间跨度 + 累计被引 + 主题方向",
], left=6.8, top=1.8, width=5.8, height=2.5, bg_color=CARD_TEAL)
add_card(slide, "调试信息区", [
    "• 总耗时统计",
    "• 关键词列表及命中次数",
    "• 评分排序规则说明",
    "• 被引统计（总/最高/平均）",
    "• 失败读取原因排查",
], left=0.5, top=4.7, width=5.8, height=2.5, bg_color=CARD_PURPLE)
add_card(slide, "数据模型（SearchResult）", [
    "• 基础字段：title, url, domain, snippet",
    "• 来源字段：source_type, source_type_label",
    "• 质量字段：cited_by_count, publication_year, authors",
    "• 读取字段：content, content_read_success, all_urls",
    "• 评分字段：relevance_score, rank",
], left=6.8, top=4.7, width=5.8, height=2.5, bg_color=CARD_PURPLE)


# ═══════════════════════════════════════════════
# ═══ Part 2: 智能体是如何优化的 ═══
# ═══════════════════════════════════════════════

# -- Slide 7: Part 2 标题页 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "第二部分", left=1, top=2.0,
                font_size=36, color=LIGHT_GRAY)
add_title_shape(slide, "智能体是如何优化的", left=1, top=2.7,
                font_size=48, color=ACCENT)
add_body_text(slide, [
    "三大优化方向：速度 → 成功率 → 数据质量",
], left=1, top=3.8, font_size=22, color=YELLOW_TAG)
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                               Inches(1), Inches(3.65),
                               Inches(3), Inches(0.04))
shape.fill.solid()
shape.fill.fore_color.rgb = ACCENT
shape.line.fill.background()

# -- Slide 8: 速度优化总览 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "2.1 速度优化 — 从 288s 到 40s")

add_card(slide, "⛔ 初始状态（第1轮）", [
    "• 串行读取，5s 超时",
    "• stream=True 导致 chunked 卡死",
    "• socket.setdefaulttimeout 不生效",
    "• 不限制响应大小，下载大 HTML",
    "→ 总耗时：288 秒",
], left=0.5, top=1.8, width=3.8, height=2.5, bg_color=CARD_PINK)
add_card(slide, "🔧 第1轮优化", [
    "• 单请求超时 5s → 3s",
    "• 连接超时分离 (connect=3, read=5)",
    "• 限制响应 300KB / 5000字符",
    "• trafilatura no_fallback=True",
    "• 并行 ThreadPoolExecutor（8线程）",
    "→ 总耗时：103 秒",
], left=4.6, top=1.8, width=3.8, height=2.5, bg_color=CARD_YELLOW)
add_card(slide, "🔧 第2轮优化", [
    "• 单请求超时 3s → 2s",
    "• 去掉 stream=True 避免卡死",
    "• Connection: close 防 keep-alive",
    "• as_completed + 硬截止时间",
    "• shutdown(wait=False) 不等待",
    "→ 总耗时：40 秒",
], left=8.7, top=1.8, width=4.0, height=2.5, bg_color=CARD_GREEN)

add_card(slide, "关键优化点详解", [
    "▸ as_completed 模式：用 for f in as_completed(futures) + deadline 判断",
    "   取代 with ThreadPoolExecutor()，避免退出时等待所有任务完成",
    "▸ shutdown(wait=False)：主线程完成任务后不等待未完成的 worker",
    "   之前：8 线程中有 3 个卡住 → 整个搜索卡住",
    "   之后：前 5 篇快速完成 → shutdown 不等待，直接返回",
    "▸ 单请求 2s 快速失败 + 每篇预算 6s = 快速试错",
], left=0.5, top=4.7, width=12.3, height=2.5, bg_color=CARD_PURPLE)

# -- Slide 9: 读取成功率优化 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "2.2 读取成功率优化 — 多URL降级机制")

add_card(slide, "问题：URL 打不开", [
    "• 很多 landing_page_url 需要登录或付费",
    "• 部分 URL 返回 403/404",
    "• 部分 URL 重定向到 PDF 下载页",
    "• 之前只试 1 个 URL，失败了就没正文",
], left=0.5, top=1.8, width=3.8, height=2.2, bg_color=CARD_BLUE)
add_card(slide, "方案：从OpenAlex收集多候选URL", [
    "1) best_oa_location.pdf_url（优先级最高）",
    "2) best_oa_location.landing_page_url",
    "3) open_access.oa_url",
    "4) primary_location.pdf_url",
    "5) primary_location.landing_page_url",
    "6) doi.org URL（最后保底）",
], left=4.6, top=1.8, width=3.8, height=2.2, bg_color=CARD_TEAL)
add_card(slide, "方案：降级重试策略", [
    "• 按优先级收集 all_urls 列表",
    "• 每篇最多试 6 个 URL，预算 6s",
    "• 成功后更新 url 和 domain",
    "• 全部失败则标记失败原因",
    "• 8 线程同时工作，互不阻塞",
], left=8.7, top=1.8, width=4.0, height=2.2, bg_color=CARD_TEAL)

add_card(slide, "数据流对比（以搜索「热泵」为例）", [
    "之前：OpenAlex 返回 20 条 → 只有 1 个 URL → 3 篇成功",
    "之后：OpenAlex 返回 20 条 → 每篇 3-6 个候选 URL → 6-8 篇成功",
    "",
    "关键代码（ranker.py）：",
    "  def _fetch_and_rescore(r):",
    "      urls_to_try = [r.url] + [u for u in r.all_urls if u != r.url]",
    '      for attempt_url in urls_to_try[:6]:',
    "          if time.time() - t_start > 6: break",
    "          success, content = read_page_content_safe(attempt_url)",
    "          if success: ...; break",
], left=0.5, top=4.3, width=12.3, height=2.8, bg_color=CARD_PURPLE)

# -- Slide 10: 数据质量优化 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "2.3 数据质量优化")

add_card(slide, "⛔ 之前的问题", [
    "• 所有来源都标为「其他」",
    "• 评分只依赖关键词命中",
    "• 小报结论固定模板、信息空洞",
    "• 不知道论文的被引次数/年份/作者",
    "• 无法区分政府报告 vs 企业博客",
], left=0.5, top=1.8, width=3.8, height=2.5, bg_color=CARD_PINK)

add_card(slide, "✅ 改进1：来源自动分类", [
    "• 新增 _classify_source_type() 函数",
    "• 根据域名自动分类：",
    "  .gov → 政府机构",
    "  .edu → 教育机构",
    "  sciencedirect/springer → 研究机构",
    "  news/media/bbc → 新闻媒体",
    "• 每个结果带中文标签显示",
], left=4.6, top=1.8, width=3.8, height=2.5, bg_color=CARD_YELLOW)

add_card(slide, "✅ 改进2：被引次数加权评分", [
    "• 从 OpenAlex 解析 cited_by_count",
    "• 评分新增第4项：min(被引/20, 3)",
    "• 高被引论文自然排序更靠前",
    "• 调试区增加被引统计面板",
    "• 小报结论增加累计被引信息",
], left=8.7, top=1.8, width=4.0, height=2.5, bg_color=CARD_GREEN)

add_card(slide, "✅ 改进3：元信息展示", [
    "• publication_year → 时间跨度",
    "• authors（取前3位）→ 作者信息",
    "• source_type_label → 中文标签",
    "• 详情展开区：📅年份 · 👤作者 · 📊被引次数",
    "• 小报重要来源：2024 · 张三 · 被引56次",
], left=0.5, top=4.7, width=5.8, height=2.5, bg_color=CARD_BLUE)
add_card(slide, "✅ 改进4：总结小报智能升级", [
    "• 来源分布统计（政府2篇、研究5篇...）",
    "• 被引统计（总/最高/平均）",
    "• 时间跨度（2020-2025）",
    "• 结论基于真实数据生成：",
    "  「共筛选出{count}条，时间跨度{year_range}，",
    "   累计被引{total_cites}次」",
], left=6.8, top=4.7, width=5.8, height=2.5, bg_color=CARD_PURPLE)

# -- Slide 11: 优化历程流程图 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "优化历程一览 — 从 288s 到 40s 的演进")

# ── 步骤1：初始状态 ──
add_box(slide, "⛔ 初始版本\n288 秒", 0.5, 2.0, 2.8, 1.5,
        fill_color=RGBColor(0xE8, 0xA0, 0x00), font_color=RGBColor(0xFF, 0xFF, 0xFF), font_size=16)
add_card(slide, "问题", [
    "• 串行读取，无超时控制",
    "• stream=True 导致 chunked 卡死",
    "• socket 超时不生效",
    "• 不限制响应大小",
], left=0.5, top=3.8, width=2.8, height=2.2, bg_color=CARD_PINK, content_size=11)

# → 箭头1
add_arrow(slide, 3.4, 2.6)

# ── 步骤2：第1轮优化 ──
add_box(slide, "🔧 第1轮优化\n103 秒", 3.9, 2.0, 2.8, 1.5,
        fill_color=RGBColor(0xEB, 0xA0, 0x00), font_color=RGBColor(0xFF, 0xFF, 0xFF), font_size=16)
add_card(slide, "措施", [
    "• 超时 5s → 3s",
    "• 连接超时分离 (3, 5)",
    "• 限制 300KB / 5000字符",
    "• ThreadPoolExecutor(8线程)",
], left=3.9, top=3.8, width=2.8, height=2.2, bg_color=CARD_YELLOW, content_size=11)

# → 箭头2
add_arrow(slide, 6.8, 2.6)

# ── 步骤3：第2轮优化 ──
add_box(slide, "🔧 第2轮优化\n40 秒", 7.3, 2.0, 2.8, 1.5,
        fill_color=RGBColor(0x00, 0x8B, 0x8B), font_color=RGBColor(0xFF, 0xFF, 0xFF), font_size=16)
add_card(slide, "措施", [
    "• 超时 3s → 2s",
    "• 去掉 stream=True",
    "• Connection: close",
    "• as_completed + deadline",
    "• shutdown(wait=False)",
], left=7.3, top=3.8, width=2.8, height=2.2, bg_color=CARD_GREEN, content_size=11)

# → 箭头3
add_arrow(slide, 10.2, 2.6)

# ── 步骤4：最终状态 ──
add_box(slide, "✅ 当前版本\n40s + 质量提升", 10.7, 2.0, 2.4, 1.5,
        fill_color=RGBColor(0x6A, 0x5A, 0xCD), font_color=RGBColor(0xFF, 0xFF, 0xFF), font_size=14)
add_card(slide, "效果", [
    "• 20条搜索 → 8篇并行",
    "• 每篇试 6 个候选URL",
    "• 来源自动分类",
    "• 被引次数加权",
], left=10.7, top=3.8, width=2.4, height=2.2, bg_color=CARD_PURPLE, content_size=11)

# ── 底部关键技术总结 ──
add_card(slide, "⚡ 关键技术要点", [
    "▸ 单请求超时 10s→3s→2s，快速失败不等待",
    "▸ 限制响应 200KB + 正文截断，减少数据传输",
    "▸ 串行→并行 ThreadPoolExecutor(8线程)，shutdown(wait=False) 不卡死",
    "▸ as_completed + deadline 硬截止，超时即放弃",
], left=0.5, top=6.3, width=12.3, height=1.0, bg_color=CARD_BLUE, title_size=14, content_size=11)


# ═══════════════════════════════════════════════
# ═══ Part 3: 心得体会 ═══
# ═══════════════════════════════════════════════

# -- Slide 12: Part 3 标题页 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "第三部分", left=1, top=2.0,
                font_size=36, color=LIGHT_GRAY)
add_title_shape(slide, "做这个智能体的心得体会",
                left=1, top=2.7, font_size=48, color=ACCENT)
add_body_text(slide, [
    "技术、工程、方法论的全面成长",
], left=1, top=3.8, font_size=22, color=YELLOW_TAG)
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                               Inches(1), Inches(3.65),
                               Inches(3), Inches(0.04))
shape.fill.solid()
shape.fill.fore_color.rgb = ACCENT
shape.line.fill.background()

# -- Slide 13: 技术层面的收获 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "3.1 技术层面的收获")

add_card(slide, "🐍 Python 并发编程", [
    "• ThreadPoolExecutor 的 submit + as_completed 模式",
    "• shutdown(wait=False) 的适用场景和坑",
    "• 超时机制的多种实现方式对比",
    "• 线程间资源共享与竞态控制",
], left=0.5, top=1.8, width=3.8, height=2.5, bg_color=CARD_BLUE)
add_card(slide, "🌐 Web 技术实战", [
    "• OpenAlex API 的真实使用（参数、分页、限流）",
    "• 倒排索引解码（abstract_inverted_index）",
    "• Trafilatura vs BeautifulSoup 性能对比",
    "• HTTP 请求优化（Connection close、超时策略）",
], left=4.6, top=1.8, width=3.8, height=2.5, bg_color=CARD_TEAL)
add_card(slide, "📊 数据科学实践", [
    "• 关键词提取与中文分词处理",
    "• 文本相关性评分算法设计",
    "• 来源分类的规则引擎设计",
    "• 词频统计与主题发现",
], left=8.7, top=1.8, width=4.0, height=2.5, bg_color=CARD_PURPLE)

add_card(slide, "🎨 前端与产品思维", [
    "• Streamlit 组件化开发经验",
    "• 用户体验设计：状态反馈、进度提示、错误可视化",
    "• CSS 美化与响应式布局",
    "• 用户参数可调节设计（search_top_n / read_top_k）",
], left=0.5, top=4.7, width=5.8, height=2.5, bg_color=CARD_DARK)
add_card(slide, "🔧 调试与排错能力", [
    "• Python 的 __pycache__ 缓存导致字段不存在的排查",
    "• 线程卡死无法退出的根因分析",
    "• Streamlit label_visibility 警告处理",
    "• 网络请求超时与重试策略的系统性设计",
], left=6.8, top=4.7, width=5.8, height=2.5, bg_color=CARD_DARK)

# -- Slide 14: 工程思维的转变 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "3.2 工程思维的转变")

add_card(slide, "① 从「能跑就行」到「可观测」", [
    "▸ 初期：代码能跑出结果就行，没考虑监控",
    "▸ 中期：增加耗时统计、成功/失败计数",
    "▸ 后期：调试信息区展示所有关键指标",
    "▸ 原则：不可观测的系统无法优化",
], left=0.5, top=1.8, width=3.8, height=2.2, bg_color=CARD_BLUE)
add_card(slide, "② 从「串行思维」到「并行思维」", [
    "▸ 初期：一个个请求，串行处理",
    "▸ 中期：批量并行，但不知如何安全退出",
    "▸ 后期：as_completed + deadline 精细化控制",
    "▸ 原则：并行不是开多线程就行了",
], left=4.6, top=1.8, width=3.8, height=2.2, bg_color=CARD_TEAL)
add_card(slide, "③ 从「单一方案」到「多策略降级」", [
    "▸ 初期：一个 URL 读不到就算了",
    "▸ 中期：提供备用 URL 列表",
    "▸ 后期：多字段收集 + 重试 + 降级 + 快速失败",
    "▸ 原则：任何一个环节都需要 Plan B 和 Plan C",
], left=8.7, top=1.8, width=4.0, height=2.2, bg_color=CARD_PURPLE)

add_card(slide, "④ 从「功能优先」到「质量优先」", [
    "▸ 初期：能搜到结果就行",
    "▸ 中期：提高搜索速度和成功读取率",
    "▸ 后期：增加被引次数、来源分类、作者年份等元信息",
    "▸ 原则：数据质量比功能数量更重要",
], left=0.5, top=4.4, width=3.8, height=2.0, bg_color=CARD_DARK)
add_card(slide, "⑤ 从「闭门造车」到「善用工具」", [
    "▸ 学会选择合适的免费学术 API（OpenAlex）",
    "▸ 懂得用 Trafilatura 而不用自己写正文提取",
    "▸ 利用 Streamlit 快速搭建原型",
    "▸ 原则：不要重复造轮子，但要理解轮子",
], left=4.6, top=4.4, width=3.8, height=2.0, bg_color=CARD_DARK)
add_card(slide, "⑥ 从「一次交付」到「持续迭代」", [
    "▸ 用户反馈 1：太慢了 → 加速",
    "▸ 用户反馈 2：还是慢 → 再加速",
    "▸ 用户反馈 3：成功读太少 → 加降级",
    "▸ 用户反馈 4：数据质量差 → 加元信息",
    "▸ 原则：软件开发是持续对话的过程",
], left=8.7, top=4.4, width=4.0, height=2.0, bg_color=CARD_DARK)

# -- Slide 15: 关键数字 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "关键数据一览")

# 大数字卡片
metrics = [
    ("288s→40s", "总耗时\n7倍提速", RGBColor(0xE8, 0xA0, 0x00)),
    ("20条", "搜索数量\nOpenAlex API", RGBColor(0xEB, 0xA0, 0x00)),
    ("8篇并行", "正文读取\n6个候选URL", RGBColor(0x00, 0x8B, 0x8B)),
    ("6个维度", "评分机制\n关键词+被引+类型", RGBColor(0x6A, 0x5A, 0xCD)),
]
for i, (big_num, desc, color) in enumerate(metrics):
    add_box(slide, f"{big_num}\n\n{desc}",
            left=0.8 + i * 3.2, top=2.0, width=2.8, height=2.5,
            fill_color=color, font_color=RGBColor(0xFF, 0xFF, 0xFF), font_size=18)

add_card(slide, "迭代轮次", [
    "▸ 共经历 4 轮用户反馈驱动的优化迭代",
    "▸ 修改文件：search_engine.py × 4 / ranker.py × 3",
    "  app.py × 3 / summarizer.py × 2 / models.py × 2",
    "▸ 每次优化都有明确的量化指标（耗时/成功率/数据质量）",
], left=0.5, top=5.0, width=5.8, height=2.2, bg_color=CARD_BLUE)
add_card(slide, "总结", [
    "▸ 搜索 - 筛选 - 读取 - 总结 全链路打通",
    "▸ 可观察、可配置、可降级的工程化设计",
    "▸ 真实联网、真实数据、真实可用的演示系统",
], left=6.8, top=5.0, width=5.8, height=2.2, bg_color=CARD_TEAL)

# -- Slide 16: 结尾 --
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_slide_bg(slide, DARK_BG)
add_title_shape(slide, "谢谢！", left=1, top=2.5,
                font_size=60, color=ACCENT)
add_subtitle_shape(slide, "Questions & Discussion",
                   left=1, top=3.5, font_size=28)
add_body_text(slide, [
    "项目地址：D:\\nuantong\\research-agent",
    "核心文件：app.py / search_engine.py / ranker.py / summarizer.py / models.py",
], left=1, top=4.5, font_size=18, color=MED_GRAY)
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                               Inches(1), Inches(3.35),
                               Inches(3), Inches(0.04))
shape.fill.solid()
shape.fill.fore_color.rgb = ACCENT
shape.line.fill.background()


# ── 保存 ──
output_dir = os.path.dirname(os.path.abspath(__file__))
output_path = os.path.join(output_dir, "研究型搜索智能体_汇报.pptx")
# 如果文件被占用，先尝试删除
if os.path.exists(output_path):
    try:
        os.remove(output_path)
    except PermissionError:
        output_path = os.path.join(output_dir, "研究型搜索智能体_汇报_v2.pptx")
prs.save(output_path)
print(f"✅ PPT saved to: {output_path}")

"""小报总结生成模块

基于搜索结果和已读取的正文内容，自动生成结构化的研究总结小报。
不使用 LLM，而是通过对真实搜索结果的文本分析来生成有信息量的总结。
"""
import re
from collections import Counter
from typing import Optional

from models import SearchResult, SearchSummary, SummaryReport


def _extract_key_sentences(text: str, max_sentences: int = 20) -> list[str]:
    """从文本中提取关键句子

    优先选取包含更多信息量的句子（有数据、有结论的句子）。
    """
    if not text:
        return []

    # 按中英文句号、问号、感叹号、分句
    sentences = re.split(r'(?<=[。！？.!?])\s*', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 15]

    if not sentences:
        return []

    # 评分：包含数字/百分比的句子更可能是有信息量的句子
    def score_sentence(s: str) -> float:
        score = 0.0
        # 包含数字
        if re.search(r'\d+', s):
            score += 2.0
        # 包含百分比
        if '%' in s or '％' in s:
            score += 1.5
        # 包含结论性词汇
        if any(kw in s for kw in ['表明', '显示', '发现', '提出', '表明', '因此', '结果', '结论']):
            score += 1.0
        # 较长的句子通常包含更多信息
        if len(s) > 50:
            score += 0.5
        return score

    scored = [(s, score_sentence(s)) for s in sentences]
    scored.sort(key=lambda x: x[1], reverse=True)

    return [s for s, _ in scored[:max_sentences]]


def _extract_keywords(texts: list[str], top_n: int = 20) -> list[str]:
    """从多个文本中提取重要关键词

    使用词频统计，过滤停用词。
    """
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
        'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'can', 'could', 'may', 'might', 'shall', 'should', 'about',
        'this', 'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their',
        'we', 'our', 'you', 'your', 'he', 'she', 'his', 'her', 'not', 'no',
        '也', '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都',
        '一', '个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
        '没有', '看', '好', '自己', '这', '他', '她', '它', '们', '为', '以',
        '及', '与', '被', '把', '但', '而', '所', '如', '对', '将', '能', '可',
        '其', '中', '等', '从', '之', '或', '还', '让', '吗', '啊', '哦',
    }

    all_words = []
    for text in texts:
        if not text:
            continue
        text_lower = text.lower()
        # 英文单词
        words = re.findall(r'[a-z]{3,}', text_lower)
        # 中文双字词及以上
        chinese_bigrams = re.findall(r'[\u4e00-\u9fff]{2,}', text)

        all_words.extend(w for w in words if w not in stop_words and len(w) > 2)
        all_words.extend(w for w in chinese_bigrams if w not in stop_words)

    counter = Counter(all_words)
    return [word for word, _ in counter.most_common(top_n)]


def _find_common_themes(
    keywords: list[str],
    top_results: list[SearchResult],
) -> list[str]:
    """基于关键词和结果内容，提炼共同主题/发现（增强版，最多10条）"""
    themes: list[str] = []

    if not top_results:
        return themes

    # 收集所有可用的文本
    all_titles = [r.title for r in top_results if r.title]
    all_snippets = [r.snippet for r in top_results if r.snippet]
    all_contents = [r.content for r in top_results if r.content_read_success and r.content]

    # 使用顶级关键词构建发现
    top_keywords = keywords[:15]

    # 主题1：基于关键词的学科领域分析
    domain_kws = [kw for kw in top_keywords if len(kw) > 1]
    if len(domain_kws) >= 3:
        kw_str = "、".join(domain_kws[:5])
        themes.append(
            f"搜索结果围绕「{kw_str}」等关键词展开，"
            f"表明该主题涉及多维度研究内容。"
        )

    # 主题2：基于标题分析文献类型
    title_text = " ".join(all_titles)
    trend_indicators = ['review', 'survey', '进展', '趋势', '综述', '研究', 'analysis', 'development']
    trend_matches = [t for t in trend_indicators if t.lower() in title_text.lower()]
    if trend_matches:
        themes.append(
            f"搜索结果中包含多篇综述性和研究分析类文献，"
            f"反映出该主题已有较为系统的学术研究积累。"
        )

    # 主题3：标题中高频实词提取
    title_words = re.findall(r'[a-zA-Z]{4,}|[\u4e00-\u9fff]{2,}', title_text.lower())
    title_counter = Counter(w for w in title_words if w not in {
        'with', 'from', 'based', 'using', 'this', 'that', 'study', 'research',
        'analysis', 'approach', 'method', 'application', 'review', 'survey',
        'system', 'model', 'development', 'performance', 'effect', 'comparison',
        'evaluation', 'optimization', 'design', 'data', 'results',
    })
    common_title_words = [w for w, _ in title_counter.most_common(5)]
    if len(common_title_words) >= 3:
        themes.append(
            f"标题中高频出现「{'、'.join(common_title_words[:5])}」等词汇，"
            f"说明这些是该主题关注的核心概念。"
        )

    # 主题4：基于来源域名分析
    domains = [r.domain for r in top_results]
    edu_count = sum(1 for d in domains if '.edu' in d)
    org_count = sum(1 for d in domains if '.org' in d)
    gov_count = sum(1 for d in domains if '.gov' in d)
    if edu_count > 0 or org_count > 0 or gov_count > 0:
        parts = []
        if edu_count: parts.append(f"{edu_count}个教育机构")
        if org_count: parts.append(f"{org_count}个研究组织")
        if gov_count: parts.append(f"{gov_count}个政府机构")
        themes.append(
            f"来源分析：{'、'.join(parts)}，"
            f"信息来源具有学术权威性。"
        )

    # 主题5：基于摘要中的方法/方法论词汇
    snippet_text = " ".join(all_snippets)
    method_words = ['method', 'approach', 'model', 'system', 'methodology', 'framework',
                    'algorithm', 'experiment', 'simulation', 'optimization',
                    '方法', '模型', '系统', '算法', '实验', '优化', '仿真']
    method_matches = [m for m in method_words if m.lower() in snippet_text.lower()]
    if len(method_matches) >= 2:
        themes.append(
            f"研究方法涉及「{'、'.join(method_matches[:5])}」等技术方向，"
            f"呈现方法多样性。"
        )

    # 主题6：基于内容的新发现——提取各篇最有信息量的句子
    if all_contents:
        full_content = " ".join(all_contents)
        finding_sentences = _extract_key_sentences(full_content, max_sentences=8)
        if finding_sentences:
            # 取前2句最有信息量的
            for i, sent in enumerate(finding_sentences[:2]):
                themes.append(
                    f"研究文献指出：{sent[:150]}…"
                )

    # 主题7：被引/年份趋势分析
    years = [r.publication_year for r in top_results if r.publication_year]
    if years:
        recent = sum(1 for y in years if y >= 2022)
        if recent >= 3:
            themes.append(
                f"近三年（2022-至今）有{recent}篇相关文献，"
                f"该主题研究活跃度较高，持续有新成果产出。"
            )
        elif recent > 0:
            themes.append(
                f"近三年有{recent}篇文献，该主题仍在持续发展。"
            )

    # 主题8：标题中的技术/应用方向分析
    tech_indicators = ['system', 'design', 'algorithm', 'framework', 'platform',
                       'tool', 'technique', 'technology', 'implementation',
                       '系统', '设计', '算法', '平台', '技术', '实现']
    tech_matches = [t for t in tech_indicators if t.lower() in title_text.lower()]
    if len(tech_matches) >= 2:
        themes.append(
            f"标题中包含「{'、'.join(tech_matches[:4])}」等技术实现类词汇，"
            f"表明该主题有较强的工程应用导向。"
        )

    # 主题9：被引聚焦
    cites = [r.cited_by_count for r in top_results if r.cited_by_count > 0]
    if cites:
        avg_cite = sum(cites) / len(cites)
        max_cite = max(cites)
        if max_cite >= 50:
            themes.append(
                f"该领域存在高被引文献（最高被引{max_cite}次），"
                f"平均被引{avg_cite:.0f}次，学术关注度较高。"
            )

    # 主题10：关键词多样性分析
    if len(top_keywords) >= 8:
        themes.append(
            f"共提取到{len(keywords)}个高频关键词，"
            f"涵盖理论、方法、应用等多个层面，"
            f"该主题研究视角较为丰富。"
        )

    # 确保至少3条
    while len(themes) < 3:
        if len(all_titles) >= 3:
            themes.append(
                f"共获取到{len(all_titles)}条相关研究标题，"
                f"覆盖了该主题的多个研究方向和应用领域。"
            )
            break
        themes.append(
            f"搜索结果展示了该主题在当前学术研究中的关注度，"
            f"建议深入阅读具体文献以获取详细技术细节。"
        )
        break

    return themes


def _extract_source_key_sentences(
    results: list[SearchResult],
    max_sentences_per_source: int = 3,
) -> list[dict]:
    """为每篇成功读取的结果提取关键句子"""
    source_sentences = []
    for r in results:
        if not r.content_read_success or not r.content:
            continue
        sentences = _extract_key_sentences(r.content, max_sentences=max_sentences_per_source)
        if sentences:
            source_sentences.append({
                "title": r.title,
                "url": r.url,
                "domain": r.domain,
                "sentences": sentences,
                "cited_by_count": r.cited_by_count,
                "publication_year": r.publication_year,
            })
        if len(source_sentences) >= 5:  # 最多展示5篇
            break
    return source_sentences


def _generate_conclusion(
    query: str,
    filtered_results: list[SearchResult],
    keywords: list[str],
) -> str:
    """生成当前结论"""
    count = len(filtered_results)
    total_cites = sum(r.cited_by_count for r in filtered_results)
    max_cites = max((r.cited_by_count for r in filtered_results), default=0)
    years = [r.publication_year for r in filtered_results if r.publication_year]
    year_range = f"{min(years)}-{max(years)}" if len(years) >= 2 else (str(years[0]) if years else "未知")

    # 来源类型分布
    source_types = {}
    for r in filtered_results:
        label = r.source_type_label or r.source_type
        source_types[label] = source_types.get(label, 0) + 1
    source_detail = "、".join(f"{k}{v}篇" for k, v in sorted(source_types.items(), key=lambda x: -x[1]))

    # 被引分布
    highly_cited = sum(1 for r in filtered_results if r.cited_by_count >= 50)
    moderately_cited = sum(1 for r in filtered_results if 10 <= r.cited_by_count < 50)

    conclusion = (
        f"关于「{query}」的研究共筛选出{count}条高相关性结果，"
        f"时间跨度为{year_range}，"
        f"累计被引{total_cites}次（最高单篇被引{max_cites}次）。"
    )

    # 来源类型追加
    if source_detail:
        conclusion += f"\n\n来源类型分布：{source_detail}。"

    # 被引分布
    if highly_cited > 0 or moderately_cited > 0:
        parts = []
        if highly_cited > 0:
            parts.append(f"高被引文献（被引≥50次）{highly_cited}篇")
        if moderately_cited > 0:
            parts.append(f"中等被引文献（被引10-50次）{moderately_cited}篇")
        conclusion += f"\n\n引文影响力分析：{'，'.join(parts)}。"

    if count >= 8:
        conclusion += (
            f"\n\n该主题在学术领域有较多研究关注，"
            f"主要研究方向集中在{'、'.join(keywords[:4])}等方面。"
        )
    elif count >= 4:
        conclusion += (
            f"\n\n该主题在学术数据库中有一定的研究积累，"
            f"但可能不是当前研究热点，或相关研究分布在不同学科领域。"
        )
    else:
        conclusion += (
            f"\n\n该主题相关研究相对有限，"
            f"建议尝试使用同义词或相关词进行扩展搜索。"
        )

    # 出版活跃度
    if len(years) >= 3:
        recent = sum(1 for y in years if y >= 2022)
        if recent >= 3:
            conclusion += f"\n\n近三年（2022-至今）有{recent}篇相关文献，研究活跃度较高。"
        elif recent >= 1:
            conclusion += f"\n\n近三年有{recent}篇文献，该主题仍在持续产出。"
        else:
            conclusion += f"\n\n近三年未有新文献，可能该主题研究热度有所下降。"

    return conclusion


def _generate_uncertainties(
    query: str,
    filtered_results: list[SearchResult],
) -> str:
    """生成不确定点"""
    points = []

    # 检查是否有全文可读的结果
    read_count = sum(1 for r in filtered_results if r.content_read_success)
    total_kept = len(filtered_results)
    if read_count < total_kept:
        snippet_only = total_kept - read_count
        points.append(
            f"在{total_kept}条筛选结果中，仅有{read_count}条成功读取到全文内容，"
            f"其余{snippet_only}条结论基于OpenAlex摘要信息（可能不完整）。"
        )

    # 检查来源多样性
    domains = set(r.domain for r in filtered_results)
    if len(domains) < 3:
        points.append(
            f"来源集中在少数几个域名（{', '.join(domains)}），可能存在视角局限性。"
        )
    else:
        points.append(
            f"来源覆盖{len(domains)}个不同域名，"
            f"但各来源的学术权威性和数据完整性可能存在差异。"
        )

    # 年份覆盖
    years = [r.publication_year for r in filtered_results if r.publication_year]
    if len(years) >= 3:
        recent = sum(1 for y in years if y >= 2024)
        if recent == 0:
            points.append(
                f"筛选结果中未包含2024年及之后的最新文献（最近文献为{max(years)}年），"
                f"可能未覆盖最新研究进展。"
            )

    # 通用不确定点
    points.append(
        f"本总结基于OpenAlex学术数据库搜索，该数据库以英文文献为主，"
        f"可能未覆盖中文和其他语种的重要研究成果。"
    )

    return "\n".join(f"- {p}" for p in points[:4])


def _generate_suggestions(
    query: str,
    keywords: list[str],
    filtered_results: list[SearchResult],
) -> str:
    """生成后续建议"""
    suggestions = [
        f"建议使用更具体的子主题词（如{'、'.join(keywords[:4])}等）进行深入检索，"
        f"以获取更聚焦的研究文献。",
    ]

    read_count = sum(1 for r in filtered_results if r.content_read_success)
    if read_count < 3:
        suggestions.append(
            f"当前成功读取全文的结果较少（{read_count}篇），"
            f"部分重要文献可能受限于访问权限，建议通过图书馆或机构VPN访问获取全文。"
        )

    # 高被引建议
    highly_cited = [r for r in filtered_results if r.cited_by_count >= 30]
    if highly_cited:
        citers = [r.title[:30] for r in highly_cited[:2]]
        suggestions.append(
            f"重点关注高被引文献（如「{'」「'.join(citers)}」等），"
            f"这些文献通常提供更全面的领域综述和理论基础。"
        )

    suggestions.append(
        f"关注搜索结果中的综述类（Review）文献，它们通常系统总结了该领域的研究进展和未来方向。"
    )

    if read_count >= 5:
        suggestions.append(
            f"已读取到{read_count}篇全文内容，建议对比阅读各文献中的方法、"
            f"实验设计和结论部分，以获得更全面的技术理解。"
        )

    return "\n".join(f"- {s}" for s in suggestions[:4])


def _select_important_sources(
    results: list[SearchResult],
    top_n: int = 5,
) -> list[dict]:
    """选取重要来源"""
    # 取评分最高的 top_n 条
    sorted_results = sorted(results, key=lambda r: r.relevance_score, reverse=True)
    sources = []
    for r in sorted_results[:top_n]:
        meta_parts = []
        if r.publication_year:
            meta_parts.append(str(r.publication_year))
        if r.authors:
            meta_parts.append(r.authors)
        if r.cited_by_count:
            meta_parts.append(f"被引{r.cited_by_count}次")
        source = {
            "title": r.title,
            "url": r.url,
            "domain": r.domain,
            "score": r.relevance_score,
            "source_type": r.source_type_label or r.source_type,
            "meta": " · ".join(meta_parts) if meta_parts else "",
        }
        sources.append(source)
    return sources


def generate_summary(
    query: str,
    all_results: list[SearchResult],
    filtered_results: list[SearchResult],
    debug_info: dict,
) -> SummaryReport:
    """生成完整的总结小报

    Args:
        query: 原始查询
        all_results: 所有搜索结果（包括未经过滤的）
        filtered_results: 经过滤和排序后的结果
        debug_info: 调试信息（包含关键词等）

    Returns:
        SummaryReport: 完整的总结报告
    """
    # 搜索概况
    total_results = debug_info.get("total_before_filter", len(all_results))
    total_read = sum(1 for r in filtered_results if r.content_read_success)
    total_kept = len(filtered_results)
    cite_stats = debug_info.get("citation_stats", {})

    search_summary = SearchSummary(
        total_results=total_results,
        total_read=total_read,
        total_kept=total_kept,
    )

    # 提取关键词
    all_texts = [r.title for r in filtered_results]
    all_texts.extend([r.snippet for r in filtered_results])
    all_texts.extend([r.content for r in filtered_results if r.content_read_success and r.content])
    keywords = _extract_keywords(all_texts)

    # 年份分布
    year_distribution = {}
    for r in filtered_results:
        y = r.publication_year
        if y:
            year_distribution[y] = year_distribution.get(y, 0) + 1

    # 核心发现（含来源类型分布）
    source_types = {}
    for r in filtered_results:
        label = r.source_type_label or r.source_type
        source_types[label] = source_types.get(label, 0) + 1
    source_distro = "、".join(f"{k}{v}篇" for k, v in sorted(source_types.items(), key=lambda x: -x[1]))
    key_findings = _find_common_themes(keywords, filtered_results[:8])
    # 在 key_findings 开头插入来源分布
    if source_distro:
        key_findings.insert(0, f"搜索结果来源分布：{source_distro}。")
    if cite_stats and cite_stats.get("total_citations", 0) > 0:
        key_findings.insert(1, 
            f"筛选结果累计被引{cite_stats['total_citations']}次，"
            f"最高单篇被引{cite_stats['max_citations']}次，"
            f"平均被引{cite_stats['avg_citations']}次。"
        )

    # 重要来源
    important_sources = _select_important_sources(filtered_results)

    # 每篇关键句子
    source_key_sentences = _extract_source_key_sentences(filtered_results)

    # 结论、不确定点、建议
    conclusion = _generate_conclusion(query, filtered_results, keywords)
    uncertainties = _generate_uncertainties(query, filtered_results)
    suggestions = _generate_suggestions(query, keywords, filtered_results)

    return SummaryReport(
        query=query,
        summary=search_summary,
        keywords=keywords[:20],
        key_findings=key_findings,
        important_sources=important_sources,
        source_key_sentences=source_key_sentences,
        year_distribution=year_distribution,
        conclusion=conclusion,
        uncertainties=uncertainties,
        suggestions=suggestions,
    )


def format_summary_report(report: SummaryReport) -> str:
    """将总结报告格式化为可读的文本

    Args:
        report: 总结报告

    Returns:
        格式化的文本
    """
    lines = []
    lines.append(f"# 📊 研究搜索小报：{report.query}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ═══ 搜索概况 ═══
    lines.append("## 📋 搜索概况")
    lines.append(f"- **查询主题**：{report.query}")
    lines.append(f"- **搜索结果数量**：{report.summary.total_results}")
    lines.append(f"- **成功读取正文**：{report.summary.total_read}")
    lines.append(f"- **最终保留结果**：{report.summary.total_kept}")
    # 年份分布
    if report.year_distribution:
        sorted_years = sorted(report.year_distribution.items())
        year_str = "、".join(f"{y}年({c}篇)" for y, c in sorted_years)
        lines.append(f"- **年份分布**：{year_str}")
    lines.append("")

    # ═══ 关键词标签 ═══
    if report.keywords:
        lines.append("## 🏷️ 关键词标签")
        kw_str = " · ".join(report.keywords)
        lines.append(f"`{kw_str}`")
        lines.append("")

    # ═══ 核心发现 ═══
    lines.append("## 🔍 核心发现")
    for i, finding in enumerate(report.key_findings, 1):
        lines.append(f"{i}. {finding}")
    lines.append("")

    # ═══ 各篇关键引用 ═══
    if report.source_key_sentences:
        lines.append("## 📝 各篇关键引用")
        for i, src in enumerate(report.source_key_sentences, 1):
            lines.append(f"### {i}. {src['title']}")
            meta_parts = []
            if src['publication_year']:
                meta_parts.append(str(src['publication_year']))
            if src['cited_by_count']:
                meta_parts.append(f"被引{src['cited_by_count']}次")
            if src['domain']:
                meta_parts.append(src['domain'])
            if meta_parts:
                lines.append(f"　{' · '.join(meta_parts)}")
            for sent in src['sentences'][:3]:
                lines.append(f"> {sent[:200]}")
            lines.append("")

    # ═══ 重要来源 ═══
    lines.append("## 📚 重要来源")
    for i, src in enumerate(report.important_sources, 1):
        lines.append(f"{i}. **{src['title']}**")
        lines.append(f"   - 来源：{src['domain']}（{src['source_type']}）")
        if src.get("meta"):
            lines.append(f"   - {src['meta']}")
        lines.append(f"   - 链接：{src['url']}")
        lines.append(f"   - 相关性评分：{src['score']}")
    lines.append("")

    # ═══ 当前结论 ═══
    lines.append("## 💡 当前结论")
    lines.append(report.conclusion)
    lines.append("")

    # ═══ 不确定点 ═══
    lines.append("## ⚠️ 不确定点")
    lines.append(report.uncertainties)
    lines.append("")

    # ═══ 后续建议 ═══
    lines.append("## 📌 后续建议")
    lines.append(report.suggestions)
    lines.append("")

    return "\n".join(lines)

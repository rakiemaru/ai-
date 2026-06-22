"""结果相关性打分与筛选模块

基于关键词命中情况、来源可信度等维度对搜索结果进行评分和排序。
"""
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from models import SearchResult

# 来源可信度权重
SOURCE_WEIGHTS = {
    "government": 2.0,
    "education": 1.8,
    "research": 1.6,
    "journal": 1.3,
    "industry": 1.0,
    "news": 0.8,
    "other": 0.6,
}

# 无效页面关键词（命中即排除）
EXCLUDE_PATTERNS = [
    r"login", r"sign\s*in", r"log\s*in", r"register",
    r"advertisement", r"sponsored",
    r"page not found", r"404", r"not found",
    r"under construction",
    r"site map", r"sitemap",
    r"search results",
]


# 高成功率域名白名单（纯文本平台，无需登录即可抓取）
HIGH_SUCCESS_DOMAINS = [
    "arxiv.org", "pubmed.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov",
    "europepmc.org", "hal.archives-ouvertes.fr", "core.ac.uk",
    "researchgate.net", "academia.edu", "osti.gov",
]


def _tokenize(text: str) -> set[str]:
    """将文本分词为小写词集合"""
    if not text:
        return set()
    # 支持中文和英文分词
    # 中文：按字符切分（单字）
    # 英文：按非字母字符切分
    # 先将中文字符分开
    text = text.lower()
    # 对中文部分，每个字作为一个 token
    # 对英文部分，按非字母数字切分
    tokens = set()
    # 匹配中文字符
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    tokens.update(chinese_chars)
    # 匹配英文单词
    english_words = re.findall(r'[a-z]+', text)
    tokens.update(english_words)
    return tokens


def _get_query_keywords(query: str) -> set[str]:
    """从查询中提取关键词"""
    return _tokenize(query)


def _count_keyword_matches(keywords: set[str], text: str) -> int:
    """计算关键词在文本中的命中次数"""
    if not text or not keywords:
        return 0
    text_lower = text.lower()
    count = 0
    for kw in keywords:
        if kw in text_lower:
            count += 1
    return count


def _is_valid_page(result: SearchResult) -> tuple[bool, str]:
    """检查结果是否为有效可保留页面

    Returns:
        (is_valid, reason) - 是否有效，无效原因
    """
    # 检查标题和摘要是否包含排除关键词
    combined = (result.title + " " + (result.snippet or "")).lower()
    for pattern in EXCLUDE_PATTERNS:
        if re.search(pattern, combined):
            return False, f"命中排除模式: {pattern}"

    # 如果已读取正文，检查正文是否过短
    if result.content:
        if len(result.content.strip()) < 200:
            return False, "正文过短"

    # 如果成功读取正文，但正文内容似乎不是有效文章
    if result.content_read_success and result.content:
        # 检查是否包含有效句子（以句号、问号等结束）
        sentences = re.findall(r'[^。！？.!?]+[。！？.!?]', result.content)
        if len(sentences) < 2:
            return False, "无完整句子结构，可能不是正文"

    return True, ""


def score_result(result: SearchResult, query_keywords: set[str]) -> float:
    """对单条结果进行相关性评分

    评分维度：
    1. 关键词命中标题 (+3 each)
    2. 关键词命中摘要 (+2 each)
    3. 关键词命中正文 (+1 each)
    4. 被引次数加分
    5. 来源可信度加权

    Args:
        result: 搜索结果
        query_keywords: 查询关键词集合

    Returns:
        相关性分数
    """
    score = 0.0

    # 1. 标题命中
    title_matches = _count_keyword_matches(query_keywords, result.title)
    score += title_matches * 3.0

    # 2. 摘要命中
    snippet_matches = _count_keyword_matches(query_keywords, result.snippet)
    score += snippet_matches * 2.0

    # 3. 正文命中（如果已成功读取）
    if result.content_read_success and result.content:
        content_matches = _count_keyword_matches(query_keywords, result.content)
        score += content_matches * 1.0

    # 4. 被引次数加分（最高 +3 分）
    cite_score = min(result.cited_by_count / 20, 3.0)
    score += cite_score

    # 5. 来源可信度加权
    source_weight = SOURCE_WEIGHTS.get(result.source_type, 0.6)
    score *= source_weight

    return round(score, 2)


def rank_and_filter(
    results: list[SearchResult],
    query: str,
    read_top_k: int = 8,
) -> tuple[list[SearchResult], dict]:
    """对搜索结果进行评分、筛选和排序

    流程：
    1. 提取查询关键词
    2. 对每条结果进行相关性评分
    3. 排除无效页面
    4. 按分数降序排列

    Args:
        results: 搜索结果列表
        query: 原始查询
        read_top_k: 尝试读取正文的结果数量（前 N 条）

    Returns:
        (sorted_results, debug_info)
    """
    query_keywords = _get_query_keywords(query)

    # 计算每条结果的初步分数（基于标题和摘要）
    for r in results:
        r.relevance_score = score_result(r, query_keywords)

    # 按分数排序
    results.sort(key=lambda r: r.relevance_score, reverse=True)

    # 并行读取正文 — 每篇独立线程，硬截止时间 40s
    def _is_pdf_url(url: str) -> bool:
        lower = url.lower().rstrip("/")
        return lower.endswith(".pdf") or "/pdf" in lower or "/download" in lower

    def _url_priority(url: str) -> tuple[int, int, str]:
        """URL 优先级：高成功率域名 > 非PDF > PDF > doi.org"""
        lower = url.lower()
        # 白名单域名最高优先级
        for domain in HIGH_SUCCESS_DOMAINS:
            if domain in lower:
                return (0, 0, url)
        # 非 PDF，非 doi 的 HTML 页面
        if not _is_pdf_url(url) and "doi.org" not in lower:
            return (1, 0, url)
        # HTML 但 doi.org
        if "doi.org" in lower and not _is_pdf_url(url):
            return (2, 0, url)
        # PDF
        return (3, 0, url)

    def _fetch_and_rescore(r: SearchResult):
        # 收集所有候选 URL 并按优先级排序
        all_candidates = [r.url] + [u for u in r.all_urls if u != r.url]
        # 去重并按优先级排序
        seen = set()
        urls_to_try = []
        for u in all_candidates:
            if u not in seen:
                seen.add(u)
                urls_to_try.append(u)
        urls_to_try.sort(key=_url_priority)
        # 过滤掉 PDF（除非只有 PDF 可用）
        non_pdf = [u for u in urls_to_try if not _is_pdf_url(u)]
        if non_pdf:
            urls_to_try = non_pdf

        t_start = time.time()
        for attempt_url in urls_to_try[:10]:
            if time.time() - t_start > 6:
                break
            success, content = read_page_content_safe(attempt_url)
            if success:
                r.content_read_success = True
                r.content = content
                r.url = attempt_url
                dom = urllib.parse.urlparse(attempt_url).netloc.lower()
                if dom.startswith("www."):
                    dom = dom[4:]
                r.domain = dom
                break
            else:
                r.content_read_fail_reason = content

        # ★ 关键兜底：URL 全部失败但有摘要，用摘要作为内容 ★
        if not r.content_read_success and r.snippet and len(r.snippet.strip()) > 50:
            r.content = r.snippet
            r.content_read_success = True
            r.content_read_fail_reason = "使用 OpenAlex 摘要（URL 读取失败）"

        r.relevance_score = score_result(r, query_keywords)

    fetch_count = min(read_top_k, len(results))
    deadline = time.time() + 40
    executor = ThreadPoolExecutor(max_workers=max(1, min(fetch_count, 14)))
    futures = {executor.submit(_fetch_and_rescore, r): r for r in results[:fetch_count]}
    for f in as_completed(futures):
        if time.time() >= deadline:
            break
        try:
            f.result(timeout=max(0.1, deadline - time.time()))
        except Exception:
            pass
    executor.shutdown(wait=False)  # 不等待未完成的任务

    # 根据读取正文后的分数重新排序
    results.sort(key=lambda r: r.relevance_score, reverse=True)

    # 排除无效页面
    filtered: list[SearchResult] = []
    excluded_count = 0
    for r in results:
        is_valid, reason = _is_valid_page(r)
        if is_valid:
            filtered.append(r)
        else:
            excluded_count += 1
            if not r.content_read_fail_reason:
                r.content_read_fail_reason = reason

    # 如果没有需保留的结果，则返回所有结果（避免空列表）
    if not filtered:
        filtered = results[:5]
        for r in filtered:
            r.content_read_fail_reason = r.content_read_fail_reason or "无过滤结果，保留前几条"

    # 分配排序位置
    for i, r in enumerate(filtered):
        r.rank = i + 1

    debug_info = {
        "query_keywords": sorted(query_keywords),
        "keyword_count": len(query_keywords),
        "total_before_filter": len(results),
        "total_after_filter": len(filtered),
        "total_excluded": excluded_count,
        "title_match_count": sum(
            1 for r in filtered if _count_keyword_matches(query_keywords, r.title) > 0
        ),
        "snippet_match_count": sum(
            1 for r in filtered if _count_keyword_matches(query_keywords, r.snippet) > 0
        ),
        "citation_stats": {
            "total_citations": sum(r.cited_by_count for r in filtered),
            "max_citations": max((r.cited_by_count for r in filtered), default=0),
            "avg_citations": round(
                sum(r.cited_by_count for r in filtered) / max(len(filtered), 1), 1
            ),
        },
    }

    return filtered, debug_info


def read_page_content_safe(url: str) -> tuple[bool, str]:
    """安全地读取页面内容，避免循环导入"""
    from search_engine import read_page_content
    return read_page_content(url)


def get_source_type_label(source_type: str) -> str:
    """获取来源类型的中文标签"""
    labels = {
        "government": "🏛️ 政府机构",
        "education": "🎓 教育机构",
        "research": "🔬 研究机构",
        "journal": "📖 学术期刊",
        "industry": "🏭 行业企业",
        "news": "📰 新闻媒体",
        "other": "📄 其他来源",
    }
    return labels.get(source_type, source_type)

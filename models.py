"""数据结构定义"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SearchResult:
    """单条搜索结果"""
    title: str
    url: str
    domain: str
    snippet: str
    source_type: str = "unknown"  # government/education/research/journal/industry/news/other
    source_type_label: str = ""   # 中文标签（由分类函数自动填充）
    relevance_score: float = 0.0
    content: Optional[str] = None
    content_read_success: bool = False
    content_read_fail_reason: str = ""
    rank: int = 0
    all_urls: list[str] = field(default_factory=list)
    cited_by_count: int = 0        # 被引次数（来自 OpenAlex）
    publication_year: int = 0      # 发表年份
    authors: str = ""              # 作者列表（简短）


@dataclass
class SearchSummary:
    """搜索概况"""
    total_results: int = 0
    total_read: int = 0
    total_kept: int = 0


@dataclass
class SummaryReport:
    """小报总结"""
    query: str = ""
    summary: SearchSummary = field(default_factory=SearchSummary)
    keywords: list[str] = field(default_factory=list)      # 提取的关键词列表
    key_findings: list[str] = field(default_factory=list)
    important_sources: list[dict] = field(default_factory=list)
    source_key_sentences: list[dict] = field(default_factory=list)  # 每篇的关键句子
    year_distribution: dict = field(default_factory=dict)   # 年份分布
    conclusion: str = ""
    uncertainties: str = ""
    suggestions: str = ""

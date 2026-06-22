import urllib.parse
from typing import Optional
import requests
from models import SearchResult

def search_openalex(query, top_n=20):
    params = {"search": query, "per_page": min(top_n, 200), "sort": "relevance_score:desc"}
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    resp = requests.get(url, headers={"User-Agent": "ResearchAgent/1.0"}, timeout=15)
    resp.raise_for_status()
    return resp.json().get("results", [])

def _classify_source_type(domain: str, url: str) -> tuple[str, str]:
    """根据域名和 URL 判断来源类型和中文标签"""
    domain_lower = domain.lower()

    # 政府
    if domain_lower.endswith(".gov") or ".gov." in domain_lower:
        return ("government", "🏛️ 政府机构")
    # 教育
    if domain_lower.endswith(".edu") or ".edu." in domain_lower:
        return ("education", "🎓 教育机构")
    # 研究机构
    research_domains = [
        "research", "academia", "sciencedirect", "springer", "wiley",
        "ieee", "acm.org", "arxiv", "pubmed", "ncbi", "nature.com",
        "science.org", "cell.com", "bmj.com", "plos.org", "mdpi.com",
        "frontiersin", "tandfonline", "sagepub", "oup.com", "cambridge.org",
    ]
    if any(d in domain_lower for d in research_domains):
        return ("research", "🔬 研究机构")
    # 期刊（含 doi.org 和学术出版商）
    if "doi.org" in domain_lower or "jstor" in domain_lower:
        return ("journal", "📖 学术期刊")
    # 行业
    if domain_lower.endswith(".com") or domain_lower.endswith(".cn"):
        return ("industry", "🏭 行业企业")
    # 新闻
    news_domains = ["news", "media", "bbc", "cnn", "reuters", "bloomberg",
                    "nytimes", "theguardian", "washingtonpost", "economist",
                    "163.com", "sina.com", "qq.com", "sohu.com", "ifeng"]
    if any(d in domain_lower for d in news_domains):
        return ("news", "📰 新闻媒体")

    return ("other", "📄 其他来源")


def parse_results(raw_results, top_n):
    results = []
    for item in raw_results[:top_n]:
        title = item.get("title", "")
        if not title:
            continue

        # 收集多个可能的 URL（按成功率优先级排序）
        candidates = []

        best_oa = item.get("best_oa_location") or {}
        oa = item.get("open_access") or {}
        primary = item.get("primary_location") or {}

        # 1) best_oa_location 的 landing_page_url（HTML，最容易读取）
        if best_oa and best_oa.get("landing_page_url"):
            candidates.append(best_oa["landing_page_url"])

        # 2) open_access.oa_url（明确开放获取，成功率最高）
        if oa.get("oa_url") and oa["oa_url"] not in candidates:
            candidates.append(oa["oa_url"])

        # 3) best_oa_location 的 pdf_url（PDF 格式，降级）
        if best_oa and best_oa.get("pdf_url"):
            if best_oa["pdf_url"] not in candidates:
                candidates.append(best_oa["pdf_url"])

        # 4) primary_location 的 landing_page_url
        if primary and primary.get("landing_page_url"):
            if primary["landing_page_url"] not in candidates:
                candidates.append(primary["landing_page_url"])

        # 5) primary_location 的 pdf_url
        if primary and primary.get("pdf_url"):
            if primary["pdf_url"] not in candidates:
                candidates.append(primary["pdf_url"])

        # 6) doi（最后保底）
        doi = item.get("doi")
        if doi and doi not in candidates:
            candidates.append(doi)

        if not candidates:
            continue

        url = candidates[0]
        all_urls = candidates

        domain = urllib.parse.urlparse(url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]

        # 来源分类
        source_type, source_type_label = _classify_source_type(domain, url)

        # 摘要（倒排索引 → 文本）
        inverted = item.get("abstract_inverted_index")
        snippet = ""
        if inverted:
            wp = []
            for w, ps in inverted.items():
                for p in ps:
                    wp.append((p, w))
            wp.sort(key=lambda x: x[0])
            snippet = " ".join(w for _, w in wp)
        if len(snippet) > 500:
            snippet = snippet[:500] + "..."

        # 作者（取前 3 位）
        authors_list = item.get("authorships") or []
        authors_short = ""
        if authors_list:
            names = [a.get("author", {}).get("display_name", "") for a in authors_list[:3]]
            names = [n for n in names if n]
            authors_short = ", ".join(names)
            if len(authors_list) > 3:
                authors_short += " et al."

        results.append(SearchResult(
            title=title, url=url, domain=domain, snippet=snippet,
            all_urls=all_urls,
            source_type=source_type,
            source_type_label=source_type_label,
            cited_by_count=item.get("cited_by_count", 0) or 0,
            publication_year=item.get("publication_year", 0) or 0,
            authors=authors_short,
        ))
    return results

def read_page_content(url, timeout=2):
    """读取页面正文，总超时 2s，超时不等待"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Connection": "close",
    }
    try:
        resp = requests.get(
            url, headers=headers, timeout=timeout, allow_redirects=True,
            stream=False, verify=False,
        )
        resp.raise_for_status()
        # 仅读取前 200KB
        content_type = resp.headers.get("Content-Type", "")
        if "text" not in content_type and "html" not in content_type:
            return False, "非HTML内容"
        html = resp.text[:200 * 1024]
        if len(html) < 500:
            return False, "页面过短"
        try:
            import trafilatura
            extracted = trafilatura.extract(
                html, include_links=False, include_images=False,
                include_tables=False, output_format="txt",
                no_fallback=True, favor_recall=False,
            )
            if extracted and len(extracted.strip()) > 100:
                return True, extracted.strip()[:5000]
        except Exception:
            pass
        # 降级：BeautifulSoup
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
                tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
            if len(text) > 100:
                return True, text[:5000]
        except Exception:
            pass
        return False, "内容提取失败"
    except Exception as e:
        return False, f"读取失败: {str(e)[:60]}"

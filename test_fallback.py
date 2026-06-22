"""回退方案验证脚本 - 单独测试每个搜索引擎"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from search_engine import (
    search_academic, search_baidu, search_duckduckgo_html, search_bing,
    search, fetch_all_bodies, _search_openalex, _search_arxiv, _search_core
)
from ranker import rank_and_filter, get_keyword_hits
from summarizer import generate_report

QUERY = "太阳能"

def test_engine(engine_func, engine_name, query=QUERY, top_n=10):
    """测试单个搜索引擎"""
    print(f"\n{'='*60}")
    print(f"  测试引擎: {engine_name}")
    print(f"{'='*60}")
    try:
        results, real_name = engine_func(query, top_n)
        print(f"  [OK] 成功获取 {len(results)} 条结果 (实际引擎: {real_name})")

        # 筛选并抓取正文
        filtered = rank_and_filter(query, results, top_n=top_n, read_top_k=5)
        filtered = fetch_all_bodies(filtered, read_top_k=5)
        read_ok = sum(1 for r in filtered if r.body_read_success)

        # 生成小报
        report = generate_report(query, filtered, len(results), read_ok, real_name)

        # 展示前5条
        print(f"\n--- 前 5 条结果 ---")
        for r in filtered[:5]:
            body_icon = "B" if r.body_read_success else "-"
            print(f"  [{body_icon}] [{r.source_type}] {r.title[:60]}")
            print(f"       {r.url[:80]}")
        print(f"\n--- 总结小报 ---")
        print(f"  搜索概况: 抓取{report.total_search_results}条, 读取{report.total_read_success}个, 保留{report.total_kept}条")
        print(f"  核心发现:")
        for i, f in enumerate(report.core_findings, 1):
            print(f"    {i}. {f[:100]}")
        print(f"  结论: {report.conclusion[:150]}")

        return True
    except Exception as e:
        print(f"  [FAIL] {engine_name} 失败: {e}")
        return False

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="搜索引擎回退方案验证")
    parser.add_argument("--engine", choices=["openalex", "core", "arxiv", "all"],
                        default="all", help="选择要测试的引擎 (默认: all)")
    parser.add_argument("--query", default=QUERY, help="搜索关键词")
    parser.add_argument("--topn", type=int, default=10, help="结果数量")
    args = parser.parse_args()

    print(f"搜索关键词: {args.query}")
    print(f"结果数量: {args.topn}")

    results = {}

    if args.engine in ("openalex", "all"):
        results["openalex"] = test_engine(_search_openalex, "OpenAlex", args.query, args.topn)

    if args.engine in ("core", "all"):
        results["core"] = test_engine(_search_core, "CORE", args.query, args.topn)

    if args.engine in ("arxiv", "all"):
        results["arxiv"] = test_engine(_search_arxiv, "arXiv", args.query, args.topn)

    # 同时还测试自动回退
    if args.engine == "all":
        print(f"\n{'='*60}")
        print(f"  测试搜索入口: 纯 OpenAlex 学术搜索")
        print(f"{'='*60}")
        final_results, engine = search_academic(args.query, args.topn)
        print(f"  最终使用引擎: {engine}, 结果: {len(final_results)} 条")

    print(f"\n{'='*60}")
    print(f"  总结")
    print(f"{'='*60}")
    for name, ok in results.items():
        print(f"  {name}: {'OK' if ok else 'FAIL'}")

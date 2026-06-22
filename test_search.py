"""测试脚本 - 验证热泵和太阳能两个query的搜索结果"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from search_engine import search, fetch_all_bodies
from ranker import rank_and_filter, get_keyword_hits
from summarizer import generate_report

def test_query(query, search_top_n=20, read_top_k=8):
    print(f"\n{'='*60}")
    print(f"  测试 Query: {query}")
    print(f"{'='*60}")
    
    # 1. 搜索
    raw_results, engine_name = search(query, top_n=search_top_n)
    print(f"\n[1] 搜索引擎: {engine_name}, 原始结果: {len(raw_results)} 条")
    
    # 2. 排序筛选
    filtered = rank_and_filter(query, raw_results, top_n=search_top_n, read_top_k=read_top_k)
    print(f"[2] 筛选后保留: {len(filtered)} 条")
    
    # 3. 抓取正文
    filtered = fetch_all_bodies(filtered, read_top_k=read_top_k)
    read_ok = sum(1 for r in filtered if r.body_read_success)
    print(f"[3] 成功读取正文: {read_ok} 条")
    
    # 4. 显示前若干标题
    print(f"\n--- 前 {min(8, len(filtered))} 条结果标题 ---")
    for r in filtered[:8]:
        print(f"  #{r.rank_position} [{r.source_type}] {r.title[:70]}")
        print(f"      {r.url}")
        print(f"      分数:{r.relevance_score:.1f} | 正文:{'✅' if r.body_read_success else '❌'}")
    
    # 5. 生成小报
    report = generate_report(query, filtered, len(raw_results), read_ok, engine_name)
    print(f"\n--- 总结小报 ---")
    print(f"查询主题: {report.query}")
    print(f"搜索概况: 抓取{report.total_search_results}条, 读取{report.total_read_success}个, 保留{report.total_kept}条")
    print(f"核心发现:")
    for i, f_ in enumerate(report.core_findings, 1):
        print(f"  {i}. {f_[:120]}...")
    print(f"重要来源:")
    for i, s in enumerate(report.important_sources, 1):
        print(f"  {i}. {s['title'][:60]} ({s['domain']})")
    print(f"当前结论: {report.conclusion[:200]}...")
    
    # 6. 关键词命中
    hits = get_keyword_hits(query, filtered)
    print(f"\n关键词命中: 标题{hits.get('标题命中数',0)}条 摘要{hits.get('摘要命中数',0)}条 正文{hits.get('正文命中数',0)}条")
    
    return filtered, report

if __name__ == "__main__":
    results1, report1 = test_query("热泵")
    results2, report2 = test_query("太阳能")
    
    print(f"\n{'='*60}")
    print(f"  验收检查")
    print(f"{'='*60}")
    
    titles1 = {r.title[:40] for r in results1[:5]}
    titles2 = {r.title[:40] for r in results2[:5]}
    overlap = titles1 & titles2
    print(f"热泵返回: {len(results1)} 条, 太阳能返回: {len(results2)} 条")
    print(f"前5条标题重叠: {len(overlap)} 个{' ✅ 不同query返回不同结果' if len(overlap) <= 1 else ' ⚠️ 有重叠'}")
    print(f"热泵小报核心发现数: {len(report1.core_findings)}")
    print(f"太阳能小报核心发现数: {len(report2.core_findings)}")
    print(f"小报内容不同: {'✅' if report1.conclusion != report2.conclusion else '⚠️'}")
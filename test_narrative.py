import random
import time
from narrative_cluster import NarrativeEngine, TopKMinHeap


def test_dsu_clustering():
    print("--- 1. DSU NARRATIVE CLUSTERING TEST ---")
    engine = NarrativeEngine()

    stream = [
        ({"tsmc", "arizona"}, "TSMC accelerates Arizona wafer fab construction"),
        ({"bitcoin", "sec"}, "SEC reviews spot Bitcoin ETF options"),
        ({"nvidia", "tsmc", "amd"}, "Nvidia and AMD compete for TSMC CoWoS capacity"),
        ({"apple", "foxconn"}, "Apple supplier Foxconn ramps India assembly"),
        ({"blackrock", "bitcoin"}, "BlackRock sees record inflows into Bitcoin trust"),
        ({"openai", "nvidia"}, "OpenAI deploys next-gen Nvidia GPU superclusters"),
    ]

    for entites, headline in stream:
        engine.ingest_article(entites, headline)

    top_clusters = engine.get_top_narratives(k=3)
    for rank, cluster in enumerate(top_clusters, 1):
        print(f"\n#{rank} BREAKING NARRATIVE ({cluster.article_count} articles)")
        print(f"   Connected entites: {sorted(cluster.entites)}")
        print(f"   Headlines: {cluster.headlines}")


def benchmark_topk_heap():
    print("\n--- 2. TOP-10 STREAMING BENCHMARK (200,000 CLUSTERS) ---")
    stream = [(random.randint(1, 1_000_000), f"cluster_{i}") for i in range(200_000)]

    t0 = time.perf_counter()
    sort_top = sorted(stream, key=lambda x: x[0], reverse=True)[:10]
    sort_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    heap = TopKMinHeap(k=10)
    for score, cid in stream:
        heap.push(score, cid)
    heap_top = heap.get_sorted_desc()
    heap_ms = (time.perf_counter() - t0) * 1000

    exact_match = [s for s, _ in sort_top] == [s for s, _ in heap_top]
    print(f"Full Sort (O(N log N), O(N) RAM): {sort_ms:.2f} ms")
    print(f"Min-Heap  (O(N log K), O(K) RAM): {heap_ms:.2f} ms")
    print(f"Top-10 Results Match Exactly:     {exact_match}")


if __name__ == "__main__":
    test_dsu_clustering()
    benchmark_topk_heap()
import time
from aho_corasick import AhoCorasick


def test_correctness():
    print("--- 1. OVERLAPPING PATTERN TEST ('ushers') ---")
    ac_raw = AhoCorasick()
    for w in ["he", "she", "his", "hers"]:
        ac_raw.add_pattern(w)
    print("Matches:", ac_raw.search("ushers", whole_words=False))

    print("\n--- 2. WORD BOUNDARY GUARD TEST ---")
    ac_ent = AhoCorasick()
    for entity in ["ai", "nvidia", "tsmc", "meta", "tesla"]:
        ac_ent.add_pattern(entity)

    headline = "Nvidia said their metadata AI train and TSMC chips boost efficiency."
    print("Headline:", headline)
    print("Extracted Entities:", ac_ent.extract_entities(headline, whole_words=True))


def benchmark_5000_keywords():
    print("\n--- 3. BENCHMARK: 5,000 KEYWORDS vs 20,000-WORD ARTICLE ---")
    keywords = [f"entity_{i}" for i in range(4997)] + ["nvidia", "tsmc", "openai"]

    # Build a ~20,000-word simulated article
    article = ("market analysis technology semiconductor supply chain update " * 3000)
    article += " nvidia and tsmc announce next gen openai cluster "

    # Setup Aho-Corasick (built once at server startup)
    t0 = time.perf_counter()
    ac = AhoCorasick()
    for kw in keywords:
        ac.add_pattern(kw)
    ac.build()
    build_time = time.perf_counter() - t0
    print(f"Automaton Build Time (5,000 keywords, one-time): {build_time:.4f}s")

    # Race 1: Naive Loop
    t0 = time.perf_counter()
    lowered = article.lower()
    naive_hits = [kw for kw in keywords if kw in lowered]
    naive_time = time.perf_counter() - t0

    # Race 2: Aho-Corasick Single Pass
    t0 = time.perf_counter()
    ac_hits = ac.extract_entities(article, whole_words=True)
    ac_time = time.perf_counter() - t0

    print(f"Naive Scan Time:        {naive_time * 1000:.2f} ms -> Found {naive_hits}")
    print(f"Aho-Corasick Scan Time: {ac_time * 1000:.2f} ms -> Found {sorted(ac_hits)}")
    print(f"Speedup:                {naive_time / ac_time:.1f}x FASTER")


if __name__ == "__main__":
    test_correctness()
    benchmark_5000_keywords()
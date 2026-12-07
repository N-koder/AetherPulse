# AetherPulse

A zero-dependency, sub-millisecond real-time event and narrative intelligence engine built from first-principles data structures, algorithms, and systems patterns in Python (`asyncio` + Server-Sent Events).

## Pipeline Architecture

```text
Inbound Stream
  │
  ├─► [1] Bloom Filter        (bloomfilter.py)       O(k) exact URL bouncer in RAM
  ├─► [2] MinHash + LSH       (minhash_lsh.py)       O(1) near-duplicate copycat detector
  ├─► [3] Aho-Corasick        (aho_corasick.py)      O(N + Z) single-pass entity scanner
  ├─► [4] TextRank            (textrank.py)          Graph centrality extractive summarizer
  ├─► [5] DSU + Min-Heap      (narrative_cluster.py) O(alpha(N)) story clustering + Top-K leaderboard
  └─► [6] Guards & Live SSE   (resilience.py, aetherpulse_engine.py)
                              O(1) LRU Cache, Token Bucket, Circuit Breaker, Async Queue -> SSE UI
```

## Measured Benchmarks (Local Runs)

| Module | Benchmark Result |
| :--- | :--- |
| **Bloom Filter** | `100,000` URLs in `175.51 KB` RAM, `161,765 ops/sec` insert, `0.075%` false-positive rate (target `<= 0.1%`) |
| **MinHash + LSH** | `96` permutations / `32` bands (`r=3`), detected near-duplicate at `59.38%` similarity vs `0.00%` unrelated |
| **Aho-Corasick** | **20.3x faster** than naive scan (`31.41 ms` vs `638.19 ms`) across `5,000` keywords & `20,000`-word text |
| **TextRank** | `0.316 ms` summary extraction, `58.2%` size cut on test article with `0` LLM calls |
| **DSU + Min-Heap** | Top-10 over `200,000` clusters in `13.60 ms` vs `40.65 ms` full sort (~3x faster, `O(K)` memory) |
| **Full Live Engine** | `1.61 ms` avg pipeline latency, `97.1%` redundant traffic dropped (`129` Bloom + `74` LSH out of `209`) |

## Quick Start

Run any standalone module benchmark:

```bash
python test_bloom.py
python test_lsh.py
python test_aho.py
python test_textrank.py
python test_narrative.py
python test_resilience.py
```

Launch the live real-time engine and open `http://127.0.0.1:8080`:

```bash
python aetherpulse_engine.py
```

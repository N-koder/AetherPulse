import time
import sys
from bloomfilter import BloomFilter


def benchmark():
    N = 100_000
    bf = BloomFilter(expected_elements = N, false_positive_rate = 0.001)

    print(f"--- BLOOM FILTER ARCHITECTURE SPECS ---")
    print(f"Allocated Bits:      {bf.size_bits:,} bits")
    print(f"Memory Consumed:     {len(bf.bit_array) / 1024:.2f} KB")
    print(f"Optimal Hash Count:  {bf.num_hashes}")
    print(f"----------------------------------------")


    # 1. Insertion Benchmark
    start = time.perf_counter()
    for i in range(N):
        bf.add(f"https://news.ycombinator.com/item?id={i}")
    insert_duration = time.perf_counter() - start
    print(f"Inserted {N:,} items in: {insert_duration : 4f}s ({N/insert_duration:,.0f} ops/sec)")

    # 1B. True Positive Check (Verify inserted items actually return True!)
    assert "https://news.ycombinator.com/item?id=0" in bf, "True positive failed!"
    assert f"https://news.ycombinator.com/item?id={N - 1}" in bf, "True positive failed!"
    print("True Positive Check: PASSED")

    # 2. Lookup Benchmark (Negative case)
    start = time.perf_counter()
    false_positives = 0
    test_range = range(N, N + 20_000) # Brand new urls never added

    for i in test_range:
        if f"https://news.ycombinator.com/item?id={i}" in bf:
            false_positives += 1

    lookup_duration = time.perf_counter() - start


    actual_fp_rate = (false_positives / len(test_range)) * 100
    print(f"Checked {len(test_range):,} unseen items in : {lookup_duration: 4f}s")
    print(f"False Positives: {false_positives} ({actual_fp_rate: 3f}% - Target was <= 0.100%)")


if __name__ == "__main__":
    benchmark()

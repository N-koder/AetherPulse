import time
from resilience import LRUCache, TokenBucket, CircuitBreaker, CircuitState


def test_lru():
    print("--- 1. O(1) LRU CACHE TEST ---")
    cache = LRUCache(capacity=2)
    cache.put("story_1", "Nvidia Q4")
    cache.put("story_2", "Bitcoin ETF")
    _ = cache.get("story_1")       # Touches story_1 -> story_2 is now LRU!
    cache.put("story_3", "Apple M4")  # Evicts story_2

    print("story_1 (should exist):", cache.get("story_1"))
    print("story_2 (should be None):", cache.get("story_2"))
    print(f"Hits: {cache.hits}, Misses: {cache.misses}")


def test_token_bucket():
    print("\n--- 2. TOKEN BUCKET RATE LIMITER TEST ---")
    bucket = TokenBucket(capacity=3, refill_rate=2.0)  # Burst 3, then 2/sec
    results = [bucket.allow() for _ in range(5)]
    print("5 rapid burst requests:", results)  # Expect [True, True, True, False, False]

    time.sleep(0.6)  # Refills ~1.2 tokens
    print("After 0.6s sleep, next allowed?:", bucket.allow())


def test_circuit_breaker():
    print("\n--- 3. CIRCUIT BREAKER TEST ---")
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.5)
    api_is_down = True

    def external_llm(text: str) -> str:
        if api_is_down:
            raise TimeoutError("External API timeout!")
        return f"[AI Insight] {text}"

    def local_fallback(text: str) -> str:
        return f"[TextRank Fallback] {text}"

    for i in range(1, 5):
        out = cb.call(external_llm, local_fallback, "Nvidia CoWoS supply")
        print(f"Call {i}: State={cb.state.value:9s} | Output={out}")

    print("Waiting 0.6s for recovery cooldown + restoring API...")
    time.sleep(0.6)
    api_is_down = False

    out = cb.call(external_llm, local_fallback, "Nvidia CoWoS supply")
    print(f"Probe:  State={cb.state.value:9s} | Output={out}")


if __name__ == "__main__":
    test_lru()
    test_token_bucket()
    test_circuit_breaker()
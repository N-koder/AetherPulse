import time
from textrank import TextRankSummarizer


def test_textrank():
    # Article with 3 deliberate fluff sentences mixed into 5 real semiconductor sentences
    article = """
    Every Tuesday morning, commuters in downtown San Jose grab coffee before heading to work.
    Meanwhile, semiconductor supply chains are undergoing a historic shift this quarter.
    TSMC announced an emergency expansion of its Arizona and Kumamoto wafer fabs to meet surging AI accelerator demand.
    Local weather forecasts predict sunny skies across Northern California through the weekend.
    Nvidia confirmed that its next-generation Blackwell GPUs rely directly on TSMC advanced CoWoS packaging capacity.
    Because TSMC packaging capacity is currently bottlenecked, Nvidia and AMD are competing aggressively for wafer allocations.
    Many tech workers also enjoy cycling along the Guadalupe River trail after office hours.
    Analysts warn that any disruption to TSMC CoWoS packaging supply could delay global AI data center deployments by months.
    """

    summarizer = TextRankSummarizer()

    t0 = time.perf_counter()
    summary = summarizer.summarize(article, top_k=3)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    compressed_text = " ".join(summary)
    reduction = (1 - len(compressed_text) / len(article.strip())) * 100

    print("--- TEXTRANK EXTRACTED CORE SUMMARY ---")
    for idx, sent in enumerate(summary, 1):
        print(f"{idx}. {sent}")

    print("\n--- ENGINEERING METRICS ---")
    print(f"Execution Time:   {elapsed_ms:.3f} ms")
    print(f"Original Length:  {len(article.strip())} chars")
    print(f"Compressed Size:  {len(compressed_text)} chars")
    print(f"Token/Size Cut:   {reduction:.1f}% saved (0 LLM calls)")


if __name__ == "__main__":
    test_textrank()
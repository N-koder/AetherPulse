from minhash_lsh import MinHashLSH

def test_near_duplicates():
    # Initialize LSH with 64 hash functions, 16 bands, and 75% similarity threshold
    lsh = MinHashLSH(num_perm=96, num_bands=32, threshold=0.50 , shingle_size=2)

    # Document 1: Original breaking story
    doc1 = (
        "Tesla announces new battery manufacturing facility in Nevada today. "
        "Elon Musk confirmed the investment of 3.6 billion dollars for mass production "
        "of 4680 battery cells and electric semi trucks with high efficiency."
    )

    # Document 2: Syndicated / Copied with small wording tweaks
    doc2 = (
        "Breaking: Tesla announces new battery manufacturing facility in Nevada today. "
        "CEO Elon Musk confirmed the massive investment of 3.6 billion dollars to produce "
        "4680 battery cells and electric semi trucks with high efficiency for commercial fleets."
    )

    # Document 3: Completely different news story
    doc3 = (
        "NASA James Webb Space Telescope discovers ancient distant galaxy formed just "
        "300 million years after the Big Bang, challenging existing cosmic models of early star formation."
    )

    print("--- 1. INSERTING ORIGINAL STORY ---")
    res1 = lsh.insert("DOC_REUTERS_001", doc1)
    print(f"Doc 1 Status: {'DUPLICATE' if res1 else 'STORED AS UNIQUE'}")

    print("\n--- 2. INSERTING COPIED / SYNDICATED STORY ---")
    res2 = lsh.insert("DOC_TECHBLOG_002", doc2)
    if res2:
        matched_id, similarity = res2
        print(f"DUPLICATE DETECTED!")
        print(f"Matches Existing Doc: {matched_id}")
        print(f"Estimated Jaccard Similarity: {similarity * 100:.2f}% (Threshold: {lsh.threshold * 100:.0f}%)")
    else:
        print("Error: Failed to catch duplicate!")

    print("\n--- 3. INSERTING DIFFERENT STORY ---")
    res3 = lsh.insert("DOC_NASA_003", doc3)
    print(f"Doc 3 Status: {'DUPLICATE' if res3 else 'STORED AS UNIQUE'}")


    # !--- DEBUG / OBSERVABILITY ---
    sig1 = lsh.compute_minhash_signature(lsh.shingle_text(doc1, k=lsh.shingle_size))
    sig2 = lsh.compute_minhash_signature(lsh.shingle_text(doc2, k=lsh.shingle_size))
    sig3 = lsh.compute_minhash_signature(lsh.shingle_text(doc3, k=lsh.shingle_size))
    print(f"\n[Debug] MinHash Est. Similarity (Doc1 vs Doc2): {lsh.estimate_jaccard(sig1, sig2)*100:.2f}%")
    print(f"[Debug] MinHash Est. Similarity (Doc1 vs Doc3): {lsh.estimate_jaccard(sig1, sig3)*100:.2f}%")

if __name__ == "__main__":
    test_near_duplicates()
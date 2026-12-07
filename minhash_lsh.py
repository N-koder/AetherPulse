import re
import hashlib
from typing import Set, List, Dict, Tuple, Optional

class MinHashLSH:
    """
    Locality-Sensitive Hashing LSH  using MinHash for O(1) near-duplicate detection.
    Compresses text into small integer signatures and groups them into band
    """


    def __init__(self, num_perm: int = 96, num_bands: int=32, threshold : float = 0.50, shingle_size: int = 2):
        if num_perm % num_bands != 0:
            raise ValueError(f"num_perm ({num_perm}) must be divisible by num_bands ({num_bands})")

        self.num_perm = num_perm # number of hash permutations(signature_length)

        self.num_bands = num_bands # number of bands(b)
        self.rows_per_band = num_perm // num_bands # Rows per band(r)

        self.threshold = threshold
        self.shingle_size = shingle_size
        # generate deterministic seeds for our hash permutations
        # (a * x + b) % c style linear hashing constants
        self.hash_params = self._generate_hash_params(self.num_perm)


        # LSH Hash tables : One dictionary per band
        # band index -> {bucket_hash -> [doc_id_1, doc_id_2, ...]}
        self.tables : List[Dict[int, List[str]]] = [{} for _ in range(self.num_bands)]


        # Store signatures for verification: doc_id -> signature
        self.signatures :  Dict[str, List[int]] = {}


    @staticmethod
    def _generate_hash_params(num_perm : int) -> List[Tuple[int,int]]:
        """ Generate random (a,b) constants for family of hash functions : h(x) = (a * x + b) % M"""
        params = []

        # Prime modulus larger than typical 32-bit integer range
        for i in range(num_perm):
            a = (i*10007 + 12345) & 0x7FFFFFFF
            b = (i*20011 + 67890) & 0x7FFFFFFF
            params.append((a,b))

        return params



    @staticmethod
    def shingle_text(text: str, k:int = 3) -> set[int]:
        """
        Tokenizes text and returns  a set of 32 bit hashed k-shingle (word n-grams)
        """

        # clean text : lowercase and alphanumeric only
        words = re.findall(r'\b[a-z0-9]+\b' , text.lower())
        if(len(words) < k):
            # Fallback for very short text: single word shingles
            return{int(hashlib.md5(w.encode()).hexdigest()[:8],16) for w in words}


        shingles = set()
        for i in range(len(words) - k + 1):
            shingle_str = " ".join(words[i:i + k])

            # hash shingle string to a 32 bit integer
            shingles_hash = int(hashlib.md5(shingle_str.encode()).hexdigest()[:8], 16)
            shingles.add(shingles_hash)
        return shingles

    

    def compute_minhash_signature(self, shingles : Set[int]) -> List[int]:
        """
        computes the Minhassh signature vector of length num_perm.
        Takes the minimum hash for each permutation across all shingles.

        """

        if not shingles:
            return[0] * self.num_perm


        signature = []
        prime = 4294967311 # Large 32 bit prime


        for a, b in self.hash_params:
            min_val = float('inf')
            for s in shingles:
                # Universal hassh family : (a * x + b) % prime
                h = (a * s + b) % prime
                if h < min_val:
                    min_val = h

            signature.append(int(min_val))
        return signature


    @staticmethod
    def estimate_jaccard(sig_a : List[int] , sig_b: List[int]) -> float:
        """ Estimates jaccard similarity by comparing equal values in MinHash signatures."""
        assert len(sig_a) == len(sig_b)
        matches = sum(1 for x, y in zip(sig_a,sig_b) if x==y)
        return matches/len(sig_a)


    def insert(self, doc_id: str, text : str) -> Optional[Tuple[str, float]]:
        """ 
        
        * Inserts document into LSH index
        * Returns : 
        * existing document id, similarity -> if a near-duplicate is found above threshold
        * None if the document is unique and added.
        """


        shingles = self.shingle_text(text, k=self.shingle_size)
        signature =  self.compute_minhash_signature(shingles)

        # * 1. check for duplication in the LSH bands
        candidates = set()
        for band_idx in range(self.num_bands):
            start = band_idx * self.rows_per_band
            end = start + self.rows_per_band
            band_chunk =  tuple(signature[start:end])
            band_hash = hash(band_chunk)


            if band_hash in self.tables[band_idx]:
                for matched_id in self.tables[band_idx][band_hash]:
                    candidates.add(matched_id)



        # * 2. Verify candidate matches against actual signature similarity
        best_match = None
        highest_sim = 0.0

        for cand_id in candidates:
            cand_sign = self.signatures[cand_id]
            sim = self.estimate_jaccard(signature, cand_sign)
            if sim > highest_sim:
                highest_sim = sim
                best_match = cand_id

            # ! DEBUGING
            print(f"[Debug {doc_id}] bands={self.num_bands}, r={self.rows_per_band}, candidates={candidates}, highest_sim={highest_sim:.4f}, threshold={self.threshold}")

        if best_match and highest_sim >= self.threshold:
            #  Duplicate found ! Return  it without indexing
            return (best_match, highest_sim)



        # * 3. Not a duplicate : store signature and indx into bands
        self.signatures[doc_id] = signature
        for band_idx in range(self.num_bands):
            start = band_idx * self.rows_per_band
            end = start + self.rows_per_band
            band_chunk = tuple(signature[start:end])
            band_hash =  hash(band_chunk)


            if band_hash not in self.tables[band_idx]:
                self.tables[band_idx][band_hash] = []
            self.tables[band_idx][band_hash].append(doc_id)



        return None


 
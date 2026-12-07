import math
import re
from typing import List, Set, Tuple


# * Lightweight built in stopword list (zero external NLP downloads needed)
STOPWORDS : Set[str] = {
    "a" , "an", "the", "and", "or", "but", "if", "while", "with", "of", "at",
    "by", "for", "to", "from", "in", "on", "into", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "can", "this", "that", "these",
    "those", "it", "its", "they", "their", "them", "he", "she", "his", "her",
    "we", "our", "you", "your", "as", "about", "than", "then", "so", "also",
    "just", "more", "most", "very", "such", "there", "here", "when", "where",
}


class TextRankSummarizer:
    """
    unsupervised extractive summarizer using textrank(Graph centrality).
    Reduces article volume by 70-80% in sub-milliseconds RAM before LLM calls.
    """


    def __init__(self, damping : float = 0.85, max_iter : int = 30, tol : float = 1e-5):
        self.damping = damping
        self.max_iter = max_iter
        self.tol = tol



    @staticmethod
    def split_sentences(text:str) -> List[str]:
        # ! Splits raw article text into clean sentences
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        return [s.strip() for s in parts if len(s.strip()) > 10]


    @staticmethod
    def tokenize_meaningful(sentence : str) -> Set[str]:
        # ! Extracts meaningful lowercase content tokens, stripping stopwords.
        words = re.findall(r"\b[a-z0-9]+\b", sentence.lower())
        return {w for w in words if w not in STOPWORDS and len(w)>1}


    @staticmethod
    def sentence_similarity(words_a : Set[str], words_b : Set[str]) -> float:
       """
        Log-normalized lexical overlap:
            |A & B| / (log(|A| + 1) + (log|B| + 1))
        Prevents long sentences from dominating purely by word count.
       """


       if not words_a or not words_b:
          return 0.0
       overlap = len(words_a & words_b)
       if overlap == 0:
          return 0.0
       denom = math.log(len(words_a) + 1) + math.log(len(words_b) + 1)
       return overlap/denom if denom > 0 else 0.0

    


    def summarize(self, text:str, top_k: int =3) -> List[str]:
        """
        Builds a sparse similarity graph over sentences, run PageRank power iteration,
        and returns the top_k most central sentences in their original order.
        """

        sentences = self.split_sentences(text)
        n = len(sentences)
        if n <= top_k:
            return sentences


        token_sets = [self.tokenize_meaningful(s) for s in sentences]

        # 1. Build sparse weighted undirected graph
        adj : List[List[Tuple[int, float]]] = [[] for _ in range(n)]
        out_sums = [0.0] * n


        for i in range(n):
            for j in range(i+1, n):
                weight = self.sentence_similarity(token_sets[i] , token_sets[j])

                if weight > 0.0:
                    adj[i].append((j , weight))
                    adj[j].append((i, weight))
                    out_sums[i] += weight
                    out_sums[j] += weight



        # 2. Power iteration until covergence
        scores = [1.0] * n
        for _ in range(self.max_iter):
            new_scores = [0.0] * n
            max_diff = 0.0


            for i in range(n):
                rank_sum = 0.0
                for neighbor_idx, weight in adj[i]:
                    if out_sums[neighbor_idx] > 0.0:
                        rank_sum += (weight/out_sums[neighbor_idx]) * scores[neighbor_idx]



                new_scores[i] = (1.0 - self.damping) + self.damping * rank_sum
                diff = abs(new_scores[i] - scores[i])
                if diff > max_diff:
                    max_diff = diff

            scores = new_scores
            if max_diff < self.tol:
                break



        # 3. Pick top_k highest-scoring sentences, then restore chronological order
        top_indices = sorted(range(n) , key=lambda idx : scores[idx], reverse=True)[:top_k]
        top_indices.sort()
        return [sentences[idx] for idx in top_indices]

import heapq
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

@dataclass
class NarrativeCluster :
    """
    Represents a live braking story cluster linking co-occuring entities..
    """

    entites : Set[str] = field(default_factory=set)
    article_count : int = 0
    headlines : List[str] = field(default_factory=list)



class DisjointSetUnion:
    """
    Union-Find with Iterative Path Compression + Union by Size
    Amortized Time Complexity : O(alpha(N) ~= O(1) per find/union.
    """

    def __init__(self):
        self.parent : Dict[str , str] = {}
        self.size :  Dict[str, int] = {}


    def add(self , x : str) -> None:
        if x not in self.parent:
            self.parent[x] = x
            self.size[x] = 1

    def find(self, x : str) -> str:
        """
        Finds root captain of 'x' and flatterns the path iteratively...
        """

        self.add(x)

        # 1. walk up to the root
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
 

        # 2. Path compression 
        curr = x
        while curr != root:
            nxt = self.parent[curr]
            self.parent[curr] = root
            curr = nxt 

        return root



    def union(self, a:str , b:str) -> Tuple[str , Optional[str]]:
        """
        Merges sets containing 'a' and 'b' using union by size
        Returns (winner_root, absorbed_loser_root) or (root , None) if already merged
        """

        root_a = self.find(a)
        root_b = self.find(b)

        if root_a == root_b:
            return root_a,None

        # Always attach smaller tree under larger tree
        if self.size[root_a] < self.size[root_b]:
            root_a, root_b = root_b, root_a

        self.parent[root_b] = root_a
        self.size[root_a] += self.size[root_b]
        return root_a,root_b



class TopKMinHeap : 
    """
    Fixed capacity Min heap keeping only the top k highest scoring items in O(K) Ram.
    """


    def __init__(self , k: int):
        self.k = k
        self._heap : List[Tuple[int, str]] = []


    def push(self, score : int, item_id : str) -> None:
        if self.k <= 0:
            return 

        if len(self._heap) < self.k:
            heapq.heappush(self._heap, (score, item_id))

        elif score > self._heap[0][0]:
            # New item beats the weakest member of TOP k-> swap in O(log K)
            heapq.heapreplace(self._heap, (score, item_id))



    def get_sorted_desc(self) -> List[Tuple[int, str]]:
        """
        Returns Top-K items ordered highest score first
        """
        return sorted(self._heap, key=lambda pair: pair[0], reverse=True)


class NarrativeEngine:
    """
    connects articles sharing entites into unified narratives via DSU
    and ranks the hottest breaking narratives via Top k minheap
    """

    def __init__(self):
        self.dsu = DisjointSetUnion()
        self.clusters : Dict[str, NarrativeCluster] = {}



    def ingest_article(self , entites : Set[str] , headline : str) -> Optional[str]:
        """
        Links all entities in an article into a single narrative cluster.
        """

        if not entites : 
            return None

        ent_list = sorted(entites)


        # Ensure every entity belong to an initialized root cluster
        for ent in ent_list:
            root = self.dsu.find(ent)
            if root not in self.clusters:
                self.clusters[root] = NarrativeCluster(entites={root})



        # Union all entites in this article together
        anchor = ent_list[0]
        for other in ent_list[1:]:
            winner, loser = self.dsu.union(anchor, other)
            if loser is not None and loser in self.clusters:
                # Merge absorbed cluster state into winner
                loser_cluster = self.clusters.pop(loser)
                winner_cluster = self.clusters[winner]
                winner_cluster.entites.update(loser_cluster.entites)
                winner_cluster.article_count += loser_cluster.article_count
                winner_cluster.headlines.extend(loser_cluster.headlines)


        final_root = self.dsu.find(anchor)
        self.clusters[final_root].article_count += 1
        self.clusters[final_root].headlines.append(headline)
        return final_root

    def get_top_narratives(self, k: int = 5) -> List[NarrativeCluster]:
        """Extracts Top-K active narratives using O(C log K) Min-Heap selection."""
        heap = TopKMinHeap(k)
        for root_id, cluster in self.clusters.items():
            heap.push(cluster.article_count, root_id)

        return [self.clusters[root_id] for _, root_id in heap.get_sorted_desc()]

        
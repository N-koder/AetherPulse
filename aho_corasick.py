from collections import deque
from typing import Dict, Optional, List, Tuple, Set


class TrieNode:
    """
    Memory-compact trie node using __slots__ to eliminate per-instance __dict__ overhead.
    """

    __slots__ = ("children" , "fail", "own_pattern", "outputs")

    def __init__(self):
        self.children : Dict[str , "TrieNode"] = {}
        self.fail : Optional["TrieNode"] = None
        self.own_pattern : Optional[str] = None
        self.outputs : List[str] = []


class AhoCorasick:
    """
    Aho-Corasick Multi-Pattern Automation.
    Scans text for thousand of patterns simultaneously in O(N + Z) single-pass time.
    """


    def __init__(self):
        self.root = TrieNode()
        self.pattern_count = 0
        self._built = False

    def add_pattern(self, pattern: str) -> None:
        """
        Inserts a normalized keyword/entity into the Trie. O(L) where L = pattern length.
        """

        clean = pattern.strip().lower()
        if not clean:
            return


        node = self.root 
        for ch in clean:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]

        if node.own_pattern is None:
            node.own_pattern = clean
            self.pattern_count += 1
        self._built = False


    def build(self) -> None:
        """
        constructs failure links and dictionary output links using BFS
        Must run once after adding patterns (auto-called on search if needed).
        """

        queue : deque[TrieNode] = deque()


        # Depth 1 : nodes always fail back to root

        for child in self.root.children.values():
            child.fail = self.root
            child.outputs = [child.own_pattern] if child.own_pattern else[]
            queue.append(child)


        # BFS so parent failure links are always resolved first
        while queue :
            current = queue.popleft()

            for ch, child in current.children.items():
                queue.append(child)


                # walk up failures links until we find a node that transitions on `ch`
                fail_node = current.fail
                while fail_node is not None and ch not in fail_node.children:
                    fail_node = fail_node.fail

                child.fail = fail_node.children[ch] if fail_node else self.root

                # Rebuild outputs cleanlu (idempotent) + inherit matches from failures suffix
                child.outputs = [child.own_pattern] if child.own_pattern else[]
                if child.fail.outputs:
                    child.outputs.extend(child.fail.outputs)

        self._built = True

    def search(self, text: str, whole_words : bool = True) -> List[Tuple[int,int,str]]:
        """
        scans `text` in a single O(N) pass and returns (start, end, matched_pattern).
        when whole_words = True, ignores partial matches inside larger words(e.g. `ai` in `said`)
        """


        if not self._built:
            self.build()

        lowered = text.lower()
        n = len(lowered)
        node = self.root
        matches : List[Tuple[int,int,str]] = []


        for i, ch in enumerate(lowered):
            # Follow failure transisiton while character doesn't match 
            while node is not None and ch not in node.children:
                node  = node.fail

            node = node.children[ch] if node else self.root


            # Record all patterns ending at index i
            for pat in node.outputs:
                start = i - len(pat) + 1
                if whole_words:
                    left_ok =  (start == 0) or (not pat[0].isalnum()) or (not lowered[start - 1].isalnum())

                    right_ok = (i == n-1) or (not pat[-1].isalnum()) or (not lowered[i+1].isalnum())


                    if not (left_ok and right_ok):
                        continue
                matches.append((start , i + 1 , pat))
        
        return matches
        
    def extract_entities(self, text: str,whole_words : bool = True) -> Set[str]:
        """
        Convenience helper returning the unique set of matched entities
        """

        return {pat for _, _, pat in self.search(text, whole_words=whole_words)}

    
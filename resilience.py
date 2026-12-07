import asyncio
import time
from enum import Enum
from typing import Any, Callable, Dict, Optional


class _LRUNode:
    """Doubly-linked-list node with __slots__ for minimal RAM overhead"""
    __slots__ = ("key", "value", "prev", "next")


    def __init__(self, key : str = "", value : Any = None):
        self.key = key
        self.value = value
        self.prev : Optional["_LRUNode"] = None
        self.next : Optional["_LRUNode"] = None


class LRUCache:
    """
    O(1)Least-Recently-Used Cache using Hash Map + Doubly Linked List.
    Bounds memory strictly to `capacity` items.
    """


    def __init__(self, capacity : int = 1000):
        if capacity <= 0:
            raise ValueError("capacity must be greater than 0")

        self.capacity = capacity
        self.map : Dict[str, _LRUNode] = {}


        # Dummy sentinel head (MRU side) and tail (LRU side) eliminate edge-case null checks
        self.head = _LRUNode()
        self.tail = _LRUNode()
        self.head.next = self.tail
        self.tail.prev = self.head


        self.hits = 0
        self.misses = 0




    def _remove(self, node : _LRUNode) -> None:
        """
        Unlinks a node in O(1) pointer updates.
        """
        node.prev.next = node.next
        node.next.prev = node.prev



    def _add_to_front(self, node : _LRUNode) -> None:
        """
        Inserts a node right after sentinel head (Most Recently User) in  O(1)
        """

        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node


    def get(self, key: str) -> Optional[Any]:
        node = self.map.get(key)
        if node is None:
            self.misses += 1
            return None

        self.hits += 1
        self._remove(node)
        self._add_to_front(node)
        return node.value



    def put(self, key : str, value : Any) -> None:
        if key in self.map:
            node = self.map[key]
            node.value = value
            self._remove(node)
            self._add_to_front(node)
            return


        if len(self.map) >=self.capacity:
            # Evict Least Recently Used node sitting right before sentinel tail
            lru_node = self.tail.prev
            self._remove(lru_node)
            del self.map[lru_node.key]



        new_node = _LRUNode(key,value)
        self.map[key] = new_node
        self._add_to_front(new_node)



class TokenBucket : 
    """
    smooth token bucket rate limiter  using continous monotonic clock refill
    supports shorts bursts up to 'capacity' while enforcing 'refill_rate' req/sec.
    """


    def __init__(self, capacity : float, refill_rate : float):
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()


    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity , self.tokens + elapsed * self.refill_rate)
        self.last_refill = time.monotonic()



    def allow(self, cost: float = 1.0) -> bool:
        """
        Non-blocking check : returns True and consumes token if available
        """
        self._refill()
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


    async def acquire(self, cost: float =  1.0) -> None:
        """
        Async wait until enough tokens refill without blocking the event loop.
        """

        while True:
            self._refill()
            if self.tokens >= cost:
                self.tokens -= cost
                return
            wait_sec = (cost - self.tokens) / self.refill_rate
            await asyncio.sleep(wait_sec)


class CircuitState(Enum):
        CLOSED = "CLOSED"
        OPEN = "OPEN"
        HALF_OPEN = "HALF_OPEN"


class CircuitBreaker :
    """
    Protects workers from cascading outages when external APIs fail or time out.
    Falls back gracefully instead of blocking on dead downstream services.
    """


    def __init__(self , failure_threshold : int = 3, recovery_timeout : float  = 5.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.opened_at = 0.0

    def _check_state(self) -> None:
        if self.state == CircuitState.OPEN:
            if time.monotonic() - self.opened_at >= self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN


    def call(self, fn: Callable[..., Any], fallback : Callable[..., Any], *args : Any) -> Any:
        """
        Executes 'fn(*args)' when healthy; fast-fails to 'fallback(*args)' when OPEN.
        """

        self._check_state()

        if self.state == CircuitState.OPEN:
            return fallback(*args)



        try:
            result = fn(*args)
            # success in CLOSED or HALF OPEN resets the breaker
            self.failure_count = 0
            self.state = CircuitState.CLOSED
            return result

        except Exception:
            self.failure_count += 1
            if self.state == CircuitState.HALF_OPEN or self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                self.opened_at = time.monotonic()

            return fallback(*args)
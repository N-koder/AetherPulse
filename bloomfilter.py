import math 
import hashlib
from typing import List



class BloomFilter:

    def __init__(self, expected_elements : int, false_positive_rate : float = 0.001):
        if not (0 < false_positive_rate < 1):
            raise ValueError("false_positive_rate must be between 0 and 1.")
        if expected_elements <=0:
            raise ValueError("expected_elements must be greater than 0.")

        self.expected_elements = expected_elements
        self.false_positive_rate = false_positive_rate


        # 1. calculate optimal size of bit array(m) in bits

        self.size_bits = self._get_optimal_size(expected_elements, false_positive_rate)

        # 2. Calculate optimal number of hash functions(k)
        self.num_hashes = self._get_optimal_num_hashes(self.size_bits, expected_elements)


        # 3. Allocate the bit array using a bytearray (1 byte = 8 bits)
        # bytearray -> continguous in RAM (Mechnical sympthay/ cache-friendly)
        num_bytes = (self.size_bits + 7) // 8
        self.bit_array = bytearray(num_bytes)
        self.items_count = 0


    @staticmethod
    def _get_optimal_size(n: int , p: float) -> int:
        """m = -n(n*ln(p))/(ln(2)^2)"""
        m = -(n * math.log(p))/(math.log(2) ** 2)
        return int(math.ceil(m))



    @staticmethod
    def _get_optimal_num_hashes(m : int, n: int) -> int:
        """k = (m/n) * ln(2)"""
        k = (m/n)*math.log(2)
        return int(math.ceil(k))




    def _get_hashes(self, item: str) -> List[int]:
        """
        Kirsch-Mitzenmacher Technique

        g_i(x) = (h1(x) + i * h2(x)) % size_bits
        """


        # MD5 produces a 128 bit digest (16 bits)
        digest = hashlib.md5(item.encode("utf-8")).digest()


        # split into 64 bit integers
        h1 = int.from_bytes(digest[:8], byteorder="little")
        h2 = int.from_bytes(digest[8:], byteorder = "little")


        indices = []
        for i in range(self.num_hashes):
            combined_hash = (h1 + i * h2) % self.size_bits
            indices.append(combined_hash)
        return indices



    def add(self, item : str) -> None:
        """Adds an item into the filter. O(k) time"""

        for bit_index in self._get_hashes(item):
            byte_index = bit_index//8
            bit_offset = bit_index % 8

            # Bitwise OR to flip the bit to 1
            self.bit_array[byte_index] |= (1 << bit_offset)

        self.items_count += 1



    def __contains__(self, item : str) -> bool:
        """
        check if item is present
        returns :
            false : 100% guranteed item was never added
            true : item was probably added(subjext to false_positive_rate).
        """

        for bit_index in self._get_hashes(item):
            byte_index = bit_index//8
            bit_offset = bit_index % 8

            # If any bit it 0, the item was definitely not inserted
            if not (self.bit_array[byte_index] & (1<<bit_offset)):
                return False
        return True


    
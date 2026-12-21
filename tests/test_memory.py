import unittest

import helpers  # noqa: F401
import memory

G1_INFO = """12345:
 garbage-first heap   total reserved 1048576K, committed 1048576K, used 436879K [0x00000000c0000000, 0x0000000100000000)
  region size 1024K, 26 young (26624K), 0 survivors (0K)
 Metaspace       used 900K, committed 1088K, reserved 1114112K
"""

SERIAL_INFO = """12345:
 def new generation   total 9792K, used 3584K [0x00000000c0000000, 0x00000000c0aa0000, 0x00000000d5550000)
 tenured generation   total 21888K, used 0K [0x00000000d5550000, 0x00000000d6aa0000, 0x0000000100000000)
"""

SMAPS = """00400000-00401000 r-xp 00000000 08:01 1                          /usr/bin/java
Size:                  4 kB
Rss:                   4 kB
c0000000-d0000000 rw-p 00000000 00:00 0
Size:             262144 kB
Rss:              200000 kB
d0000000-100000000 ---p 00000000 00:00 0
Size:             786432 kB
Rss:                   0 kB
7f0000000000-7f0000100000 rw-p 00000000 00:00 0
Size:               1024 kB
Rss:                 900 kB
"""

ZGC_SMAPS = """40000000000-40040000000 rw-s 00000000 00:01 525822                     /memfd:java_heap (deleted)
Size:            1048576 kB
Rss:              238816 kB
7f0000000000-7f0000100000 rw-p 00000000 00:00 0
Size:               1024 kB
Rss:                 900 kB
"""


class MemoryTest(unittest.TestCase):
    def test_g1_range(self):
        self.assertEqual(memory.heap_ranges(G1_INFO), [(0xC0000000, 0x100000000)])

    def test_serial_ranges_cover_both_generations(self):
        ranges = memory.heap_ranges(SERIAL_INFO)
        self.assertEqual(min(a for a, _ in ranges), 0xC0000000)
        self.assertEqual(max(b for _, b in ranges), 0x100000000)

    def test_only_heap_mappings_count(self):
        self.assertEqual(memory.heap_resident_kb(SMAPS, memory.heap_ranges(G1_INFO)), 200000)

    def test_zgc_memfd_found_by_name(self):
        self.assertEqual(memory.heap_resident_kb(ZGC_SMAPS, []), 238816)

    def test_unknown_heap_gives_none(self):
        self.assertIsNone(memory.heap_resident_kb(SMAPS, []))


if __name__ == "__main__":
    unittest.main()

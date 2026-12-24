"""LSM memtable/SSTable merge with tombstones, Bloom filter, page split.

Fictional NorthHarvest keys, in-memory only, standard library only.
"""
import hashlib

TOMBSTONE = object()


class LsmStore:
    def __init__(self, memtable_limit=4):
        if memtable_limit < 1:
            raise ValueError("memtable_limit must be at least 1")
        self.memtable = {}
        self.sstables = []  # oldest first; each is a sorted dict snapshot
        self.memtable_limit = memtable_limit

    def put(self, key, value):
        self.memtable[key] = value
        if len(self.memtable) >= self.memtable_limit:
            self.flush()

    def delete(self, key):
        self.put(key, TOMBSTONE)

    def flush(self):
        if not self.memtable:
            return None
        table = dict(sorted(self.memtable.items()))
        self.sstables.append(table)
        self.memtable = {}
        return table

    def get(self, key):
        """Newest wins: memtable first, then SSTables newest to oldest."""
        if key in self.memtable:
            value = self.memtable[key]
            return None if value is TOMBSTONE else value
        for table in reversed(self.sstables):
            if key in table:
                value = table[key]
                return None if value is TOMBSTONE else value
        return None

    def compact(self):
        """Merge all SSTables into one; tombstones drop the key for good."""
        merged = {}
        for table in self.sstables:  # oldest first, newer overwrites
            merged.update(table)
        merged = {k: v for k, v in sorted(merged.items()) if v is not TOMBSTONE}
        self.sstables = [merged] if merged else []
        return merged

    def stats(self):
        return {"memtable_keys": len(self.memtable),
                "sstable_count": len(self.sstables),
                "sstable_keys": [len(t) for t in self.sstables]}


class BloomFilter:
    """Bit array + k hash positions. No false negatives, some false positives."""

    def __init__(self, size_bits=256, hash_count=3):
        if size_bits < 8 or hash_count < 1:
            raise ValueError("size_bits >= 8 and hash_count >= 1 required")
        self.size_bits = size_bits
        self.hash_count = hash_count
        self.bits = bytearray(size_bits)
        self.inserted = 0

    def _positions(self, key):
        digest = hashlib.sha256(key.encode()).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") or 1
        return [(h1 + i * h2) % self.size_bits for i in range(self.hash_count)]

    def add(self, key):
        for pos in self._positions(key):
            self.bits[pos] = 1
        self.inserted += 1

    def might_contain(self, key):
        return all(self.bits[pos] for pos in self._positions(key))

    def false_positive_rate(self, absent_keys):
        if not absent_keys:
            return 0.0
        hits = sum(1 for k in absent_keys if self.might_contain(k))
        return hits / len(absent_keys)


def split_page(keys, capacity):
    """B-tree page split model: an overfull sorted page splits at the median.

    Returns (left_keys, promoted_key, right_keys). The promoted key moves
    up to the parent page, which is how the tree stays balanced and shallow.
    """
    if capacity < 2:
        raise ValueError("capacity must be at least 2")
    ordered = sorted(keys)
    if len(ordered) <= capacity:
        raise ValueError("page is not overfull; no split needed")
    if len(set(ordered)) != len(ordered):
        raise ValueError("duplicate keys in page")
    mid = len(ordered) // 2
    return ordered[:mid], ordered[mid], ordered[mid + 1:]


def tree_height_estimate(keys, fanout):
    """Levels needed if each page points to `fanout` children."""
    if fanout < 2 or keys < 1:
        raise ValueError("fanout >= 2 and keys >= 1 required")
    height, capacity = 1, fanout
    while capacity < keys:
        capacity *= fanout
        height += 1
    return height

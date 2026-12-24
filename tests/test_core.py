import pytest
from storage_engine.core import (LsmStore, BloomFilter, split_page,
    tree_height_estimate, TOMBSTONE)

def test_put_and_get_from_memtable():
    s = LsmStore(memtable_limit=10)
    s.put("oats", 12)
    assert s.get("oats") == 12

def test_missing_key_returns_none():
    assert LsmStore().get("nope") is None

def test_flush_moves_memtable_to_sstable():
    s = LsmStore(memtable_limit=2)
    s.put("a", 1); s.put("b", 2)
    assert s.stats() == {"memtable_keys": 0, "sstable_count": 1, "sstable_keys": [2]}
    assert s.get("a") == 1

def test_newest_write_wins_across_tables():
    s = LsmStore(memtable_limit=2)
    s.put("oats", 10); s.put("honey", 5)   # flush 1
    s.put("oats", 99); s.put("jam", 3)     # flush 2
    assert s.get("oats") == 99

def test_memtable_shadows_sstable():
    s = LsmStore(memtable_limit=2)
    s.put("oats", 10); s.put("honey", 5)
    s.put("oats", 42)
    assert s.get("oats") == 42

def test_tombstone_hides_older_value():
    s = LsmStore(memtable_limit=2)
    s.put("oats", 10); s.put("honey", 5)
    s.delete("oats")
    assert s.get("oats") is None
    assert s.get("honey") == 5

def test_compaction_merges_and_drops_tombstones():
    s = LsmStore(memtable_limit=2)
    s.put("oats", 10); s.put("honey", 5)
    s.put("oats", 99); s.delete("honey")
    s.flush()
    merged = s.compact()
    assert merged == {"oats": 99}
    assert s.stats()["sstable_count"] == 1

def test_compaction_keeps_newest_value():
    s = LsmStore(memtable_limit=1)
    for value in (1, 2, 3):
        s.put("k", value)
    assert s.compact() == {"k": 3}

def test_flush_empty_memtable_is_noop():
    s = LsmStore()
    assert s.flush() is None
    assert s.stats()["sstable_count"] == 0

def test_bad_memtable_limit_rejected():
    with pytest.raises(ValueError):
        LsmStore(memtable_limit=0)

def test_bloom_no_false_negatives():
    bf = BloomFilter(size_bits=1024, hash_count=3)
    keys = [f"sku-{i}" for i in range(100)]
    for k in keys:
        bf.add(k)
    assert all(bf.might_contain(k) for k in keys)

def test_bloom_empty_filter_says_no():
    bf = BloomFilter()
    assert bf.might_contain("anything") is False

def test_bloom_false_positive_rate_is_low():
    bf = BloomFilter(size_bits=2048, hash_count=4)
    for i in range(100):
        bf.add(f"present-{i}")
    rate = bf.false_positive_rate([f"absent-{i}" for i in range(500)])
    assert rate < 0.05

def test_bloom_validation():
    with pytest.raises(ValueError):
        BloomFilter(size_bits=4)

def test_split_page_promotes_median():
    left, promoted, right = split_page([10, 20, 30, 40, 50], capacity=4)
    assert (left, promoted, right) == ([10, 20], 30, [40, 50])

def test_split_page_sorts_first():
    left, promoted, right = split_page([50, 10, 30, 20, 40], capacity=4)
    assert promoted == 30 and left == [10, 20] and right == [40, 50]

def test_split_page_not_overfull_rejected():
    with pytest.raises(ValueError):
        split_page([1, 2, 3], capacity=4)

def test_split_page_duplicates_rejected():
    with pytest.raises(ValueError):
        split_page([1, 2, 2, 3, 4], capacity=4)

def test_tree_height_small():
    assert tree_height_estimate(keys=100, fanout=100) == 1

def test_tree_height_grows_logarithmically():
    assert tree_height_estimate(keys=1_000_000, fanout=100) == 3

def test_read_after_compaction_still_correct():
    s = LsmStore(memtable_limit=2)
    s.put("a", 1); s.put("b", 2); s.put("c", 3); s.put("d", 4)
    s.compact()
    assert [s.get(k) for k in "abcd"] == [1, 2, 3, 4]

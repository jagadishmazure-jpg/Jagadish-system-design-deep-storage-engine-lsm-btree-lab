import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from storage_engine.core import LsmStore, BloomFilter, split_page, tree_height_estimate
store = LsmStore(memtable_limit=3)
for key, value in [("oats", 120), ("honey", 45), ("flour", 80)]:
    store.put(key, value)
print("after first flush:", store.stats())
store.put("oats", 99)
store.delete("honey")
store.put("jam", 30)
print("after second flush:", store.stats())
print(f"get oats={store.get('oats')} (newest wins) get honey={store.get('honey')} (tombstone)")
merged = store.compact()
print(f"after compaction: {merged} stats={store.stats()}")
bf = BloomFilter(size_bits=2048, hash_count=4)
for i in range(100):
    bf.add(f"sku-{i}")
print(f"bloom: sku-42 present? {bf.might_contain('sku-42')}; false-positive rate on 500 absent keys = {bf.false_positive_rate([f'absent-{i}' for i in range(500)]):.3f}")
left, promoted, right = split_page([10, 20, 30, 40, 50], capacity=4)
print(f"b-tree page split: left={left} promoted={promoted} right={right}")
print(f"height estimate for 1,000,000 keys at fanout 100: {tree_height_estimate(1_000_000, 100)} levels")
print("Note: in-memory model; no disk I/O.")

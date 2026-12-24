import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from storage_engine.core import LsmStore, BloomFilter, split_page
s = LsmStore(memtable_limit=2)
s.put("oats", 10); s.put("honey", 5); s.put("oats", 99); s.delete("honey"); s.flush()
assert s.get("oats") == 99 and s.get("honey") is None
assert s.compact() == {"oats": 99}
bf = BloomFilter(size_bits=1024)
bf.add("sku-1")
assert bf.might_contain("sku-1")
assert split_page([10, 20, 30, 40, 50], 4)[1] == 30
print("PASS storage engine gate: LSM merge/tombstones, Bloom filter, page split verified")

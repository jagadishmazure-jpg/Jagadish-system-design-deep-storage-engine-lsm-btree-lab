# Jagadish-system-design-deep-storage-engine-lsm-btree-lab

By Aventure Cloud

## Storage Engines: LSM Tree, Bloom Filter, B-Tree Pages

A miniature LSM store for fictional NorthHarvest keys: memtable writes, flush to immutable SSTables, newest-wins reads, tombstone deletes, and compaction merge. Plus a Bloom filter with measured false positives on fictional keys, and a B-tree page-split model.

All data is fictional (NorthHarvest) and offline. Standard library only;
no keys, no live services.

## Run it

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py
uv run --with pytest python -m pytest -q
```

The demo prints the real behaviour of the code. The evaluation gate checks
that behaviour and prints PASS only when every check holds.

## Layout

- `storage_engine/core.py` — the implementation
- `tests/test_core.py` — the test suite
- `scripts/demo.py` — runnable demonstration
- `scripts/eval_gate.py` — evaluation gate

## Honest limits

In-memory teaching model: SSTables are sorted dictionaries, there is no disk I/O, WAL, or crash recovery, and the B-tree model shows one page split, not a full tree with balancing and rebalancing on delete.

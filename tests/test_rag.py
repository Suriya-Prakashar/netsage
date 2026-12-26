from app.rag import split


def test_split_overlaps_and_handles_empty():
    parts = split("a" * 2500)
    assert len(parts) == 3
    assert all(len(p) <= 1200 for p in parts)
    assert split("   ") == []

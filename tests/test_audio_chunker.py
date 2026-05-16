from app.services.audio_chunker import build_chunk_ranges


def test_build_chunk_ranges_for_short_audio():
    ranges = build_chunk_ranges(total_duration_seconds=300, chunk_seconds=1200)

    assert ranges == [(0, 300)]


def test_build_chunk_ranges_for_long_audio():
    ranges = build_chunk_ranges(total_duration_seconds=2466.88, chunk_seconds=1200)

    assert ranges == [(0, 1200), (1200, 1200), (2400, 67)]


def test_build_chunk_ranges_with_overlap():
    ranges = build_chunk_ranges(
        total_duration_seconds=2500,
        chunk_seconds=1200,
        overlap_seconds=10,
    )

    assert ranges == [(0, 1200), (1190, 1200), (2380, 120)]

import pytest

from src.models import URL


class TestEncode:
    @pytest.mark.parametrize("row_id", [-1, -100])
    def test_encode_negative_raises(self, row_id):
        with pytest.raises((ValueError, IndexError)):
            URL.encode(row_id)

    def test_encode_properties(self):
        """Unique codes, only base62 chars, and exact length — tested in one pass."""
        # IDs 0-999 map to values ID_OFFSET..ID_OFFSET+999; 62^3=238_328 so all are exactly 3 chars
        expected_length = len(URL.encode(0))
        valid_chars = set(URL.ALPHABET)
        short_codes = [URL.encode(row_id) for row_id in range(1000)]
        assert len(short_codes) == len(set(short_codes)), "short codes must be unique"
        for short_code in short_codes:
            assert set(short_code).issubset(valid_chars), f"invalid chars in {short_code!r}"
            assert len(short_code) == expected_length, (
                f"expected length {expected_length}, got {len(short_code)} for {short_code!r}"
            )


class TestDecode:
    @pytest.mark.parametrize("short_code", ["!", "!!", "+abc", "abc/def", " ", "\n", "abc!123"])
    def test_decode_invalid_chars_raises(self, short_code):
        with pytest.raises(ValueError):
            URL.decode(short_code)

    def test_decode_empty_string_raises(self):
        with pytest.raises(ValueError):
            URL.decode("")


class TestRoundTrip:
    @pytest.mark.parametrize(
        "row_id", [0, 1, 9, 10, 35, 36, 61, 62, 63, 500, 999, 100_000, 2_147_483_647]
    )
    def test_encode_decode_roundtrip(self, row_id):
        assert URL.decode(URL.encode(row_id)) == row_id

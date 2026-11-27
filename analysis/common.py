"""common.py - helpers shared by the analysis scripts."""


def parse_size(text):
    """'32K' -> 32768, '4M' -> 4194304, '512' -> 512 (binary units)."""
    text = text.strip().upper()
    mult = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
    return int(float(text[:-1]) * mult[text[-1]]) if text[-1] in mult else int(text)

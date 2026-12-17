"""为检查图绘制帧号和时间码，免装字体及 drawtext。"""

# 每行 5 位，从左到右由高位到低位。仅绘制工具生成的标签。
_FONT = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 6, 6),
    ":": (0, 6, 6, 0, 6, 6, 0),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 16, 30, 1, 1, 30),
    "6": (14, 16, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 1, 14),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "s": (0, 0, 15, 16, 14, 1, 30),
}


def caption_band(text: str, width: int, height: int = 28) -> bytes:
    """输出一行居中的 RGB24 深底浅字，按宽度和高度自动缩放。"""
    columns = 6 * len(text) - 1
    if not text or width < columns or height < 7:
        raise ValueError("时间标签为空或超出画布")
    # 时间码短，可放大一档。帧号位数随镜头变化时维持同一字号。
    scale = min(3 if ":" in text else 2, width // columns, max(1, height // 9))
    x = (width - columns * scale) // 2
    y = (height - 7 * scale) // 2
    band = bytearray(b"\x16\x1d\x27" * width * height)
    ink = b"\xe3\xee\xfa" * scale
    for i, char in enumerate(text):
        for row, bits in enumerate(_FONT[char]):
            for col in range(5):
                if bits & (16 >> col):
                    for dy in range(scale):
                        start = 3 * ((y + row * scale + dy) * width + x + (6 * i + col) * scale)
                        band[start:start + len(ink)] = ink
    return bytes(band)

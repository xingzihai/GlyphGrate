"""Geometry and binary masks. Coordinates grow rightwards and downwards."""
from dataclasses import dataclass
from secrets import token_bytes

import numpy as np


PITCH = 25.4 / 30                    # 300 dpi 恰好 10 点，600 dpi 恰好 20 点
SIDE = 192
WIDTH = PITCH * SIDE
DEFAULT = "春夏秋冬"


@dataclass(frozen=True)
class Layout:
    name: str
    title: str
    unit: int                         # 每单元宽度，高度固定为 8
    rise: int                         # 04 相对于 01 向上移动的格数
    drop: int                         # 03 左右翻面后向下微移的格数
    back: int                         # 背景、笔画、中间位置的黑格数
    ink: int
    neutral: int

    @property
    def cols(self):
        return SIDE // self.unit

    @property
    def shape(self):
        return SIDE + 16, SIDE + 2 * self.unit

    @property
    def roi(self):
        return np.s_[8:8+SIDE, self.unit:self.unit+SIDE]


CHECK = Layout("check", "棋盘格", 6, 2, 1, 24, 23, 40)
DENSE = Layout("dense", "深底", 8, 4, 0, 52, 44, 48)
LAYOUTS = (CHECK, DENSE)

# 每对位置在同一列，或两端都避开左右边界，减少横移时跨单元的黑量变化。
# 四对坐标均为局部 (x, y)。其在 B 上的投影互不相交。
PAIRS = (((1, 7), (3, 7)), ((2, 2), (4, 2)),
         ((5, 5), (5, 7)), ((1, 1), (3, 1)))

# 每个逻辑单元内交错的行组。与未选中的行相遇时，逐行恰有 6 格着黑。
# 上移 1、2、3 格时，全部行都满足这一条件。
ROWS = ((4, 6), (2, 5), (0, 1), (3, 7))
BANDS = np.array([[int(i) for i in bits] for bits in (
    "10000111", "10000111", "10000111", "10000111",
    "10110100", "11001100", "11010010", "10011001")], bool)


def coins(shape):
    count = int(np.prod(shape))
    data = np.frombuffer(token_bytes((count + 7) // 8), np.uint8)
    return np.unpackbits(data, count=count).reshape(shape).astype(bool)


def film(x, y, pose, s):
    """从 A 上的坐标反查 B。仅生成外沿填充时循环索引，读取从不环绕。"""
    h, w = s.shape
    return ((x, y), (w-1-x, h-1-y), (w-1-x, (y-s.drop) % h),
            (x, (y+s.rise) % h))[pose]


def build(targets, s):
    t = np.pad(np.asarray(targets, bool), ((0, 0), (1, 1), (1, 1)))
    k = t.shape[1:]
    iy, ix = np.indices(k)
    y, x = 8*iy, s.unit*ix
    if s == CHECK:
        a = (np.indices(s.shape).sum(axis=0) % 2 == 0)
        b = a.copy()
        for p, pair in enumerate(PAIRS):
            bit = coins(k)
            for j, (u, v) in enumerate(pair):
                bx, by = film(x+u, y+v, p, s)
                a[y+v, x+u] = (bit == j)
                b[by, bx] = ((bit ^ ~t[p]) == j)
    else:
        a = np.zeros(s.shape, bool)
        b = np.zeros_like(a)
        for p, rows in enumerate(ROWS):
            for r in rows:
                bit = coins(k)
                for u, value in enumerate(BANDS[r]):
                    bx, by = film(x+u, y+r, p, s)
                    a[y+r, x+u] = bit ^ value
                    b[by, bx] = bit ^ value ^ ~t[p]
    return a, b


def layers(b, s, pose):
    if pose == 0:
        return b
    if pose == 1:
        return b[::-1, ::-1]
    if pose == 2:
        return b[:, ::-1]
    if pose == 3:
        return b
    raise ValueError("姿态编号越界")


def window(a, b, s, pose, dx=0, dy=0, slide=None):
    """整格位移。只取固定读窗，越界报错，不能把离开纸面的格子绕回。"""
    x = s.unit - dx
    y = 8 - dy - (s.drop if pose == 2 else 0)
    if pose == 3:
        y += s.rise if slide is None else slide
    if not (0 <= x <= 2*s.unit and 0 <= y <= 16):
        raise ValueError("偏移超出留边")
    top = layers(b, s, pose)[y:y+SIDE, x:x+SIDE]
    return a[s.roi] | top


def counts(view, s):
    return view.reshape(24, 8, s.cols, s.unit).sum(axis=(1, 3))


def verify(a, b, targets, s):
    for p, target in enumerate(targets):
        view = window(a, b, s, p)
        np.testing.assert_array_equal(counts(view, s), np.where(target, s.ink, s.back))
        if s == CHECK and (view[::2, 1::2].any() or view[1::2, ::2].any()):
            raise ValueError("棋盘白格不得着墨")
    for k in range(1, s.rise):
        if not (counts(window(a, b, s, 3, slide=k), s) == s.neutral).all():
            raise ValueError(f"第 {k} 格未完全消隐")

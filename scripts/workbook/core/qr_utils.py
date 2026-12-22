"""Zero-dependency pure-Python ISO/IEC 18004 Byte-mode QR Code encoder & vector SVG renderer.

Supports QR Code Versions 1–10 with Error Correction levels L, M, Q, H,
GF(256) Reed-Solomon encoding (primitive polynomial 0x11D), full ISO block
interleaving, alignment/timing/finder patterns, BCH format info, Golay version
info (V7–V10), 8-mask penalty evaluation, and crisp horizontal-run merged SVG.
"""

from __future__ import annotations

import html
from typing import Final

# GF(256) tables with primitive polynomial x^8 + x^4 + x^3 + x^2 + 1 (0x11D)
_GF_EXP: list[int] = [0] * 512
_GF_LOG: list[int] = [0] * 256


def _init_gf() -> None:
    x = 1
    for i in range(255):
        _GF_EXP[i] = x
        _GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        _GF_EXP[i] = _GF_EXP[i - 255]


_init_gf()


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        root = _GF_EXP[i]
        nxt = [0] * (len(poly) + 1)
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, root)
        poly = nxt
    return poly


def _rs_compute_ec(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    res = list(data) + [0] * ec_count
    for i in range(len(data)):
        factor = res[i]
        if factor != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], factor)
    return res[len(data) :]


# ISO/IEC 18004 EC & block structure for Versions 1..10
# Format: (ec_per_block, g1_blocks, g1_data, g2_blocks, g2_data)
_EC_TABLE: Final[dict[tuple[int, str], tuple[int, int, int, int, int]]] = {
    (1, "L"): (7, 1, 19, 0, 0),
    (1, "M"): (10, 1, 16, 0, 0),
    (1, "Q"): (13, 1, 13, 0, 0),
    (1, "H"): (17, 1, 9, 0, 0),
    (2, "L"): (10, 1, 34, 0, 0),
    (2, "M"): (16, 1, 28, 0, 0),
    (2, "Q"): (22, 1, 22, 0, 0),
    (2, "H"): (28, 1, 16, 0, 0),
    (3, "L"): (15, 1, 55, 0, 0),
    (3, "M"): (26, 1, 44, 0, 0),
    (3, "Q"): (18, 2, 17, 0, 0),
    (3, "H"): (22, 2, 13, 0, 0),
    (4, "L"): (20, 1, 80, 0, 0),
    (4, "M"): (18, 2, 32, 0, 0),
    (4, "Q"): (26, 2, 24, 0, 0),
    (4, "H"): (16, 4, 9, 0, 0),
    (5, "L"): (26, 1, 108, 0, 0),
    (5, "M"): (24, 2, 43, 0, 0),
    (5, "Q"): (18, 2, 15, 2, 16),
    (5, "H"): (22, 2, 11, 2, 12),
    (6, "L"): (18, 2, 68, 0, 0),
    (6, "M"): (16, 4, 27, 0, 0),
    (6, "Q"): (24, 4, 19, 0, 0),
    (6, "H"): (28, 4, 15, 0, 0),
    (7, "L"): (20, 2, 78, 0, 0),
    (7, "M"): (18, 4, 31, 0, 0),
    (7, "Q"): (18, 2, 14, 4, 15),
    (7, "H"): (26, 4, 13, 1, 14),
    (8, "L"): (24, 2, 97, 0, 0),
    (8, "M"): (22, 2, 38, 2, 39),
    (8, "Q"): (22, 4, 18, 2, 19),
    (8, "H"): (26, 4, 14, 2, 15),
    (9, "L"): (30, 2, 116, 0, 0),
    (9, "M"): (22, 3, 36, 2, 37),
    (9, "Q"): (20, 4, 16, 4, 17),
    (9, "H"): (24, 4, 12, 4, 13),
    (10, "L"): (18, 2, 68, 2, 69),
    (10, "M"): (26, 4, 43, 1, 44),
    (10, "Q"): (24, 6, 19, 2, 20),
    (10, "H"): (28, 6, 15, 2, 16),
}

_ALIGNMENT_CENTERS: Final[dict[int, list[int]]] = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
}

_REMAINDER_BITS: Final[dict[int, int]] = {
    1: 0,
    2: 7,
    3: 7,
    4: 7,
    5: 7,
    6: 7,
    7: 0,
    8: 0,
    9: 0,
    10: 0,
}

_EC_FORMAT_BITS: Final[dict[str, int]] = {
    "L": 0b01,
    "M": 0b00,
    "Q": 0b11,
    "H": 0b10,
}


def _select_version(byte_len: int, ec: str) -> int:
    for version in range(1, 11):
        _, g1_b, g1_d, g2_b, g2_d = _EC_TABLE[(version, ec)]
        total_data_cw = g1_b * g1_d + g2_b * g2_d
        cc_bits = 8 if version <= 9 else 16
        # Byte mode indicator (4 bits) + char count bits + payload bits
        needed_bits = 4 + cc_bits + byte_len * 8
        if needed_bits <= total_data_cw * 8:
            return version
    raise ValueError(
        f"Data length {byte_len} bytes exceeds QR Version 10 capacity at EC level '{ec}'."
    )


def _encode_data_codewords(payload: bytes, version: int, ec: str) -> list[int]:
    _, g1_b, g1_d, g2_b, g2_d = _EC_TABLE[(version, ec)]
    total_data_cw = g1_b * g1_d + g2_b * g2_d
    max_bits = total_data_cw * 8

    bits: list[int] = []

    def push(val: int, count: int) -> None:
        for shift in range(count - 1, -1, -1):
            bits.append((val >> shift) & 1)

    # Mode: Byte (0100)
    push(0b0100, 4)
    cc_bits = 8 if version <= 9 else 16
    push(len(payload), cc_bits)
    for b in payload:
        push(b, 8)

    # Terminator (up to 4 zero bits)
    term_len = min(4, max_bits - len(bits))
    bits.extend([0] * term_len)

    # Pad to byte boundary
    while len(bits) % 8 != 0:
        bits.append(0)

    codewords: list[int] = []
    for i in range(0, len(bits), 8):
        byte_val = 0
        for bit in bits[i : i + 8]:
            byte_val = (byte_val << 1) | bit
        codewords.append(byte_val)

    pad_bytes = (0xEC, 0x11)
    pad_idx = 0
    while len(codewords) < total_data_cw:
        codewords.append(pad_bytes[pad_idx % 2])
        pad_idx += 1

    return codewords


def _interleave_blocks(data_cw: list[int], version: int, ec: str) -> list[int]:
    ec_per_block, g1_b, g1_d, g2_b, g2_d = _EC_TABLE[(version, ec)]
    data_blocks: list[list[int]] = []
    ec_blocks: list[list[int]] = []

    offset = 0
    for _ in range(g1_b):
        blk = data_cw[offset : offset + g1_d]
        offset += g1_d
        data_blocks.append(blk)
        ec_blocks.append(_rs_compute_ec(blk, ec_per_block))
    for _ in range(g2_b):
        blk = data_cw[offset : offset + g2_d]
        offset += g2_d
        data_blocks.append(blk)
        ec_blocks.append(_rs_compute_ec(blk, ec_per_block))

    interleaved: list[int] = []
    max_data_len = max(g1_d, g2_d)
    for col in range(max_data_len):
        for blk in data_blocks:
            if col < len(blk):
                interleaved.append(blk[col])

    for col in range(ec_per_block):
        for ec_blk in ec_blocks:
            interleaved.append(ec_blk[col])

    return interleaved


def _build_base_matrix(version: int) -> tuple[list[list[bool]], list[list[bool]]]:
    dim = 17 + 4 * version
    modules: list[list[bool]] = [[False] * dim for _ in range(dim)]
    is_function: list[list[bool]] = [[False] * dim for _ in range(dim)]

    def set_fn(r: int, c: int, val: bool) -> None:
        if 0 <= r < dim and 0 <= c < dim:
            modules[r][c] = val
            is_function[r][c] = True

    def place_finder(top_r: int, left_c: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top_r + dr, left_c + dc
                if not (0 <= r < dim and 0 <= c < dim):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_fn(r, c, False)
                elif dr in (0, 6) or dc in (0, 6):
                    set_fn(r, c, True)
                elif 2 <= dr <= 4 and 2 <= dc <= 4:
                    set_fn(r, c, True)
                else:
                    set_fn(r, c, False)

    # Three 7x7 finder patterns + separators
    place_finder(0, 0)
    place_finder(0, dim - 7)
    place_finder(dim - 7, 0)

    # Timing patterns (row 6 and col 6)
    for i in range(8, dim - 8):
        bit = (i % 2) == 0
        set_fn(6, i, bit)
        set_fn(i, 6, bit)

    # Alignment patterns (V2..V10)
    centers = _ALIGNMENT_CENTERS[version]
    for cr in centers:
        for cc in centers:
            if (cr <= 8 and cc <= 8) or (cr <= 8 and cc >= dim - 8) or (cr >= dim - 8 and cc <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = max(abs(dr), abs(dc)) != 1
                    set_fn(cr + dr, cc + dc, val)

    # Dark module at (4*V + 9, 8)
    set_fn(4 * version + 9, 8, True)

    # Reserve format info modules
    for i in range(9):
        if i != 6:
            is_function[8][i] = True
            is_function[i][8] = True
    for i in range(dim - 8, dim):
        is_function[8][i] = True
    for i in range(dim - 7, dim):
        is_function[i][8] = True

    # Version info (V7..V10): 18-bit Golay BCH
    if version >= 7:
        rem = version << 12
        gen = 0x1F25
        for shift in range(5, -1, -1):
            if rem & (1 << (shift + 12)):
                rem ^= gen << shift
        ver_bits = (version << 12) | rem
        for i in range(18):
            bit = bool((ver_bits >> i) & 1)
            r_bl = dim - 11 + (i % 3)
            c_bl = i // 3
            set_fn(r_bl, c_bl, bit)
            set_fn(c_bl, r_bl, bit)

    return modules, is_function


def _place_codewords(
    modules: list[list[bool]],
    is_function: list[list[bool]],
    codewords: list[int],
    remainder_bits: int,
) -> None:
    dim = len(modules)
    bitstream: list[bool] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bitstream.append(bool((cw >> shift) & 1))
    bitstream.extend([False] * remainder_bits)

    bit_idx = 0
    upward = True
    col = dim - 1
    while col > 0:
        if col == 6:
            col -= 1
        row_range = range(dim - 1, -1, -1) if upward else range(dim)
        for row in row_range:
            for dc in (0, -1):
                c = col + dc
                if not is_function[row][c]:
                    if bit_idx < len(bitstream):
                        modules[row][c] = bitstream[bit_idx]
                        bit_idx += 1
        upward = not upward
        col -= 2


def _mask_condition(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    if mask_id == 7:
        return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0
    raise ValueError(f"Invalid mask_id: {mask_id}")


def _write_format_info(modules: list[list[bool]], ec: str, mask_id: int) -> None:
    dim = len(modules)
    data = (_EC_FORMAT_BITS[ec] << 3) | mask_id
    rem = data << 10
    gen = 0x537
    for shift in range(4, -1, -1):
        if rem & (1 << (shift + 10)):
            rem ^= gen << shift
    fmt = ((data << 10) | rem) ^ 0x5412

    # Strip 1 (top-left) and Strip 2 (bottom-left + top-right)
    # Bit 14 (MSB) .. Bit 0 (LSB)
    coords_1 = [
        (8, 0),
        (8, 1),
        (8, 2),
        (8, 3),
        (8, 4),
        (8, 5),
        (8, 7),
        (8, 8),
        (7, 8),
        (5, 8),
        (4, 8),
        (3, 8),
        (2, 8),
        (1, 8),
        (0, 8),
    ]
    coords_2 = [
        (dim - 1, 8),
        (dim - 2, 8),
        (dim - 3, 8),
        (dim - 4, 8),
        (dim - 5, 8),
        (dim - 6, 8),
        (dim - 7, 8),
        (8, dim - 8),
        (8, dim - 7),
        (8, dim - 6),
        (8, dim - 5),
        (8, dim - 4),
        (8, dim - 3),
        (8, dim - 2),
        (8, dim - 1),
    ]
    for idx in range(15):
        bit = bool((fmt >> (14 - idx)) & 1)
        r1, c1 = coords_1[idx]
        r2, c2 = coords_2[idx]
        modules[r1][c1] = bit
        modules[r2][c2] = bit


def _evaluate_penalty(modules: list[list[bool]]) -> int:
    dim = len(modules)
    penalty = 0

    # N1: 5+ consecutive same-color modules in rows and columns
    for r in range(dim):
        run_val = modules[r][0]
        run_len = 1
        for c in range(1, dim):
            if modules[r][c] == run_val:
                run_len += 1
            else:
                if run_len >= 5:
                    penalty += 3 + (run_len - 5)
                run_val = modules[r][c]
                run_len = 1
        if run_len >= 5:
            penalty += 3 + (run_len - 5)

    for c in range(dim):
        run_val = modules[0][c]
        run_len = 1
        for r in range(1, dim):
            if modules[r][c] == run_val:
                run_len += 1
            else:
                if run_len >= 5:
                    penalty += 3 + (run_len - 5)
                run_val = modules[r][c]
                run_len = 1
        if run_len >= 5:
            penalty += 3 + (run_len - 5)

    # N2: 2x2 blocks of identical color
    for r in range(dim - 1):
        for c in range(dim - 1):
            v = modules[r][c]
            if modules[r][c + 1] == v and modules[r + 1][c] == v and modules[r + 1][c + 1] == v:
                penalty += 3

    # N3: finder-like 1:1:3:1:1 with 4 light modules on either side
    p1 = (True, False, True, True, True, False, True, False, False, False, False)
    p2 = (False, False, False, False, True, False, True, True, True, False, True)
    for r in range(dim):
        row = modules[r]
        for c in range(dim - 10):
            seg = tuple(row[c : c + 11])
            if seg == p1 or seg == p2:
                penalty += 40
    for c in range(dim):
        col = [modules[r][c] for r in range(dim)]
        for r in range(dim - 10):
            seg = tuple(col[r : r + 11])
            if seg == p1 or seg == p2:
                penalty += 40

    # N4: dark module ratio deviation from 50%
    dark = sum(1 for row in modules for cell in row if cell)
    total = dim * dim
    pct = (dark * 100) / total
    prev_k = abs(int(pct // 5) * 5 - 50) // 5
    next_k = abs((int(pct // 5) * 5 + 5) - 50) // 5
    penalty += min(prev_k, next_k) * 10

    return penalty


def encode_qr_matrix(data: str, ec: str = "M") -> list[list[bool]]:
    """Encode a UTF-8 string into an ISO/IEC 18004 QR boolean matrix (True = dark module)."""
    ec_upper = ec.upper()
    if ec_upper not in _EC_FORMAT_BITS:
        raise ValueError(f"Unsupported EC level: {ec!r}. Expected one of L, M, Q, H.")

    payload = data.encode("utf-8")
    version = _select_version(len(payload), ec_upper)
    data_cw = _encode_data_codewords(payload, version, ec_upper)
    all_cw = _interleave_blocks(data_cw, version, ec_upper)

    base_modules, is_function = _build_base_matrix(version)
    _place_codewords(base_modules, is_function, all_cw, _REMAINDER_BITS[version])

    dim = len(base_modules)
    best_matrix: list[list[bool]] | None = None
    best_penalty = 1 << 60

    for mask_id in range(8):
        cand = [row[:] for row in base_modules]
        for r in range(dim):
            for c in range(dim):
                if not is_function[r][c] and _mask_condition(mask_id, r, c):
                    cand[r][c] = not cand[r][c]
        _write_format_info(cand, ec_upper, mask_id)
        score = _evaluate_penalty(cand)
        if score < best_penalty:
            best_penalty = score
            best_matrix = cand

    assert best_matrix is not None
    return best_matrix


def render_qr_svg(
    url: str,
    size_mm: float = 14.0,
    ec: str = "M",
    quiet_zone: int = 4,
    fg: str = "#0F172A",
    bg: str = "#FFFFFF",
    aria_label: str | None = None,
    css_class: str = "qr-svg",
) -> str:
    """Render a crisp, seam-free inline vector <svg> QR code for the given URL."""
    matrix = encode_qr_matrix(url, ec=ec)
    n = len(matrix)
    dim = n + 2 * quiet_zone

    # Merge contiguous horizontal dark runs per row into a single <path> to prevent hairline gaps.
    path_parts: list[str] = []
    for r, row in enumerate(matrix):
        y = r + quiet_zone
        c = 0
        while c < n:
            if row[c]:
                start_c = c
                while c < n and row[c]:
                    c += 1
                run_w = c - start_c
                x = start_c + quiet_zone
                path_parts.append(f"M{x} {y}h{run_w}v1h-{run_w}Z")
            else:
                c += 1

    label = aria_label if aria_label is not None else f"Código QR para {url}"
    escaped_url = html.escape(url, quote=True)
    escaped_label = html.escape(label, quote=True)
    escaped_class = html.escape(css_class, quote=True)
    escaped_fg = html.escape(fg, quote=True)
    escaped_bg = html.escape(bg, quote=True)
    path_d = "".join(path_parts)

    return (
        f'<svg class="{escaped_class}" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {dim} {dim}" width="{size_mm}mm" height="{size_mm}mm" '
        f'shape-rendering="crispEdges" role="img" aria-label="{escaped_label}" '
        f'data-qr-url="{escaped_url}">'
        f'<rect width="{dim}" height="{dim}" fill="{escaped_bg}"/>'
        f'<path fill="{escaped_fg}" d="{path_d}"/>'
        f"</svg>"
    )

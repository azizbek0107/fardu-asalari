"""Pure-Python ISO/IEC 18004 QR Code generator (Byte mode, ECC Level L, Versions 1-3)."""

# GF(256) lookup tables with primitive polynomial 0x11D
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_generator_poly(deg: int) -> list[int]:
    poly = [1]
    for i in range(deg):
        next_poly = [0] * (len(poly) + 1)
        factor = _EXP[i]
        for j, coef in enumerate(poly):
            next_poly[j] ^= coef
            next_poly[j + 1] ^= _gf_mul(coef, factor)
        poly = next_poly
    return poly


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator_poly(ec_count)
    res = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data) :]


# Version specs for ECC Level L: (version, size, data_codewords, ec_codewords, alignment_centers)
_VERSION_SPECS = [
    (1, 21, 19, 7, []),
    (2, 25, 34, 10, [6, 18]),
    (3, 29, 55, 15, [6, 22]),
]


def _select_version(byte_len: int) -> tuple[int, int, int, int, list[int]]:
    # Byte mode overhead: 4 bits mode + 8 bits length + 4 bits terminator = 2 bytes max
    for spec in _VERSION_SPECS:
        if byte_len + 2 <= spec[2]:
            return spec
    raise ValueError("QR payload too long for Versions 1-3 (max 53 bytes)")


def _build_codewords(payload: bytes, data_cw: int, ec_cw: int) -> list[int]:
    bits: list[int] = []

    def push_bits(val: int, length: int) -> None:
        for shift in range(length - 1, -1, -1):
            bits.append((val >> shift) & 1)

    # Mode: Byte (0100), Character count (8 bits for V1-V9)
    push_bits(0b0100, 4)
    push_bits(len(payload), 8)
    for b in payload:
        push_bits(b, 8)

    max_bits = data_cw * 8
    term_len = min(4, max_bits - len(bits))
    push_bits(0, term_len)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_bytes = [sum((bits[i + k] << (7 - k)) for k in range(8)) for i in range(0, len(bits), 8)]

    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(data_bytes) < data_cw:
        data_bytes.append(pad_bytes[idx % 2])
        idx += 1

    ec_bytes = _rs_encode(data_bytes, ec_cw)
    return data_bytes + ec_bytes


def _place_finder(grid: list[list[int]], reserved: list[list[bool]], r0: int, c0: int) -> None:
    size = len(grid)
    for dr in range(-1, 8):
        for dc in range(-1, 8):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < size and 0 <= c < size:
                reserved[r][c] = True
                if dr in (-1, 7) or dc in (-1, 7):
                    grid[r][c] = 0
                elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    grid[r][c] = 1
                else:
                    grid[r][c] = 0


def _place_alignment(grid: list[list[int]], reserved: list[list[bool]], cr: int, cc: int) -> None:
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            r, c = cr + dr, cc + dc
            reserved[r][c] = True
            if abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0):
                grid[r][c] = 1
            else:
                grid[r][c] = 0


def _format_bits(mask_id: int) -> int:
    # ECC Level L = 01
    data = (0b01 << 3) | mask_id
    rem = data << 10
    poly = 0b10100110111
    for shift in range(4, -1, -1):
        if rem & (1 << (shift + 10)):
            rem ^= poly << shift
    return ((data << 10) | rem) ^ 0b101010000010010


def _apply_format_info(grid: list[list[int]], mask_id: int) -> None:
    size = len(grid)
    fmt = _format_bits(mask_id)
    bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]

    # Top-left horizontal & vertical
    coords_a = [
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
    # Top-right & bottom-left
    coords_b = [
        (size - 1, 8),
        (size - 2, 8),
        (size - 3, 8),
        (size - 4, 8),
        (size - 5, 8),
        (size - 6, 8),
        (size - 7, 8),
        (8, size - 8),
        (8, size - 7),
        (8, size - 6),
        (8, size - 5),
        (8, size - 4),
        (8, size - 3),
        (8, size - 2),
        (8, size - 1),
    ]
    for i in range(15):
        r1, c1 = coords_a[i]
        r2, c2 = coords_b[i]
        grid[r1][c1] = bits[i]
        grid[r2][c2] = bits[i]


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
        return (r // 2 + c // 3) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _penalty_score(grid: list[list[int]]) -> int:
    size = len(grid)
    score = 0
    # Rule 1: 5+ same color in a row/col
    for r in range(size):
        run = 1
        for c in range(1, size):
            if grid[r][c] == grid[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(size):
        run = 1
        for r in range(1, size):
            if grid[r][c] == grid[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # Rule 2: 2x2 blocks
    for r in range(size - 1):
        for c in range(size - 1):
            v = grid[r][c]
            if v == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1]:
                score += 3
    return score


def generate_qr_matrix(text: str) -> list[list[int]]:
    """Return a 2D QR code matrix (1=dark, 0=light) for `text`."""
    payload = text.encode("utf-8")
    version, size, data_cw, ec_cw, align_centers = _select_version(len(payload))
    codewords = _build_codewords(payload, data_cw, ec_cw)
    all_bits = [(cw >> shift) & 1 for cw in codewords for shift in range(7, -1, -1)]

    base = [[0] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    # Finder patterns
    _place_finder(base, reserved, 0, 0)
    _place_finder(base, reserved, 0, size - 7)
    _place_finder(base, reserved, size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        bit = 1 if i % 2 == 0 else 0
        base[6][i] = bit
        base[i][6] = bit
        reserved[6][i] = True
        reserved[i][6] = True

    # Alignment patterns
    for r in align_centers:
        for c in align_centers:
            if not reserved[r][c]:
                _place_alignment(base, reserved, r, c)

    # Dark module
    base[4 * version + 9][8] = 1
    reserved[4 * version + 9][8] = True

    # Reserve format info cells
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(size - 8, size):
        reserved[8][i] = True
        reserved[i][8] = True

    # Place data bits in zigzag order
    bit_idx = 0
    col = size - 1
    going_up = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if going_up else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    if bit_idx < len(all_bits):
                        base[r][c] = all_bits[bit_idx]
                        bit_idx += 1
                    else:
                        base[r][c] = 0
        going_up = not going_up
        col -= 2

    # Evaluate all 8 masks and pick the lowest penalty
    best_grid = None
    best_score = 10**9
    for mask_id in range(8):
        cand = [row[:] for row in base]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and _mask_condition(mask_id, r, c):
                    cand[r][c] ^= 1
        _apply_format_info(cand, mask_id)
        score = _penalty_score(cand)
        if score < best_score:
            best_score = score
            best_grid = cand

    return best_grid  # type: ignore[return-value]


def generate_qr_svg(text: str, module_px: int = 8, margin: int = 2) -> str:
    """Return an SVG string for the QR code of `text`."""
    matrix = generate_qr_matrix(text)
    n = len(matrix)
    total = (n + margin * 2) * module_px
    rects = []
    for r, row in enumerate(matrix):
        for c, val in enumerate(row):
            if val:
                x = (c + margin) * module_px
                y = (r + margin) * module_px
                rects.append(
                    f'<rect x="{x}" y="{y}" width="{module_px}" height="{module_px}" fill="#0f172a"/>'
                )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{total}" height="{total}" shape-rendering="crispEdges">'
        f'<rect width="100%" height="100%" fill="#ffffff"/>'
        f"{''.join(rects)}</svg>"
    )

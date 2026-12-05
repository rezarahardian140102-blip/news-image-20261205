"""A deterministic, dependency-free newspaper rendered with an original bitmap font."""
import os
import struct
import zlib

WIDTH = HEIGHT = 1024
PAPER = (245, 241, 231)
INK = (24, 35, 44)
RED = (171, 53, 45)
BLUE = (82, 109, 125)
RULE = (201, 199, 189)
PIXELS = bytearray(bytes(PAPER) * (WIDTH * HEIGHT))

# Original 5-by-7 glyphs. Each integer describes one row of five bits.
# Blank side columns are removed for proportional spacing; rows stay seven high.
GLYPH_ROWS = (
    ('A', (14,17,17,31,17,17,17)),
    ('B', (30,17,17,30,17,17,30)),
    ('C', (14,17,16,16,16,17,14)),
    ('D', (30,17,17,17,17,17,30)),
    ('E', (31,16,16,30,16,16,31)),
    ('F', (31,16,16,30,16,16,16)),
    ('G', (14,17,16,23,17,17,15)),
    ('H', (17,17,17,31,17,17,17)),
    ('I', (7,2,2,2,2,2,7)),
    ('J', (7,1,1,1,17,17,14)),
    ('K', (17,18,20,24,20,18,17)),
    ('L', (16,16,16,16,16,16,31)),
    ('M', (17,27,21,21,17,17,17)),
    ('N', (17,25,25,21,19,19,17)),
    ('O', (14,17,17,17,17,17,14)),
    ('P', (30,17,17,30,16,16,16)),
    ('Q', (14,17,17,17,21,18,13)),
    ('R', (30,17,17,30,20,18,17)),
    ('S', (15,16,16,14,1,1,30)),
    ('T', (31,4,4,4,4,4,4)),
    ('U', (17,17,17,17,17,17,14)),
    ('V', (17,17,17,17,17,10,4)),
    ('W', (17,17,17,21,21,21,10)),
    ('X', (17,17,10,4,10,17,17)),
    ('Y', (17,17,10,4,4,4,4)),
    ('Z', (31,1,2,4,8,16,31)),
    ('a', (0,0,6,1,7,9,7)),
    ('b', (8,8,14,9,9,9,14)),
    ('c', (0,0,7,8,8,8,7)),
    ('d', (1,1,7,9,9,9,7)),
    ('e', (0,0,6,9,15,8,7)),
    ('f', (3,4,14,4,4,4,4)),
    ('g', (0,7,9,9,7,1,6)),
    ('h', (8,8,14,9,9,9,9)),
    ('i', (1,0,1,1,1,1,1)),
    ('j', (1,0,1,1,1,5,2)),
    ('k', (8,8,9,10,12,10,9)),
    ('l', (1,1,1,1,1,1,1)),
    ('m', (0,0,26,21,21,21,21)),
    ('n', (0,0,14,9,9,9,9)),
    ('o', (0,0,6,9,9,9,6)),
    ('p', (0,14,9,9,14,8,8)),
    ('q', (0,7,9,9,7,1,1)),
    ('r', (0,0,3,4,4,4,4)),
    ('s', (0,0,7,8,6,1,14)),
    ('t', (2,2,7,2,2,2,1)),
    ('u', (0,0,9,9,9,9,7)),
    ('v', (0,0,5,5,5,5,2)),
    ('w', (0,0,17,17,21,21,10)),
    ('x', (0,0,5,5,2,5,5)),
    ('y', (0,5,5,5,3,1,6)),
    ('z', (0,0,15,1,2,4,15)),
    ('0', (14,17,19,21,25,17,14)),
    ('1', (2,6,2,2,2,2,7)),
    ('2', (14,17,1,2,4,8,31)),
    ('3', (30,1,1,14,1,1,30)),
    ('4', (2,6,10,18,31,2,2)),
    ('5', (31,16,16,30,1,1,30)),
    ('6', (14,16,16,30,17,17,14)),
    ('7', (31,1,2,4,8,8,8)),
    ('8', (14,17,17,14,17,17,14)),
    ('9', (14,17,17,15,1,1,14)),
    (' ', (0,0,0,0,0,0,0)),
    ('.', (0,0,0,0,0,0,1)),
    (',', (0,0,0,0,0,1,2)),
    (';', (0,1,0,0,0,1,2)),
    (':', (0,1,0,0,1,0,0)),
    ("'", (1,1,2,0,0,0,0)),
    ('-', (0,0,0,7,0,0,0)),
    ('+', (0,0,2,7,2,0,0)),
    ('/', (1,1,2,4,8,16,16)),
    ('%', (17,2,4,4,8,16,17)),
    ('$', (4,15,20,14,5,30,4)),
    ('(', (1,2,4,4,4,2,1)),
    (')', (4,2,1,1,1,2,4)),
    ('&', (12,18,20,8,21,18,13)),
    ('!', (1,1,1,1,1,0,1)),
    ('?', (14,17,1,2,4,0,4)),
)
FONT = {}
for character, rows in GLYPH_ROWS:
    occupied = 0
    for row in rows:
        occupied |= row
    shift = 0
    if occupied:
        while not (occupied & (1 << shift)):
            shift += 1
        glyph_width = occupied.bit_length() - shift
    else:
        glyph_width = 3
    FONT[character] = (tuple(row >> shift for row in rows), glyph_width)


def fill_rect(x, y, w, h, colour):
    """Fill a clipped rectangle without allowing negative buffer indexing."""
    left, top = max(0, x), max(0, y)
    right, bottom = min(WIDTH, x + w), min(HEIGHT, y + h)
    if right <= left or bottom <= top:
        return
    stripe = bytes(colour) * (right - left)
    for yy in range(top, bottom):
        start = (yy * WIDTH + left) * 3
        PIXELS[start:start + len(stripe)] = stripe


def text_width(text, scale):
    return max(0, sum((FONT.get(ch, FONT['?'])[1] + 1) * scale
                      for ch in text) - scale)


def fit_line(text, max_width_px, scale):
    """Gracefully clip even a single word wider than its containing box."""
    result = ''
    for ch in text:
        if text_width(result + ch, scale) > max_width_px:
            break
        result += ch
    return result


def draw_text(text, x, y, scale, colour, max_width_px=None):
    available = WIDTH - x if max_width_px is None else min(max_width_px, WIDTH - x)
    text = fit_line(text, available, scale)
    for ch in text:
        rows, width = FONT.get(ch, FONT['?'])
        for yy, bits in enumerate(rows):
            for xx in range(width):
                if bits & (1 << (width - 1 - xx)):
                    fill_rect(x + xx * scale, y + yy * scale, scale, scale, colour)
        x += (width + 1) * scale


def word_wrap(text, max_width_px, scale):
    lines = []
    line = ''
    for word in text.split():
        candidate = line + ' ' + word if line else word
        if text_width(candidate, scale) <= max_width_px:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = fit_line(word, max_width_px, scale)
    if line:
        lines.append(line)
    return lines


LEAD = 'A small plane flies over Havana dropping leaflets calling for freedom; Cuba denounces a flagrant violation of its airspace and a military jet scrambles low over the capital.'
STORIES = (
    ('SAROV BLAST', "A fire at Russia's main nuclear research centre in Sarov kills five; officials say there is no radiation risk."),
    ('GAMBIA VOTES', 'Gambians vote today as President Adama Barrow seeks a contested third term; 1.15 million registered voters cast marbles into drums.'),
    ('CHESS GAME 9', 'Gukesh and Sindarov draw game 9 in 41 moves at the World Chess Championship; Sindarov holds a two-point lead.'),
    ('BOLTON SENTENCED', 'Former Trump adviser John Bolton is sentenced to six months in prison.'),
    ('TRUMP DEFENDS HUANG', 'Trump defends Nvidia chief Jensen Huang a day after his Senate grilling on chips reaching China.'),
    ('RBI RATE HIKE', "India's central bank raises its repo rate by 50 basis points to 6 percent to tame inflation."),
    ('BITCOIN SLIDE', 'Bitcoin keeps sliding on mounting encryption-security concerns.'),
    ('VANCE ON IRAN', 'US Vice President Vance meets Qatari and Emirati officials to coordinate outreach on Iran.'),
)
BRIEFS = (
    'Grenade attack injures three soldiers in Lebanon amid Hezbollah protests.',
    "US Supreme Court will not stop the Fort Hood attacker's execution.",
    'Kim Jong Un concludes his first state visit to China.',
    'UN appeals for $2.8 billion to tackle famine risk in the Horn of Africa.',
    'Heavy winter rains flood displacement camps in Gaza.',
    'Syria says it will not pay Assad-era debts to Russia and Iran.',
    'FBI arrests Indian gangster Major Singh in California.',
    'Botswana-born cheetah gives birth to four cubs at Kuno in India; total now 66.',
)


def render():
    fill_rect(28, 28, 7, 77, RED)
    draw_text('THE WORLD', 48, 28, 11, INK, 948)
    draw_text('SATURDAY 5 DECEMBER 2026', 28, 125, 2, BLUE, 610)
    tagline = 'The world in one image'
    draw_text(tagline, 996 - text_width(tagline, 2), 125, 2, INK)
    fill_rect(28, 151, 968, 3, INK)

    draw_text('LEAD STORY / CUBA', 28, 168, 2, RED)
    draw_text('CUBA AIRSPACE ROW', 28, 194, 7, INK, 968)
    for i, line in enumerate(word_wrap(LEAD, 968, 3)[:3]):
        draw_text(line, 28, 259 + i * 27, 3, INK, 968)
    fill_rect(28, 342, 968, 2, INK)

    # Reading order: left to right, then down. All cards use identical metrics.
    for index, (headline, summary) in enumerate(STORIES):
        x = 28 + (index % 2) * 496
        y = 354 + (index // 2) * 112
        fill_rect(x, y, 472, 1, RULE)
        fill_rect(x, y + 11, 3, 21, RED)
        draw_text(headline, x + 13, y + 11, 3, INK, 459)
        for j, line in enumerate(word_wrap(summary, 459, 2)[:3]):
            draw_text(line, x + 13, y + 42 + j * 18, 2, INK, 459)
    fill_rect(511, 354, 1, 436, RULE)

    fill_rect(28, 805, 968, 3, INK)
    draw_text('ALSO IN THE NEWS', 28, 820, 2, RED)
    for i, brief in enumerate(BRIEFS):
        y = 850 + i * 19
        fill_rect(28, y + 5, 4, 4, BLUE)
        draw_text(brief, 42, y, 2, INK, 954)


def chunk(kind, payload):
    return (struct.pack('>I', len(payload)) + kind + payload
            + struct.pack('>I', zlib.crc32(kind + payload) & 0xffffffff))


def png_bytes():
    scanlines = bytearray()
    for y in range(HEIGHT):
        scanlines.append(0)
        start = y * WIDTH * 3
        scanlines.extend(PIXELS[start:start + WIDTH * 3])
    ihdr = struct.pack('>IIBBBBB', WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(scanlines, 9)) + chunk(b'IEND', b''))


def main():
    render()
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, 'entry.png')
    with open(output_file, 'wb') as handle:
        handle.write(png_bytes())
    try:
        os.chmod(output_file, 0o644)
    except OSError:
        pass


if __name__ == '__main__':
    main()

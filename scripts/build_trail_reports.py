"""Render the illustrated, three-page season reports from the online catalogue."""

import argparse
from collections import defaultdict
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
W, H = A4
MARGIN = 34
NAVY = HexColor('#182336')
PAPER = HexColor('#FAF6ED')
RUST = HexColor('#8A402E')
MUTED = HexColor('#62574F')
LINE = HexColor('#D6C4AA')

# Full-page background, pale text, accent and border for each season.
PALETTES = {
    '2022-launch': ('#493129', '#FFEFDC', '#F7CB96', '#B98A64'),
    '2022-autumn': ('#462538', '#FFF0DF', '#FFBF89', '#B77876'),
    '2022-winter': ('#194D55', '#EAFBFB', '#B9ECE8', '#83B7B8'),
    '2023-spring': ('#2E593E', '#F1FAE0', '#D4EA9E', '#9AB580'),
    '2023-summer': ('#1B577A', '#F1FBFF', '#FFE0A2', '#85B8CC'),
    '2023-autumn': ('#452455', '#FBF0FF', '#FFBF86', '#B880A6'),
    '2023-winter': ('#643743', '#FDF2ED', '#F5D2B5', '#C4959B'),
    '2023-special': ('#283253', '#F4F2FF', '#C6CEFF', '#8F9DCF'),
    '2024-spring': ('#465B29', '#F7F9E5', '#E9EB9B', '#ACB885'),
    '2024-summer': ('#155A58', '#EEFCF7', '#F8DE92', '#82B8AC'),
    '2024-autumn': ('#572D24', '#FFF0DF', '#FFBD79', '#C78063'),
    '2024-winter': ('#2E456C', '#F0F6FF', '#C4D9FC', '#8BA7D4'),
    '2025-spring': ('#503C69', '#FBF5FF', '#E9D49E', '#B496C8'),
    '2025-summer': ('#763D27', '#FFF3E6', '#FFD593', '#D39672'),
    '2025-autumn': ('#552638', '#FFF1E9', '#FFC692', '#C18491'),
    '2025-winter': ('#163C55', '#EFF8FC', '#BDDEED', '#7FA8BB'),
    '2026-finale': ('#273B3E', '#EDF7F1', '#C3E2CF', '#81ACA5'),
}

FONT_FILES = {
    'Display': ('georgia.ttf', 'Times-Roman'),
    'DisplayBold': ('georgiab.ttf', 'Times-Bold'),
    'Body': ('segoeui.ttf', 'Helvetica'),
    'Label': ('segoeuib.ttf', 'Helvetica-Bold'),
}


def load_fonts(directory=Path('C:/Windows/Fonts')):
    for alias, (filename, fallback) in FONT_FILES.items():
        font = directory / filename
        if font.is_file():
            pdfmetrics.registerFont(TTFont(alias, str(font)))
        else:
            pdfmetrics.registerFont(pdfmetrics.Font(alias, fallback, 'WinAnsiEncoding'))


def label(pdf, value, x, y, colour, size=8, spacing=1.5, align='left'):
    width = pdfmetrics.stringWidth(value, 'Label', size) + spacing * (len(value) - 1)
    x -= width / 2 if align == 'center' else width if align == 'right' else 0
    text = pdf.beginText(x, y)
    text.setFont('Label', size)
    text.setFillColor(colour)
    text.setCharSpace(spacing)
    text.textOut(value)
    text.setCharSpace(0)
    pdf.drawText(text)


def rule(pdf, x1, y1, x2, y2, colour=LINE, width=0.55):
    pdf.setStrokeColor(colour)
    pdf.setLineWidth(width)
    pdf.line(x1, y1, x2, y2)


def secret_badge(pdf, x, y, fill, ink, align='left'):
    text, size, spacing, pad = 'SECRET TRAIL', 8, 0.65, 6
    width = pdfmetrics.stringWidth(text, 'Label', size) + spacing * (len(text) - 1) + 2 * pad
    if align == 'right':
        x -= width
    pdf.setFillColor(fill)
    pdf.roundRect(x, y - 3, width, 12.5, 2.5, fill=1, stroke=0)
    label(pdf, text, x + pad, y, ink, size=size, spacing=spacing)


def background(pdf, colour):
    pdf.setFillColor(colour)
    pdf.rect(0, 0, W, H, fill=1, stroke=0)


def art(pdf, source, x, y, width, height, cover=False):
    with Image.open(source) as image:
        if cover:
            compressed = BytesIO()
            image.convert('RGB').save(compressed, format='JPEG', quality=96, subsampling=0, optimize=True)
            compressed.seek(0)
            reader = ImageReader(compressed)
        else:
            reader = ImageReader(image)
        pdf.drawImage(reader, x, y, width, height, preserveAspectRatio=True, anchor='c', mask='auto')


def fitted_size(text, font, size, width):
    return min(size, size * width / pdfmetrics.stringWidth(text, font, size))


def draw_cover(pdf, season_id, entries):
    fill, ink, accent, border = map(HexColor, PALETTES[season_id])
    title, year = entries[0]['seasonTitle'], entries[0]['year']
    background(pdf, fill)
    pdf.setStrokeColor(border)
    pdf.setLineWidth(0.55)
    pdf.rect(20, 20, W - 40, H - 40, fill=0, stroke=1)
    mid = W / 2
    label(pdf, 'PHANTOM PEAK EXPLORERS’ CLUB', mid, 781, accent, size=8.7, spacing=2.25, align='center')
    label(pdf, 'TRAIL REPORTS', mid, 749, accent, size=10.5, spacing=2.45, align='center')
    rule(pdf, mid - 115, 752, mid - 72, 752, border)
    rule(pdf, mid + 72, 752, mid + 115, 752, border)
    pdf.setFillColor(ink)
    pdf.setFont('Display', fitted_size(title, 'Display', 64, W - 92))
    pdf.drawCentredString(mid, 683, title)
    label(pdf, f'{year}  /  CANADA WATER', mid, 655, accent, size=9.2, spacing=2.45, align='center')

    x, y, width = 38, 292, W - 76
    height = width * 2 / 3
    pdf.setStrokeColor(border)
    pdf.rect(x - 1.5, y - 1.5, width + 3, height + 3, fill=0, stroke=1)
    art(pdf, ROOT / 'assets/season-art' / f'{season_id}.webp', x, y, width, height, cover=True)

    pdf.setFont('DisplayBold', 21)
    pdf.setFillColor(ink)
    pdf.drawString(x, 253, f'{len(entries)} Trails:')
    rule(pdf, x, 238, W - x, 238, border)
    rows = (len(entries) + 1) // 2
    col_width = width / 2
    rule(pdf, mid, 225, mid, 222 - rows * 25, border)
    for i, entry in enumerate(entries):
        col, row = divmod(i, rows)
        col_x = x + col * col_width + (15 if col else 0)
        row_y = 219 - row * 25
        label(pdf, f'{entry["number"]:02d}', col_x, row_y + 1, accent, size=8.2, spacing=0.7)
        pdf.setFont('Body', fitted_size(entry['title'], 'Body', 12.5, col_width - 44))
        pdf.setFillColor(ink)
        pdf.drawString(col_x + 24, row_y, entry['title'])
        if entry.get('secret'):
            secret_badge(pdf, col_x + 24, row_y - 16, accent, fill)
    pdf.showPage()


def wrap_recap(text, size, width, inset, inset_lines):
    lines = []
    line = ''
    for word in text.split():
        candidate = f'{line} {word}' if line else word
        available = width - inset if len(lines) < inset_lines else width
        if line and pdfmetrics.stringWidth(candidate, 'Body', size) > available:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def measure_entry(entry, width, card_w, size, leading, flow, wide, compact=False):
    title_size = 19 if wide else 13.5 if compact else 15
    title_top, body_gap = (12, 16) if compact else (20, 27)
    title = Paragraph(escape(entry['title']), ParagraphStyle(
        'trail heading', fontName='DisplayBold', fontSize=title_size,
        leading=title_size + 3.2, textColor=NAVY))
    _, title_h = title.wrap(width, H)
    card_h = round(card_w * 107 / 66)
    inset = card_w + (16 if wide else 11)
    if flow:
        inset_lines = (card_h + 6) // leading + 1
        lines = wrap_recap(entry['searchText'], size, width, inset, inset_lines)
        body = (lines, inset_lines)
        recap_h = len(lines) * leading
    else:
        body = Paragraph(escape(entry['searchText']), ParagraphStyle(
            'trail recap', fontName='Body', fontSize=size, leading=leading, textColor=NAVY))
        _, recap_h = body.wrap(width - inset, H)
    height = body_gap + title_h + max(recap_h, card_h) + 7
    return title, title_h, card_h, inset, body, title_top, body_gap, height


def plan_page(entries, wide):
    columns = 1 if wide else 2
    gutter = 24
    width = (W - 2 * MARGIN - (columns - 1) * gutter) / columns
    rows = (len(entries) + columns - 1) // columns
    available = 669
    card_w = 96 if wide else 66
    size, leading = (12, 16) if wide else (9.6, 12.1)

    for flow in (False, True):
        blocks = [measure_entry(item, width, card_w, size, leading, flow, wide) for item in entries]
        heights = [max(block[-1] for block in blocks[i:i+columns]) for i in range(0, len(entries), columns)]
        if max(heights) <= available / rows:
            heights = [available / rows] * rows
        elif sum(heights) <= available:
            spare = (available - sum(heights)) / rows
            heights = [height + spare for height in heights]
        else:
            continue
        break
    else:
        return None

    top = 725
    cells = []
    for row, height in enumerate(heights):
        for col in range(columns):
            index = row * columns + col
            if index < len(entries):
                x = MARGIN + col * (width + gutter)
                cells.append((x, top, width, height, blocks[index]))
        top -= height
    return cells, card_w, size, leading, flow, columns, False


def plan_dense_season(entries):
    """Fit long recaps in two pages by balancing four sequential columns."""
    gutter = 24
    width = (W - 2 * MARGIN - gutter) / 2
    available = 669
    for card_w, size, leading in [(66, 9.6, 12.1), (56, 9.6, 12.1), (53, 9.4, 11.5), (49, 9.2, 11.1), (44, 8.8, 10.4)]:
        blocks = [measure_entry(entry, width, card_w, size, leading, True, False, compact=True)
                  for entry in entries]
        boundaries = []
        for left_end, first_page_end, right_end in combinations(range(1, len(entries)), 3):
            ends = (0, left_end, first_page_end, right_end, len(entries))
            spans = list(zip(ends, ends[1:]))
            if any(end - start < 2 for start, end in spans):
                continue
            heights = [sum(block[-1] for block in blocks[start:end]) for start, end in spans]
            if max(heights) <= available:
                boundaries.append((max(heights), max(heights) - min(heights), spans))
        if boundaries:
            _, _, spans = min(boundaries)
            break
    else:
        raise ValueError(f'Recaps exceed two pages: {entries[0]["seasonTitle"]} {entries[0]["year"]}')

    pages = []
    for left, right in (spans[:2], spans[2:]):
        cells = []
        for col, (start, end) in enumerate((left, right)):
            x = MARGIN + col * (width + gutter)
            top = 725
            column = blocks[start:end]
            slack = min(12, (available - sum(block[-1] for block in column)) / len(column))
            for block in column:
                height = block[-1] + slack
                cells.append((x, top, width, height, block))
                top -= height
        pages.append((entries[left[0]:right[1]], (cells, card_w, size, leading, True, 2, True)))
    return pages


def draw_entry(pdf, entry, cell, card_w, size, leading, flow):
    x, top, width, _, block = cell
    title, title_h, card_h, inset, body, title_top, body_gap, _ = block
    note = f'{entry["number"]:02d}  /  {entry["mainCharacter"]}'
    note_y = top - (8 if title_top == 12 else 11)
    label(pdf, note.upper(), x, note_y, RUST, size=8.2, spacing=0.78)
    if entry.get('secret'):
        secret_badge(pdf, x + width, note_y, RUST, PAPER, align='right')
    title.drawOn(pdf, x, top - title_top - title_h)
    body_top = top - body_gap - title_h
    card_path = entry['image'] or 'assets/trail-card-pending.png'
    art(pdf, ROOT / card_path, x, body_top - card_h, card_w, card_h)
    if flow:
        lines, inset_lines = body
        pdf.setFont('Body', size)
        pdf.setFillColor(NAVY)
        for i, line in enumerate(lines):
            pdf.drawString(x + (inset if i < inset_lines else 0), body_top - size - i * leading, line)
    else:
        body.drawOn(pdf, x + inset, body_top - body.height)


def draw_recaps(pdf, entries, page, plan):
    cells, card_w, size, leading, flow, columns, stacked = plan
    background(pdf, PAPER)
    label(pdf, 'PHANTOM PEAK EXPLORERS’ CLUB', MARGIN, 800, RUST, size=8.2, spacing=1.65)
    header = f'{entries[0]["seasonTitle"]} {entries[0]["year"]}'
    pdf.setFillColor(NAVY)
    pdf.setFont('Display', fitted_size(header, 'Display', 36, W - 2 * MARGIN - 106))
    pdf.drawString(MARGIN, 756, header)
    range_label = f'TRAILS {entries[0]["number"]:02d}-{entries[-1]["number"]:02d}'
    label(pdf, range_label, W - MARGIN, 760, RUST, size=9, spacing=1.1, align='right')
    rule(pdf, MARGIN, 741, W - MARGIN, 741, RUST, 0.9)
    for index, (entry, cell) in enumerate(zip(entries, cells)):
        x, top, width, height, _ = cell
        draw_entry(pdf, entry, cell, card_w, size, leading, flow)
        if stacked:
            following = index + 1 < len(cells) and cells[index + 1][0] == x
        else:
            following = index // columns < (len(entries) - 1) // columns
        if following:
            rule(pdf, x, top - height + 5, x + width, top - height + 5)
    rule(pdf, MARGIN, 52, W - MARGIN, 52, RUST, 0.75)
    label(pdf, 'CANADA WATER  /  TRAIL RECAPS', MARGIN, 30, MUTED, size=7.7, spacing=1.2)
    label(pdf, f'{page:02d} / 03', W - MARGIN, 30, RUST, size=8.4, spacing=0.9, align='right')
    pdf.showPage()


def plan_season(entries):
    split = (len(entries) + 1) // 2
    halves = (entries[:split], entries[split:])
    plans = [plan_page(half, wide=len(entries) <= 5) for half in halves]
    return list(zip(halves, plans)) if all(plans) else plan_dense_season(entries)


def build_report(season_id, entries, destination):
    pages = plan_season(entries)
    destination.parent.mkdir(parents=True, exist_ok=True)
    title, year = entries[0]['seasonTitle'], entries[0]['year']
    pdf = Canvas(str(destination), pagesize=A4, pageCompression=1, invariant=1)
    pdf.setTitle(f'Phantom Peak: {title} {year} | Trail Reports')
    pdf.setAuthor('Phantom Peak Explorers’ Club')
    pdf.setSubject('Season trail reports with illustrated trail cards')
    draw_cover(pdf, season_id, entries)
    for page, (half, plan) in enumerate(pages, start=2):
        draw_recaps(pdf, half, page, plan)
    pdf.save()


def season_entries():
    groups = defaultdict(list)
    for entry in json.loads((ROOT / 'trails.json').read_text(encoding='utf-8')):
        groups[entry['id'].rsplit('-', 1)[0]].append(entry)
    for season_id, items in groups.items():
        items.sort(key=lambda item: item['number'])
        if [item['number'] for item in items] != list(range(1, len(items) + 1)):
            raise ValueError(f'Expected consecutive trail numbers for {season_id}')
        if len({item['pdf'] for item in items}) != 1:
            raise ValueError(f'Expected one PDF link for {season_id}')
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    destinations = parser.add_mutually_exclusive_group(required=True)
    destinations.add_argument('--output', type=Path, help='Folder for named reports organised by year')
    destinations.add_argument('--website', action='store_true', help='Regenerate the existing website PDF paths')
    parser.add_argument('--font-directory', type=Path, default=Path('C:/Windows/Fonts'))
    parser.add_argument('--season', choices=PALETTES, action='append', help='Build only the selected season(s)')
    args = parser.parse_args()

    load_fonts(args.font_directory)
    groups = season_entries()
    for season_id in args.season or PALETTES:
        entries = groups[season_id]
        title, year = entries[0]['seasonTitle'], entries[0]['year']
        if args.website:
            destination = ROOT / entries[0]['pdf']
        else:
            destination = args.output / str(year) / f'{title}.pdf'
        build_report(season_id, entries, destination)
        print(f'{season_id}: {len(entries)} trails, {destination}')


if __name__ == '__main__':
    main()

"""Vector research charts. Inputs are saved reports; no invented uncertainty."""
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle, Polygon
from reportlab.lib import colors

INK = colors.HexColor('#183548')
TEAL = colors.HexColor('#087f8c')
GREY = colors.HexColor('#6f7a83')
PALE = colors.HexColor('#edf4f7')


def label(d, x, y, text, size=8.4, anchor='start', color=INK):
    d.add(String(x, y, text, fontName='Helvetica', fontSize=size, textAnchor=anchor, fillColor=color))


def axis(d, width, bottom, top, left=170):
    right = width - 16
    for tick in range(0, 61, 10):
        x = left + (right - left) * tick / 60
        d.add(Line(x, bottom, x, top, strokeColor=colors.HexColor('#dce4e9'), strokeWidth=.5))
        label(d, x, bottom - 13, str(tick), anchor='middle')
    label(d, (left + right) / 2, bottom - 28, 'chrF++ (higher is better)', anchor='middle')
    return lambda value: left + (right - left) * value / 60


def adaptation_chart(width, report):
    d = Drawing(width, 218)
    x = axis(d, width, 39, 188)
    labels = ['Stories: Kikamba to English', 'Stories: English to Kikamba',
              'FLORES: Kikamba to English', 'FLORES: English to Kikamba']
    for index, ((key, base), text) in enumerate(zip(report['base'].items(), labels)):
        y = 175 - index * 39
        adapted = report['finetuned'][key]
        label(d, 2, y - 3, text, size=8.1)
        d.add(Line(x(base), y, x(adapted), y, strokeColor=TEAL, strokeWidth=2))
        for value, color in [(base, GREY), (adapted, TEAL)]:
            d.add(Circle(x(value), y, 3.5, fillColor=color, strokeColor=color))
        label(d, x(base), y - 13, f'{base:.2f}', size=7.7, anchor='middle', color=GREY)
        label(d, x(adapted), y + 7, f'{adapted:.2f}', size=7.7, anchor='middle', color=TEAL)
    d.add(Circle(180, 208, 3, fillColor=GREY, strokeColor=GREY));label(d, 188, 205, 'Base 1.3B')
    d.add(Circle(270, 208, 3, fillColor=TEAL, strokeColor=TEAL));label(d, 278, 205, 'Adapted 1.3B')
    return d


def cached_chart(width, report):
    d = Drawing(width, 280)
    x = axis(d, width, 40, 248)
    combinations = [('flores100', 'kam_to_en', 'T0', 'FLORES 100: Kam to Eng'),
                    ('flores100', 'en_to_kam', 'T0', 'FLORES 100: Eng to Kam, raw'),
                    ('flores100', 'en_to_kam', 'T1', 'FLORES 100: Eng to Kam, folded'),
                    ('stories', 'kam_to_en', 'T0', 'Stories 91: Kam to Eng'),
                    ('stories', 'en_to_kam', 'T0', 'Stories 91: Eng to Kam, raw'),
                    ('stories', 'en_to_kam', 'T1', 'Stories 91: Eng to Kam, folded')]
    for index, (domain, direction, tier, title) in enumerate(combinations):
        y = 230 - index * 34
        stats = report['results'][f'{domain}/{direction}/{tier}/all']
        low, high = stats['ci95']
        label(d, 2, y - 3, title, size=7.9)
        d.add(Line(x(low), y, x(high), y, strokeWidth=1.4, strokeColor=TEAL))
        for end in [low, high]:
            d.add(Line(x(end), y - 4, x(end), y + 4, strokeWidth=1, strokeColor=TEAL))
        d.add(Circle(x(stats['chrf++']), y, 3.5, fillColor=TEAL, strokeColor=TEAL))
        label(d, x(stats['chrf++']), y + 9, f"{stats['chrf++']:.2f} [{low:.2f}, {high:.2f}]", size=7.5, anchor='middle')
    label(d, width / 2, 267, 'Cached deployed int8 model: point estimates and 95% intervals', anchor='middle', size=9)
    return d


def research_flow(width):
    d = Drawing(width, 212)
    gap = 14
    w = (width - gap) / 2
    boxes = [(0, 126, '1. Audit the evidence', ['Hash predictions and references', 'Check model and data provenance']),
             (w + gap, 126, '2. Evaluate cached outputs', ['Raw / folded scores and intervals', 'Story clusters; overlap sensitivity']),
             (0, 24, '3. Recover matched comparison', ['Pinned base and adapted checkpoints', 'Paired effects; generation pending']),
             (w + gap, 24, '4. Collect human ratings', ['60 items, 3 blinded reviewers', 'Forms prepared; ratings pending'])]
    for x, y, title, lines in boxes:
        d.add(Rect(x, y, w, 69, rx=5, ry=5, fillColor=PALE, strokeColor=INK, strokeWidth=.6))
        label(d, x + 10, y + 49, title, size=10)
        for i, line in enumerate(lines):
            label(d, x + 10, y + 31 - i * 14, line, size=8.5)
    for x in [w / 2, w + gap + w / 2]:
        d.add(Line(x, 124, x, 97, strokeColor=INK))
        d.add(Polygon([x - 3, 101, x + 3, 101, x, 95], fillColor=INK, strokeColor=INK))
    label(d, width / 2, 6, 'Independent evidence streams; prepared workflows are not completed results.', size=8.3, anchor='middle')
    return d

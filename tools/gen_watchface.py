#!/usr/bin/env python3
"""Generates the NetHunter terminal watch face (Watch Face Format v1, Wear OS 4+).

One layout spec drives both outputs, so they always match:
  watchface/res/raw/watchface.xml     the watch face
  watchface/res/values/strings.xml    names shown in the watch face editor
  watchface/res/drawable/preview.png  picker preview (and docs/preview_<theme>.png)

Design (N2, see ../README.md): ASCII Kali dragon built from the NetHunter boot-animation frame,
retro 5x7 pixel clock with dim "unlit" pixels, a terminal prompt block, weather from a
complication, a tmux-like status bar. Colours come from the selected theme (editor setting).
"""
import os
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, 'watchface')
FIRA = os.path.join(WF, 'res/font/fira_code.ttf')
PIXEL = os.path.join(WF, 'res/font/nh_pixel.ttf')
W = 466; C = W // 2
FIRA_ADV = 0.6153   # Fira Code advance width / em

# ---- themes: colour slots --------------------------------------------------------------
# 0 dragon  1 clock  2 date  3 prompt frame  4 root/accent  5 values  6 labels (dim)
# 7 status bar background  8 status bar text  9 dragon, brighter (derived from 0, see below)
SLOTS = 10
THEMES = [
    ('kali',    'Kali',    ['#367BF0', '#50FA7B', '#F1FA8C', '#367BF0', '#FF5555', '#E6ECF2', '#6E7A8A', '#1E5A2E', '#DCFFDC']),
    ('matrix',  'Matrix',  ['#2EAA54', '#50FA7B', '#A6FFB8', '#2EAA54', '#50FA7B', '#CDFFD7', '#1F7A3E', '#0F3A1C', '#CDFFD7']),
    ('amber',   'Amber',   ['#B36B00', '#FFB000', '#FFD27A', '#CC8400', '#FF6A00', '#FFE2A8', '#8A6630', '#4A3000', '#FFE2A8']),
    ('dracula', 'Dracula', ['#BD93F9', '#50FA7B', '#F1FA8C', '#BD93F9', '#FF79C6', '#F8F8F2', '#6272A4', '#44475A', '#F8F8F2']),
    ('cyber',   'Cyber',   ['#00E5FF', '#00E5FF', '#FF4FD8', '#7A5CFF', '#FF4FD8', '#E0F7FF', '#5A6B8A', '#1C2340', '#E0F7FF']),
    ('mono',    'Mono',    ['#9AA5B1', '#F0F0F0', '#C8C8C8', '#8A8A8A', '#F0F0F0', '#F0F0F0', '#6A6A6A', '#2A2A2A', '#F0F0F0']),
]
def _brighter(h):
    """Slot 9: the dragon colour lifted for daylight (value +0.12, saturation x0.83)."""
    import colorsys
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(hh, ss * 0.83, min(1.0, vv + 0.12))
    return '#%02X%02X%02X' % tuple(round(v * 255) for v in (r, g, b))
THEMES = [(tid, name, cols + [_brighter(cols[0])]) for tid, name, cols in THEMES]
def theme_ref(i): return f'[CONFIGURATION.theme.{i}]'

# ---- layout ---------------------------------------------------------------------------
DRAGON = dict(cols=52, rows=20, size=9, lh=10, y=30)
CLOCK = dict(size=100, y=236)                 # 1 pixel = 10 px, glyphs 70 px tall
TEXT = 13                                     # prompt block font size
X0 = C - round(19 * TEXT * FIRA_ADV / 2)      # left edge of the prompt block (19 columns)
ROWS = dict(date=318, p1=338, p2=356, stats=374, bar=402)
RAMP = " .,:;clodxkO0KX"
# "Dragon" setting: (option id, resource, colour slot, alpha per brightness layer, bold stroke)
DRAGON_STYLES = [
    ('std',    'dragon_ascii',        0, (255, 170, 95),  0),   # as it was
    ('bright', 'dragon_ascii_bright', 9, (255, 230, 175), 0),   # brighter colour, dim parts lifted
    ('bold',   'dragon_ascii_bold',   9, (255, 230, 175), 1),   # the same, with heavier strokes
]

def cw(size): return size * FIRA_ADV

def dragon_layers(cols, rows, alphas=(255, 170, 95)):
    """ASCII dragon as three brightness layers: {alpha: [(row, first_col, text)]}."""
    src = Image.open(os.path.join(ROOT, 'assets/dragon_bootanim_frame.jpg')).convert('L')
    g = src.crop(src.point(lambda v: 255 if v > 30 else 0).getbbox())
    s = g.resize((cols, rows), Image.LANCZOS)
    a_hi, a_mid, a_lo = alphas
    layers = {a_hi: [], a_mid: [], a_lo: []}
    for ry in range(rows):
        rr = {a: [' '] * cols for a in layers}
        for rx in range(cols):
            v = s.getpixel((rx, ry)); ch = RAMP[min(len(RAMP) - 1, int(v / 256 * len(RAMP)))]
            if ch == ' ': continue
            rr[a_hi if v > 170 else (a_mid if v > 90 else a_lo)][rx] = ch
        for a, r in rr.items():
            t = ''.join(r).rstrip()
            if t.strip():
                first = len(t) - len(t.lstrip()); layers[a].append((ry, first, t.lstrip()))
    return layers

def render_dragon_png(cols, rows, size, lh, res='dragon_ascii', knock=(), row_range=None,
                      alphas=(255, 170, 95), bold=0):
    """Pre-rendered ASCII dragon: one white image with three alpha levels, tinted by the theme
    on the watch (separate text parts per brightness layer drifted apart on the device).
    bold > 0: drawn 3x larger with a stroke of `bold` px there and scaled down, i.e. a
    1/3 px heavier glyph outline (Fira Code here has no bold weight)."""
    S = 3 if bold else 1
    f = ImageFont.truetype(FIRA, size * S); adv = f.getlength('M') / S
    r0, r1 = row_range or (0, rows)
    w, h = int(round(adv * cols)) + 2, (r1 - r0) * lh + 4
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for a, lines in dragon_layers(cols, rows, alphas).items():
        for ry, first, t in lines:
            if not (r0 <= ry < r1): continue
            ry -= r0
            for k, ch in enumerate(t):
                if ch == ' ': continue
                x, y = round((first + k) * adv), ry * lh
                # leave "windows" for the text blocks so the dragon wraps around them
                if any(x + adv > k0 and x < k2 and y + lh > k1 and y < k3 for k0, k1, k2, k3 in knock): continue
                d.text((x * S, y * S), ch, font=f, fill=(255, 255, 255, a),
                       stroke_width=bold, stroke_fill=(255, 255, 255, a))
    if S > 1: img = img.resize((w, h), Image.LANCZOS)
    img.save(os.path.join(WF, f'res/drawable/{res}.png'))
    return img

# ---- element model --------------------------------------------------------------------
# text run: dict(x, y, w, h, font, size, text|tmpl+params, color slot, align, alpha, ambient)
ELEMS = []
def run(x, y, text=None, slot=5, size=TEXT, font='fira_code', align='START', w=None, tmpl=None,
        params=(), alpha=255, ambient=0, cols=None):
    n = cols if cols else len(text or '')
    ELEMS.append(dict(kind='text', x=round(x), y=y, w=w or round(cw(size) * max(n, 1)) + 2, h=round(size * 1.3),
                      font=font, size=size, text=text, tmpl=tmpl, params=list(params), slot=slot,
                      align=align, alpha=alpha, ambient=ambient))
def col(c): return X0 + c * cw(TEXT)

def add_dragon(cols, rows, size, lh, y, alpha=255):
    img = render_dragon_png(cols, rows, size, lh)
    ELEMS.append(dict(kind='image', x=C - img.width // 2, y=y, w=img.width, h=img.height,
                      res='dragon_ascii', slot=0, alpha=alpha, ambient=0))

def add_clock(y, px=10, lit_ambient=170):
    size = px * 10; cwid = 28 * px   # 5x7 pixel font: dim full grid behind, lit digits on top
    for text, tmpl, params, alpha, amb in (('XX;XX', None, [], 40, 0),
                                          (None, '%s:%s', ['[HOUR_0_23_Z]', '[MINUTE_Z]'], 255, lit_ambient)):
        ELEMS.append(dict(kind='text', x=C - cwid // 2, y=y, w=cwid + 4, h=size, font='nh_pixel',
                          size=size, text=text, tmpl=tmpl, params=params, slot=1, align='START',
                          alpha=alpha, ambient=amb))

AOD_PX, AOD_DATE, AOD_GAP = 13, 24, 22
PIXEL_TOP = 1.5   # the WFF runtime draws the lit 5x7 rows from y + 1.5 px (measured on the watch)
def add_ambient_clock_date():
    """AOD only: a larger clock and date, centred on the screen (hidden while interactive)."""
    size = AOD_PX * 10; cwid = 28 * AOD_PX
    cap = round(AOD_DATE * 0.72)                                # date glyph height
    top = C - (7 * AOD_PX + AOD_GAP + cap) // 2                 # visible block centred vertically
    # the font's advance leaves one empty pixel column after the last digit: shift by half of it
    ELEMS.append(dict(kind='text', x=C - cwid // 2 + round(AOD_PX / 2), y=round(top - PIXEL_TOP * AOD_PX), w=cwid + 4, h=size,
                      font='nh_pixel', size=size, text=None, tmpl='%s:%s',
                      params=['[HOUR_0_23_Z]', '[MINUTE_Z]'], slot=1, align='START', alpha=0, ambient=190))
    run(C - 170, top + 7 * AOD_PX + AOD_GAP - round(AOD_DATE * 0.25), None, slot=2, size=AOD_DATE,
        align='CENTER', w=340, cols=16, alpha=0, ambient=170,
        tmpl='%s %s %s %s', params=['[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]', '[YEAR]'])

def add_date(y, size=15):
    run(C - 120, y, None, slot=2, size=size, align='CENTER', w=240, cols=20,
        tmpl='%s %s %s %s', params=['[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]', '[YEAR]'], ambient=150)

HR = '[HEART_RATE] > 0 ? [HEART_RATE] : "--"'
# The runtime returns [HEART_RATE] = 0 unless Health Services rates the reading MEDIUM or HIGH, and the
# TicWatch Pro 5 sensor was only ever seen rating it LOW, so the face showed "--". Mobvoi Health's
# complication gives its last reading (one every ~10 min). Watches without Mobvoi Health get the EMPTY
# branch of the slot, which still shows [HEART_RATE].
HR_PROVIDER = 'com.mobvoi.wear.health.at/com.mobvoi.ticwear.health.bg.complication.HeartRateComplicationService'

def add_cells(y_label, y_value):
    """Three centred columns: hr | wttr | bat, dim labels over values."""
    cellw = 84
    for i, (lab, kind) in enumerate((('hr', 'hr'), ('wttr', 'wttr'), ('bat', 'bat'))):
        cx = C + (i - 1) * cellw
        run(cx - cellw / 2, y_label, lab, slot=6, align='CENTER', w=cellw, size=11)
        if kind == 'hr':
            run(cx - cellw / 2, y_value, None, slot=5, align='CENTER', w=cellw, tmpl='%s', params=[HR], size=15)
        elif kind == 'bat':
            run(cx - cellw / 2, y_value, None, slot=5, align='CENTER', w=cellw, tmpl='%s%%',
                params=['[BATTERY_PERCENT]'], size=15)
        else:
            ELEMS.append(dict(kind='weather', x=round(cx - cellw / 2), y=y_value, w=cellw, h=round(15 * 1.3),
                              align='CENTER', size=15))

def add_prompt_line(y):
    """root㉿kali:~# █  centred, Kali prompt colours."""
    parts = [('root', 4, 4), ('㉿', 4, 2), ('kali', 4, 4), (':', 3, 1), ('~', 5, 1), ('# ', 4, 2), ('█', 1, 1)]
    total = sum(n for _, _, n in parts); x = C - total * cw(TEXT) / 2
    for t, slot, n in parts:
        if t == '㉿': run(x, y, t, slot=slot, w=round(cw(TEXT) * 2), align='CENTER', font=None)
        else: run(x, y, t, slot=slot)
        x += n * cw(TEXT)

SAMPLE = {HR_PROVIDER: '72', 'STEP_COUNT': '2607', 'WATCH_BATTERY': '89%'}
SUFFIX = {'WATCH_BATTERY': '%%'}      # the battery provider's short text is the bare number
def data_slot(slot_id, provider, x, y, ncols, size):
    """Fixed (not user-editable) complication slot fed by a Wear OS system provider."""
    ELEMS.append(dict(kind='data', slot_id=slot_id, provider=provider, x=round(x), y=y,
                      w=round(cw(size) * ncols) + 2, h=round(size * 1.3), size=size))

def layout_a(cols=60, px=10, dsize=17, T=15, gap=20):
    """A: the first layout (whole dragon on top, terminal block below), with the dragon wider so the
    lowered ends of its base arc come down beside the clock digits and hug them. The clock goes right
    under the middle of the arc; only the clock area is cut out of the art. Larger type than a0."""
    c = lambda n: C - round(19 * cw(T) / 2) + n * cw(T)
    size, lh, dy = 9, 9, 18
    # rows from the art's own proportions, so the dragon is not stretched sideways
    src = Image.open(os.path.join(ROOT, 'assets/dragon_bootanim_frame.jpg')).convert('L')
    bw, bh = src.crop(src.point(lambda v: 255 if v > 30 else 0).getbbox()).size
    rows = round(cols * bh / bw * ImageFont.truetype(FIRA, size).getlength('M') / lh)
    layers = dragon_layers(cols, rows)
    # lowest row that still has art in the middle third = the middle of the base arc
    mid = range(cols // 3, 2 * cols // 3)
    arc_mid = max(ry for lines in layers.values() for ry, first, t in lines
                  if any(first + k in mid and ch != ' ' for k, ch in enumerate(t)))
    clock_y = dy + (arc_mid + 1) * lh + 6
    start = len(ELEMS)
    add_clock(clock_y, px=px, lit_ambient=0)
    yb = clock_y + 7 * px + gap   # gap grows with px: the lit rows start 1.5 px below clock_y
    dw = 13 * dsize
    run(C - dw // 2, yb, None, slot=2, size=dsize, align='CENTER', w=dw, cols=16,
        tmpl='%s %s %s %s', params=['[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]', '[YEAR]'], ambient=0)
    add_ambient_clock_date()
    y = yb + dsize + 13
    run(c(0), y, '┌──(', slot=3, size=T); run(c(4), y, 'root', slot=4, size=T)
    run(c(8), y, '㉿', slot=4, size=T, w=round(cw(T) * 2), align='CENTER', font=None)
    run(c(10), y, 'kali', slot=4, size=T); run(c(14), y, ')-[', slot=3, size=T)
    run(c(17), y, '~', slot=5, size=T); run(c(18), y, ']', slot=3, size=T)
    y += T + 7
    run(c(0), y, '└─', slot=3, size=T); run(c(2), y, '#', slot=4, size=T)
    # steps and battery come from the system complication providers: the platform expressions
    # [STEP_COUNT] and [BATTERY_PERCENT] showed stale values on this runtime (100% at 49%)
    run(c(4), y, 'hr', slot=5, size=T); y_hr = y
    run(c(11), y, '·', slot=6, size=T); run(c(13), y, 'st', slot=5, size=T); data_slot(1, 'STEP_COUNT', c(16), y, 5, T)
    y += T + 7
    run(c(0), y, 'wttr', slot=6, size=T); run(c(11), y, 'bat', slot=6, size=T)
    data_slot(2, 'WATCH_BATTERY', c(15), y, 4, T)   # slot ids must stay contiguous (0..n)
    ELEMS.append(dict(kind='weather', x=round(c(5)), y=y, w=round(cw(T) * 6), h=round(T * 1.3), size=T))
    # last in the file: the runtime binds slots by order, an earlier one would shift the weather's binding
    data_slot(3, HR_PROVIDER, c(7), y_hr, 3, T)
    adv = ImageFont.truetype(FIRA, size).getlength('M'); dx = C - round(adv * cols + 2) // 2
    cw_ = 28 * px; pad = 5
    knock = [(C - cw_ // 2 - pad - dx, clock_y - pad - dy, C + cw_ // 2 + pad - dx, clock_y + 7 * px + pad - dy)]
    for opt, res, slot, alphas, bold in DRAGON_STYLES:
        img = render_dragon_png(cols, rows, size, lh, res=res, knock=knock, alphas=alphas, bold=bold)
    ELEMS.insert(start, dict(kind='dragon', x=dx, y=dy, w=img.width, h=img.height, alpha=255, ambient=0))
    print('layout a: dragon', cols, 'x', rows, '| arc middle row', arc_mid, 'clock y', clock_y, 'bottom line y', y)

def layout_a0():
    """First version of A: dragon on top, terminal prompt block below it."""
    add_dragon(52, 20, 9, 10, 30); add_clock(CLOCK['y']); add_date(320)
    y = 344
    run(col(0), y, '┌──(', slot=3); run(col(4), y, 'root', slot=4)
    run(col(8), y, '㉿', slot=4, w=round(cw(TEXT) * 2), align='CENTER', font=None)
    run(col(10), y, 'kali', slot=4); run(col(14), y, ')-[', slot=3); run(col(17), y, '~', slot=5); run(col(18), y, ']', slot=3)
    y = 364
    run(col(0), y, '└─', slot=3); run(col(2), y, '#', slot=4)
    run(col(4), y, None, slot=5, cols=15, tmpl='hr %s · st %s', params=[HR, '[STEP_COUNT]'])
    y = 384
    run(col(0), y, 'wttr', slot=6); run(col(11), y, 'bat', slot=6)
    run(col(15), y, None, slot=5, cols=4, tmpl='%s%%', params=['[BATTERY_PERCENT]'])
    ELEMS.append(dict(kind='weather', x=round(col(5)), y=y, w=round(cw(TEXT) * 6), h=round(TEXT * 1.3)))

def layout_b():
    """Centred stack: smaller dragon, clock, date, three data columns, one prompt line."""
    add_dragon(40, 15, 9, 10, 56); add_clock(218); add_date(300)
    add_cells(328, 344); add_prompt_line(380)

def layout_c():
    """Dragon as a dim backdrop over the whole face, everything centred on top of it."""
    add_dragon(62, 28, 9, 11, 64, alpha=80); add_date(126); add_clock(160)
    add_cells(258, 274); add_prompt_line(318)

LAYOUTS = {'a': layout_a, 'a0': layout_a0, 'b': layout_b, 'c': layout_c}
LAYOUT = os.environ.get('LAYOUT', 'a')

def build_layout(name=None):
    ELEMS.clear(); LAYOUTS[name or LAYOUT]()

# ---- ring: pixel ticks and edge "stub" hands (M1) ---------------------------------------
import math
def _sq(d, ang, r, size, off=0.0):
    a = math.radians(ang - 90)
    x = C + r * math.cos(a) - off * math.sin(a); y = C + r * math.sin(a) + off * math.cos(a)
    d.rectangle((x - size / 2, y - size / 2, x + size / 2, y + size / 2), fill=(255, 255, 255, 255))

def render_ring_pngs():
    """White pixel art, tinted per theme on the watch: three tick sets and three hands (pointing to 12)."""
    out = {}
    def new(): img = Image.new('RGBA', (W, W), (0, 0, 0, 0)); return img, ImageDraw.Draw(img)
    tm, dm = new(); th, dh = new(); tq, dq = new()
    for i in range(60):
        if i % 15 == 0:
            for k in range(3): _sq(dq, i * 6, 220 - k * 6, 5)
        elif i % 5 == 0:
            for k in range(2): _sq(dh, i * 6, 220 - k * 6, 4)
        else: _sq(dm, i * 6, 221, 3)
    hm, d1 = new(); hh, d2 = new(); hs, d3 = new()
    for r in range(190, 209, 6): _sq(d1, 0, r, 5)                       # minute: 1 px wide, outer ring only
    for r in range(196, 209, 6):
        for off in (-3, 3): _sq(d2, 0, r, 5, off)                       # hour: shorter, 2 px wide
    # (stubs stay outside r~186, where the corners of the text block are)
    _sq(d3, 0, 207, 6)                                                  # second: one pixel
    for name, img in (('ticks_min', tm), ('ticks_hour', th), ('ticks_quarter', tq),
                      ('hand_min', hm), ('hand_hour', hh), ('hand_sec', hs)):
        img.save(os.path.join(WF, f'res/drawable/{name}.png')); out[name] = img
    return out

RING = [('ticks_min', 6, 90), ('ticks_hour', 3, 115), ('ticks_quarter', 1, 140)]   # (image, colour slot, alpha): muted
# Hands are plain tinted images rotated by an angle expression (not <AnalogClock>): with tinted
# AnalogClock hands the WFF runtime crashed in the editor ("trying to use a recycled bitmap") and
# came back with blank complication slots.
HANDS = [('hand_hour', 2, 130, '([HOUR_0_11] + [MINUTE] / 60) * 30'),
         ('hand_min', 1, 160, '([MINUTE] + [SECOND] / 60) * 6'),
         ('hand_sec', 4, 0, '[SECOND] * 6')]

def ring_xml():
    ticks = ''.join(f'<PartImage x="0" y="0" width="{W}" height="{W}" name="{n}" alpha="{al}" tintColor="{theme_ref(sl)}">'
                    f'<Variant mode="AMBIENT" target="alpha" value="0"/><Image resource="{n}"/></PartImage>'
                    for n, sl, al in RING)
    hands = ''.join(f'<PartImage x="0" y="0" width="{W}" height="{W}" pivotX="0.5" pivotY="0.5" name="{res}" '
                    f'tintColor="{theme_ref(sl)}"><Variant mode="AMBIENT" target="alpha" value="{amb}"/>'
                    f'<Transform target="angle" value="{expr}"/><Image resource="{res}"/></PartImage>'
                    for res, sl, amb, expr in HANDS)
    return ticks + (f'<BooleanConfiguration id="hands"><BooleanOption id="TRUE">{hands}</BooleanOption>'
                    f'</BooleanConfiguration>')

# ---- WFF XML ---------------------------------------------------------------------------
def font_xml(e, inner):
    fam = e['font'] or 'fira_code'
    return (f'<Font family="{fam}" size="{e["size"]}" weight="NORMAL" slant="NORMAL" color="#ffffffff">'
            f'{inner}</Font>')

def text_inner(e):
    if e.get('tmpl'):
        ps = ''.join(f'<Parameter expression="{escape(p, {chr(34): "&quot;"})}"/>' for p in e['params'])
        return f'<Template>{escape(e["tmpl"])}{ps}</Template>'
    return escape(e['text'])

def ambient_xml(e):
    return f'<Variant mode="AMBIENT" target="alpha" value="{e["ambient"]}"/>'

def part_text(e, name):
    return (f'<PartText x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" name="{name}" '
            f'alpha="{e["alpha"]}" tintColor="{theme_ref(e["slot"])}">{ambient_xml(e)}'
            f'<Text align="{e["align"]}" ellipsis="FALSE">{font_xml(e, text_inner(e))}</Text></PartText>')

def weather_slot(e):
    provider = 'com.google.android.wearable.weather/com.google.android.wearable.weather.complications.WeatherProviderService'
    al = e.get('align', 'START')
    txt = dict(e, size=e.get('size', TEXT), font='fira_code', slot=5, align=al, alpha=255, ambient=0)
    def pt(inner, slot=5):
        return (f'<PartText x="0" y="0" width="{e["w"]}" height="{e["h"]}" name="wttr_text" alpha="255" '
                f'tintColor="{theme_ref(slot)}"><Text align="{al}" ellipsis="TRUE">{font_xml(txt, inner)}</Text></PartText>')
    short = pt('<Template>%s<Parameter expression="[COMPLICATION.TEXT]"/></Template>')
    return (f'<ComplicationSlot slotId="0" name="weather" displayName="slot_weather" isCustomizable="TRUE" '
            f'supportedTypes="SHORT_TEXT" x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}">'
            f'<Variant mode="AMBIENT" target="alpha" value="0"/>'
            f'<DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="SHORT_TEXT" '
            f'primaryProvider="{provider}" primaryProviderType="SHORT_TEXT"/>'
            f'<BoundingBox x="0" y="0" width="{e["w"]}" height="{e["h"]}"/>'
            f'<Complication type="SHORT_TEXT">{short}</Complication>'
            f'<Complication type="EMPTY">{pt("--", 6)}</Complication></ComplicationSlot>')

def data_slot_xml(e):
    w, h = e['w'], e['h']
    font = dict(e, font='fira_code', slot=5)
    def pt(inner, slot=5):
        return (f'<PartText x="0" y="0" width="{w}" height="{h}" name="d{e["slot_id"]}_text" alpha="255" '
                f'tintColor="{theme_ref(slot)}"><Text align="START" ellipsis="FALSE">{font_xml(font, inner)}</Text></PartText>')
    empty = pt('--', 6)
    if e['provider'] == HR_PROVIDER:
        empty = pt('<Template>%s<Parameter expression="' + escape(HR, {'"': '&quot;'}) + '"/></Template>')
    if '/' in e['provider']:
        policy = (f'<DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="SHORT_TEXT" '
                  f'primaryProvider="{e["provider"]}" primaryProviderType="SHORT_TEXT"/>')
    else:
        policy = f'<DefaultProviderPolicy defaultSystemProvider="{e["provider"]}" defaultSystemProviderType="SHORT_TEXT"/>'
    return (f'<ComplicationSlot slotId="{e["slot_id"]}" name="data{e["slot_id"]}" displayName="slot_weather" '
            f'isCustomizable="FALSE" supportedTypes="SHORT_TEXT" x="{e["x"]}" y="{e["y"]}" width="{w}" height="{h}">'
            f'<Variant mode="AMBIENT" target="alpha" value="0"/>'
            f'{policy}'
            f'<BoundingBox x="0" y="0" width="{w}" height="{h}"/>'
            f'<Complication type="SHORT_TEXT">{pt("<Template>%s" + SUFFIX.get(e["provider"], "") + "<Parameter expression=\"[COMPLICATION.TEXT]\"/></Template>")}</Complication>'
            f'<Complication type="EMPTY">{empty}</Complication></ComplicationSlot>')

def rect_xml(e, name):
    return (f'<PartDraw x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" name="{name}">'
            f'<Variant mode="AMBIENT" target="alpha" value="0"/>'
            f'<Rectangle x="0" y="0" width="{e["w"]}" height="{e["h"]}"><Fill color="{theme_ref(e["slot"])}"/></Rectangle></PartDraw>')

def image_xml(e, name):
    return (f'<PartImage x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" name="{name}" '
            f'alpha="{e.get("alpha", 255)}" tintColor="{theme_ref(e["slot"])}">'
            f'<Variant mode="AMBIENT" target="alpha" value="{e["ambient"]}"/><Image resource="{e["res"]}"/></PartImage>')

def dragon_xml(e, name):
    """The dragon picked in the "Dragon" setting (one image per option)."""
    return ('<ListConfiguration id="dragon">'
            + ''.join(f'<ListOption id="{o}">' + image_xml(dict(e, res=res, slot=slot), f'{name}{o}') + '</ListOption>'
                      for o, res, slot, *_ in DRAGON_STYLES)
            + '</ListConfiguration>')

def watchface_xml():
    opts = ''.join(f'<ColorOption id="{tid}" displayName="theme_{tid}" screenReaderText="theme_{tid}" '
                   f'colors="{" ".join("#ff" + c[1:].lower() for c in cols)}"/>' for tid, _, cols in THEMES)
    cfg = (f'<UserConfigurations><ColorConfiguration id="theme" displayName="cfg_theme" '
           f'screenReaderText="cfg_theme" defaultValue="{THEMES[0][0]}">{opts}</ColorConfiguration>'
           f'<BooleanConfiguration id="hands" displayName="cfg_hands" screenReaderText="cfg_hands" defaultValue="TRUE"/>'
           f'<ListConfiguration id="dragon" displayName="cfg_dragon" screenReaderText="cfg_dragon" '
           f'defaultValue="{DRAGON_STYLES[0][0]}">'
           + ''.join(f'<ListOption id="{o}" displayName="dragon_{o}" screenReaderText="dragon_{o}"/>'
                     for o, *_ in DRAGON_STYLES)
           + '</ListConfiguration></UserConfigurations>')
    parts = []
    for i, e in enumerate(ELEMS):
        if e['kind'] == 'text': parts.append(part_text(e, f't{i}'))
        elif e['kind'] == 'rect': parts.append(rect_xml(e, f'r{i}'))
        elif e['kind'] == 'weather': parts.append(weather_slot(e))
        elif e['kind'] == 'image': parts.append(image_xml(e, f'i{i}'))
        elif e['kind'] == 'dragon': parts.append(dragon_xml(e, f'i{i}'))
        elif e['kind'] == 'data': parts.append(data_slot_xml(e))
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            f'<WatchFace width="{W}" height="{W}" clipShape="CIRCLE">'
            '<Metadata key="CLOCK_TYPE" value="DIGITAL"/>'
            '<Metadata key="PREVIEW_TIME" value="10:08:32"/>'
            f'{cfg}<Scene backgroundColor="#ff000000">{ring_xml()}{"".join(parts)}</Scene></WatchFace>\n')

def strings_xml():
    items = [('app_name', 'NetHunter Term'), ('cfg_theme', 'Colour theme'), ('slot_weather', 'Weather'),
             ('cfg_hands', 'Hands'), ('cfg_dragon', 'Dragon'), ('dragon_std', 'Standard'),
             ('dragon_bright', 'Brighter'), ('dragon_bold', 'Bright bold')]
    items += [(f'theme_{tid}', name) for tid, name, _ in THEMES]
    body = ''.join(f'    <string name="{k}">{escape(v)}</string>\n' for k, v in items)
    return f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n{body}</resources>\n'

# ---- preview (PIL), same spec -----------------------------------------------------------
def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def render(theme_cols, out, now=('10', '08'), date='Sun 29 Nov 2026', hr='72', st='2607', bat='89', wttr='3°', ambient=False,
           dragon='std'):
    im = Image.new('RGB', (W, W), (0, 0, 0)); d = ImageDraw.Draw(im)
    ring = render_ring_pngs()
    def stamp(img, slot, angle=0, alpha=255):
        if angle: img = img.rotate(-angle, resample=Image.NEAREST, center=(C, C))
        t = Image.new('RGBA', img.size, hexrgb(theme_cols[slot]) + (255,))
        t.putalpha(img.getchannel('A').point(lambda v: v * alpha // 255))
        im.paste(t, (0, 0), t)
    if not ambient:
        for n, sl, al in RING: stamp(ring[n], sl, alpha=al)
    h, m, sec = int(now[0]), int(now[1]), 32
    for res, sl, amb, _ in HANDS:
        if ambient and not amb: continue
        ang = {'hand_hour': (h % 12 + m / 60) * 30, 'hand_min': (m + sec / 60) * 6, 'hand_sec': sec * 6}[res]
        stamp(ring[res], sl, ang, alpha=amb if ambient else 255)
    fonts = {}
    def F(fam, size):
        k = (fam, size)
        if k not in fonts:
            path = PIXEL if fam == 'nh_pixel' else (FIRA if fam in ('fira_code', None) else FIRA)
            fonts[k] = ImageFont.truetype(path, size)
        return fonts[k]
    try:   # a font with the ㉿ glyph for the preview (the watch uses its own fallback font)
        sd = ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc', TEXT)
    except OSError:
        sd = ImageFont.truetype(FIRA, TEXT)
    def fill(slot, alpha):
        c = hexrgb(theme_cols[slot]); a = alpha / 255
        return tuple(int(v * a) for v in c)
    for e in ELEMS:
        if ambient:
            if e['kind'] != 'text' or not e.get('ambient'): continue
            e = dict(e, alpha=e['ambient'])
        elif e.get('alpha', 255) == 0: continue
        if e['kind'] == 'rect':
            d.rectangle((e['x'], e['y'], e['x'] + e['w'], e['y'] + e['h']), fill=hexrgb(theme_cols[e['slot']])); continue
        if e['kind'] == 'dragon':
            _, res, slot, *_ = next(st for st in DRAGON_STYLES if st[0] == dragon)
            e = dict(e, kind='image', res=res, slot=slot)
        if e['kind'] == 'image':
            src = Image.open(os.path.join(WF, f'res/drawable/{e["res"]}.png'))
            tint = Image.new('RGBA', src.size, hexrgb(theme_cols[e['slot']]) + (255,))
            tint.putalpha(src.getchannel('A').point(lambda v: v * e.get('alpha', 255) // 255))
            im.paste(tint, (e['x'], e['y']), tint); continue
        if e['kind'] == 'data':
            d.text((e['x'], e['y']), SAMPLE[e['provider']], font=F('fira_code', e['size']), fill=hexrgb(theme_cols[5])); continue
        if e['kind'] == 'weather':
            wf = F('fira_code', e.get('size', TEXT)); x = e['x']
            if e.get('align') == 'CENTER': x = e['x'] + (e['w'] - d.textlength(wttr, font=wf)) / 2
            d.text((x, e['y']), wttr, font=wf, fill=hexrgb(theme_cols[5])); continue
        t = e['text']
        if e.get('tmpl'):
            vals = {'[HOUR_0_23_Z]': now[0], '[MINUTE_Z]': now[1], '[HEART_RATE] > 0 ? [HEART_RATE] : "--"': hr, '[STEP_COUNT]': st,
                    '[BATTERY_PERCENT]': bat}
            if e['params'][:1] == ['[DAY_OF_WEEK_S]']: t = date
            else:
                t = e['tmpl']
                for p in e['params']: t = t.replace('%s', vals[p], 1)
                t = t.replace('%%', '%')
        f = sd if t == '㉿' else F(e['font'], e['size'])
        x = e['x']
        if e['align'] == 'CENTER': x = e['x'] + (e['w'] - d.textlength(t, font=f)) / 2
        d.text((x, e['y']), t, font=f, fill=fill(e['slot'], e['alpha']))
    m = Image.new('L', (W, W), 0); ImageDraw.Draw(m).ellipse((0, 0, W - 1, W - 1), fill=255)
    o = Image.new('RGB', (W, W), (0, 0, 0)); o.paste(im, (0, 0), m); o.save(out)

if __name__ == '__main__':
    import sys
    if '--previews' in sys.argv:   # one Kali preview per layout, for choosing
        os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
        for name in LAYOUTS:
            build_layout(name); render(THEMES[0][2], os.path.join(ROOT, f'docs/layout_{name}.png'))
        sys.exit(0)
    build_layout()
    open(os.path.join(WF, 'res/raw/watchface.xml'), 'w').write(watchface_xml())
    open(os.path.join(WF, 'res/values/strings.xml'), 'w').write(strings_xml())
    render(THEMES[0][2], os.path.join(WF, 'res/drawable/preview.png'))
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    for tid, _, cols in THEMES:
        render(cols, os.path.join(ROOT, f'docs/preview_{tid}.png'))
    render(THEMES[0][2], os.path.join(ROOT, 'docs/preview_ambient.png'), ambient=True)
    for opt, *_ in DRAGON_STYLES[1:]:
        render(THEMES[0][2], os.path.join(ROOT, f'docs/preview_dragon_{opt}.png'), dragon=opt)
    n = sum(1 for e in ELEMS if e['kind'] == 'text')
    print(f'watchface.xml: {n} text parts, {len(THEMES)} themes')

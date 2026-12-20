#!/usr/bin/env python3
"""Draw a 1200x628 Benefiqs offer image with a text name lockup (no third-party logos).
Input: one item from docx_to_json.py (JSON file or '-' for stdin). Output: PNG path.
Only the Benefiqs logo is drawn. Bank and merchant names appear as text in coloured pills.
Usage: python3 -I scripts/make_offer_image.py item.json out.png"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'brand', 'fonts')
W, H = 1200, 628
BG, TEAL, BLUE, WHITE, MUTED = (4, 17, 25), (84, 204, 204), (0, 81, 130), (255, 255, 255), (159, 179, 193)

# Pill colours by name. Colours are not logos. Unknown names get a neutral pill.
COLOURS = {
    'american express': ((0, 111, 207), WHITE), 'amex': ((0, 111, 207), WHITE),
    'hdfc': ((0, 76, 143), WHITE), 'icici': ((174, 40, 46), WHITE), 'axis': ((151, 20, 77), WHITE),
    'sbi': ((40, 0, 113), WHITE), 'kotak': ((237, 28, 36), WHITE), 'indusind': ((152, 30, 50), WHITE),
    'idfc': ((157, 25, 34), WHITE), 'yes bank': ((0, 61, 130), WHITE), 'hsbc': ((219, 0, 17), WHITE),
    'federal': ((0, 61, 128), WHITE), 'bank of baroda': ((241, 101, 33), WHITE), 'bobcard': ((241, 101, 33), WHITE), 'bob': ((241, 101, 33), WHITE), 'au': ((97, 39, 128), WHITE),
    'rbl': ((33, 64, 154), WHITE), 'standard chartered': ((0, 114, 170), WHITE), 'sbm': ((0, 84, 166), WHITE),
    'apple': ((235, 235, 240), (20, 20, 24)), 'amazon': ((255, 153, 0), (20, 20, 24)),
    'flipkart': ((40, 116, 240), WHITE), 'myntra': ((255, 63, 108), WHITE), 'ajio': ((44, 64, 82), WHITE),
    'swiggy': ((252, 128, 25), WHITE), 'zomato': ((226, 55, 68), WHITE), 'zepto': ((90, 28, 180), WHITE),
    'blinkit': ((248, 203, 70), (20, 20, 24)), 'makemytrip': ((235, 34, 39), WHITE), 'samsung': ((20, 40, 160), WHITE),
    'paytm': ((0, 186, 242), WHITE), 'taj': ((140, 110, 60), WHITE), 'visa': ((26, 31, 113), WHITE),
    'mastercard': ((235, 0, 27), WHITE), 'rupay': ((0, 120, 80), WHITE),
}
NEUTRAL = ((34, 52, 64), WHITE)


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONTS, f'Mitr-{weight}.ttf'), size)


def colour(name):
    n = name.lower()
    for k, v in COLOURS.items():
        if re.search(r'\b' + re.escape(k) + r'\b', n):
            return v
    return NEUTRAL


def split_title(title):
    """'Amex x Apple Products - Up to Rs 15,000 ...' -> (['Amex', 'Apple'], 'Up to Rs 15,000 ...')."""
    head, sep, tail = title.partition(' - ')
    if not sep:
        return [], title
    parts = [p.strip() for p in re.split(r'\s+[x×X]\s+', head) if p.strip()]
    if len(parts) >= 2:
        last = parts[-1].split()
        parts[-1] = last[0] if len(last) > 1 and last[1].lower() in ('products', 'offer', 'sale', 'store') else parts[-1]
        return parts[:3], tail
    return [], title


def rupee(text):
    """Show amounts as ₹15,000 instead of Rs 15,000 / Rs. 15,000 / INR 15,000. Display only, the docx is unchanged."""
    return re.sub(r'(?<![A-Za-z])(?:Rs\.?|INR)\s?(?=\d)', '\u20b9', text)


def wrap(draw, text, f, width, max_lines):
    text = rupee(text)
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + '...', font=f) > width and ' ' in lines[-1]:
            lines[-1] = lines[-1].rsplit(' ', 1)[0]
        lines[-1] += '...'
    return lines


def pill(draw, x, y, text, bg, fg, f, h=62, pad=26):
    w = int(draw.textlength(text, font=f)) + 2 * pad
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg)
    draw.text((x + pad, y + h / 2), text, font=f, fill=fg, anchor='lm')
    return x + w


def make(item, out):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    # soft glow in the first partner's colour, bottom right
    names, headline = split_title(item.get('title', ''))
    bank = (item.get('banks') or item.get('bankList') or [''])
    bank = bank[0] if isinstance(bank, list) and bank else (bank if isinstance(bank, str) else '')
    if not names and bank and not bank.lower().startswith('multiple') and len(bank) <= 24:
        names = [bank]
    if not names:
        txt = item.get('title', '') + ' ' + (item.get('applicability') or '')
        names = [k.title() if k not in ('hdfc', 'icici', 'sbi', 'idfc', 'rbl', 'sbm', 'au') else k.upper()
                 for k in COLOURS if re.search(r'\b' + re.escape(k) + r'\b', txt.lower())][:3]
    glow = Image.new('RGB', (W, H), BG)
    gd = ImageDraw.Draw(glow)
    c0 = colour(names[0])[0] if names else BLUE
    for r in range(520, 0, -8):
        a = (520 - r) / 520 * 0.35
        col = tuple(int(BG[i] + (c0[i] - BG[i]) * a) for i in range(3))
        gd.ellipse((W - 140 - r, H + 40 - r, W - 140 + r, H + 40 + r), fill=col)
    img = Image.blend(img, glow, 1.0)
    d = ImageDraw.Draw(img)
    # Benefiqs logo top left
    logo = Image.open(os.path.join(ROOT, 'brand', 'logo-white.png')).convert('RGBA')
    lh = 46
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (56, 44), logo)
    # type tag top right
    tf = font(600, 24)
    typ = (item.get('type') or 'DEAL').upper()
    tw = int(d.textlength(typ, font=tf)) + 40
    tbg, tfg = (BLUE, WHITE) if typ == 'DEAL' else (TEAL, BG)
    d.rounded_rectangle((W - 56 - tw, 46, W - 56, 90), radius=22, fill=tbg)
    d.text((W - 56 - tw / 2, 68), typ, font=tf, fill=tfg, anchor='mm')
    # name lockup
    pf = font(600, 30)
    x, y = 56, 150
    for i, n in enumerate(names):
        bg, fg = colour(n)
        x = pill(d, x, y, n.upper(), bg, fg, pf)
        if i < len(names) - 1:
            d.text((x + 28, y + 31), '×', font=font(500, 54), fill=MUTED, anchor='mm')
            x += 56
    # headline
    hf = font(600, 60)
    lines = wrap(d, headline, hf, W - 112, 3)
    if len(lines) == 3:
        hf = font(600, 52)
        lines = wrap(d, headline, hf, W - 112, 3)
    hy = 250
    for ln in lines:
        d.text((56, hy), ln, font=hf, fill=WHITE)
        hy += int(hf.size * 1.18)
    sub = (item.get('applicability') or '').strip()
    if sub and hy < H - 150:
        sf = font(400, 28)
        d.text((56, hy + 22), wrap(d, sub, sf, W - 112, 1)[0], font=sf, fill=MUTED)
    # bottom bar
    d.line((56, H - 92, W - 56, H - 92), fill=(30, 52, 66), width=2)
    bf = font(500, 26)
    if item.get('ongoing'):
        end = 'Ongoing'
    else:
        ve = item.get('validityEnd') or ''
        try:
            import datetime
            end = 'Valid till ' + datetime.date.fromisoformat(ve).strftime('%d %b %Y')
        except Exception:
            end = ''
    d.text((56, H - 50), end, font=bf, fill=TEAL, anchor='lm')
    d.text((W - 56, H - 50), item.get('contentCode', ''), font=font(400, 22), fill=MUTED, anchor='rm')
    img.save(out)


if __name__ == '__main__':
    src = sys.stdin if sys.argv[1] == '-' else open(sys.argv[1])
    make(json.load(src), sys.argv[2])

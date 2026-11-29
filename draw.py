#!/usr/bin/env python3
"""Render the 28 November 2026 world-news poster (1024x1024 PNG).

Two-column news digest: 35 stories, each verified against a dated
28 Nov 2026 source. Headline (bold, wraps to at most two lines) plus
one detail line. Claims are labelled CLAIM in the text itself.
Deterministic: fixed palette, fixed fonts, no timestamps, no randomness.
Run: python3 draw.py [--out entry.png]
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")

BG = (13, 27, 46)          # deep navy
PANEL = (18, 38, 62)       # slightly lighter navy for the body
INK = (240, 244, 248)      # near-white headline text
MUTED = (178, 192, 208)    # grey-blue detail text
GOLD = (212, 175, 105)     # header accents
RULE = (64, 92, 122)       # hairlines
DIVIDER = (38, 62, 92)     # row separators

# category -> accent colour
CAT_COLORS = {
    "UKRAINE WAR": (255, 107, 94),
    "DIPLOMACY": (199, 146, 234),
    "MIDDLE EAST": (255, 180, 84),
    "GAZA": (224, 122, 155),
    "ASIA": (77, 208, 196),
    "AUSTRALIA": (139, 212, 80),
    "EUROPE": (110, 168, 254),
    "MARKETS": (242, 201, 76),
    "CLIMATE": (86, 204, 242),
    "AMERICAS": (187, 107, 217),
}

# (category, headline, detail) — all 35 verified as 28 Nov 2026.
STORIES = [
    ("UKRAINE WAR", "Russia launches 162 drones overnight",
     "Ukraine downs 141; Kyiv, Nizhyn and Zaporizhzhia hit"),
    ("UKRAINE WAR", "Daylight drone strike hits Kyiv",
     "1 woman killed, 4+ wounded; power and water at risk"),
    ("UKRAINE WAR", "Nizhyn toll confirmed: 7 killed, 7 hurt",
     "Rescue ends after overnight strike on Chernihiv town"),
    ("UKRAINE WAR", "Russia claims 1,246 drones downed",
     "CLAIM — Moscow's figure, not independently verified"),
    ("UKRAINE WAR", "Zaporizhzhia hit by 700+ strikes",
     "1 killed, 5 injured across the front-line region"),
    ("UKRAINE WAR", "Kursk: 2 killed in drone attacks",
     "Ukrainian drones strike Russia's border region"),
    ("UKRAINE WAR", "Novoshakhtinsk refinery hit again",
     "Second strike on the Rostov plant in a week"),
    ("UKRAINE WAR", "Samara oil station ablaze",
     "Fire at pumping station after overnight strike"),
    ("UKRAINE WAR", "Moscow airports restricted",
     "Flights held at Vnukovo and Domodedovo amid alerts"),
    ("UKRAINE WAR", "Power back for 100,000 Kyiv homes",
     "DTEK crews restore supply after overnight blackouts"),
    ("DIPLOMACY", "Abu Dhabi talks end with no deal",
     "Three days of talks close; envoys move on to Moscow"),
    ("DIPLOMACY", "US envoys fly to Moscow",
     "Washington pushes its peace plan after Abu Dhabi"),
    ("DIPLOMACY", "Zelenskyy: US 'not sure' on bases",
     "President says Washington doubts US bases in Ukraine"),
    ("DIPLOMACY", "Libya strike 'not coordinated'",
     "Zelenskyy tells Meloni allies were not consulted"),
    ("MIDDLE EAST", "Houthi cruise missile downed",
     "Saudi defences intercept missile aimed at Riyadh"),
    ("MIDDLE EAST", "Ballistic missile intercepted",
     "Second Houthi missile stopped over Al-Shuqaiq"),
    ("MIDDLE EAST", "Houthis claim airport strikes",
     "CLAIM — group says it hit King Khalid Airport, Jazan"),
    ("MIDDLE EAST", "Sanaa strike wounds 15",
     "Houthi-run media blame a strike on the capital"),
    ("MIDDLE EAST", "Iran claims tankers retaken",
     "CLAIM — US Central Command calls it 'a fabricated lie'"),
    ("GAZA", "MSF clinic strike kills 2 staff",
     "Charity's Gaza death toll reaches 17 since war began"),
    ("GAZA", "One killed in Gaza City strike",
     "Saturday strike wounds several near al-Shifa"),
    ("GAZA", "Gaza toll: 1,705 since ceasefire",
     "Health Ministry figures, re-reported Sat; 74,772 total"),
    ("ASIA", "Kunar school blast kills 10",
     "Revised toll: 110 wounded in Afghan classroom blast"),
    ("ASIA", "Taiwan votes in local elections",
     "22 cities and counties choose mayors and councils"),
    ("ASIA", "Taiwan backs nuclear power",
     "Referendum passes with 61.99% voting yes"),
    ("ASIA", "China sends 33 planes at Taiwan",
     "8 warships also tracked near the island"),
    ("AUSTRALIA", "Victoria turns to the Coalition",
     "Landslide ends 12 years of Labor rule"),
    ("AUSTRALIA", "Premier-elect: first woman",
     "Jess Wilson wins; Labor's Carroll loses his seat"),
    ("EUROPE", "Spain votes on Sunday",
     "Final polls put PP ahead, Vox in third"),
    ("MARKETS", "Black Friday: $13.1bn online",
     "Adobe: US online sales up 11.1% on last year"),
    ("MARKETS", "Oil: Brent $90.84, WTI $83.08",
     "Brent February contract; WTI at $83.08"),
    ("MARKETS", "Gold holds at $3,668.50",
     "Spot gold quoted at $3,668.50 on Saturday"),
    ("CLIMATE", "Piura drowns in record rain",
     "143mm in 24 hours; 2,000 families hit in Peru"),
    ("CLIMATE", "Ecuador floods kill 34",
     "47,000 affected as El Nino rivers burst banks"),
    ("AMERICAS", "Ecuador vote disrupted by floods",
     "Polling stations moved in five provinces"),
]


def wrap(text, font, width, max_lines=2):
    """Greedy word wrap; last line gets an ellipsis if text overflows."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if font.getlength(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
            if len(lines) == max_lines - 1 and font.getlength(cur) > width:
                # squeeze the remainder onto the last line, truncated
                while cur and font.getlength(cur + "...") > width:
                    cur = cur[:-1]
                lines.append(cur + "...")
                return lines
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and font.getlength(last + "...") > width:
            last = last[:-1]
        lines[-1] = last + "..."
    return lines


def truncate(text, font, width):
    """Single-line truncation with ellipsis."""
    if font.getlength(text) <= width:
        return text
    out = text
    while out and font.getlength(out + "...") > width:
        out = out[:-1]
    return out + "..."


def column_height(stories, head_font, det_font, col_w, gap):
    """Total pixel height of one column of stories at given fonts."""
    total = 0
    for cat, head, det in stories:
        tag = cat + "  "
        tag_w = head_font.getlength(tag)
        head_lines = wrap(head, head_font, col_w - tag_w, max_lines=2)
        total += len(head_lines) * (head_font.size + 3)
        total += det_font.size + 3
        total += gap
    return total - gap


def draw_column(d, stories, x, y_top, col_w, head_font, det_font, gap):
    """Draw one column; returns the y just past the last row."""
    y = y_top
    for cat, head, det in stories:
        color = CAT_COLORS.get(cat, GOLD)
        tag = cat + "  "
        tag_w = head_font.getlength(tag)
        head_lines = wrap(head, head_font, col_w - tag_w, max_lines=2)
        # category tag in colour, first headline line right after it
        d.text((x, y), cat, font=head_font, fill=color)
        d.text((x + tag_w, y), head_lines[0], font=head_font, fill=INK)
        y += head_font.size + 3
        for extra in head_lines[1:]:
            d.text((x, y), extra, font=head_font, fill=INK)
            y += head_font.size + 3
        d.text((x, y), truncate(det, det_font, col_w), font=det_font, fill=MUTED)
        y += det_font.size + 3
        d.line([(x, y + 2), (x + col_w, y + 2)], fill=DIVIDER, width=1)
        y += gap
    return y - gap


def render():
    # Try headline/detail sizes large first, shrink until both columns fit.
    body_top, body_bottom = 150, 958
    budget = body_bottom - body_top
    for head_size, det_size, gap in [(15, 12, 12), (15, 12, 10), (14, 12, 8), (14, 11, 6)]:
        head_font = ImageFont.truetype(BOLD, head_size)
        det_font = ImageFont.truetype(REG, det_size)
        col_w = 470
        left = STORIES[:18]
        right = STORIES[18:]
        h_left = column_height(left, head_font, det_font, col_w, gap)
        h_right = column_height(right, head_font, det_font, col_w, gap)
        if max(h_left, h_right) <= budget:
            break
    else:
        raise SystemExit(
            "columns do not fit: left=%d right=%d budget=%d"
            % (h_left, h_right, budget)
        )
    print("layout: headline %dpx detail %dpx gap %d | left %dpx right %dpx budget %dpx"
          % (head_size, det_size, gap, h_left, h_right, budget))

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # header band
    d.rectangle([0, 0, W, 132], fill=(10, 22, 38))
    d.line([(0, 132), (W, 132)], fill=GOLD, width=2)
    kicker = ImageFont.truetype(BOLD, 15)
    title = ImageFont.truetype(BOLD, 62)
    sub = ImageFont.truetype(REG, 16)
    d.text((28, 22), "THE WORLD IN ONE DAY  ·  SATURDAY", font=kicker, fill=GOLD)
    d.text((26, 44), "28 NOVEMBER 2026", font=title, fill=INK)
    d.text((28, 112), "35 stories, each verified against a dated source for this day",
           font=sub, fill=MUTED)

    # body panel
    d.rectangle([0, 132, W, 962], fill=PANEL)
    d.line([(512, 150), (512, 950)], fill=DIVIDER, width=1)
    draw_column(d, STORIES[:18], 28, body_top, 470, head_font, det_font, gap)
    draw_column(d, STORIES[18:], 526, body_top, 470, head_font, det_font, gap)

    # footer
    d.line([(0, 962), (W, 962)], fill=GOLD, width=2)
    foot = ImageFont.truetype(REG, 12)
    d.text((28, 974),
           "Every story above happened, or was first reported, on 28 November 2026.",
           font=foot, fill=MUTED)
    d.text((28, 994),
           "Claims are labelled CLAIM. Sources: AP · Reuters · AFP · Al Jazeera · BBC · Kyiv Independent",
           font=foot, fill=MUTED)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="entry.png")
    args = ap.parse_args()
    img = render()
    img.save(args.out, format="PNG")
    size = os.path.getsize(args.out)
    print("wrote %s  %dx%d  %d bytes" % (args.out, img.width, img.height, size))
    if size > 1048576:
        print("ERROR: over the 1 MiB limit", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

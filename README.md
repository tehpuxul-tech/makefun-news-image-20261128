# 28 November 2026 — The World in One Day

Entry for the make.fun bounty **news-image-20261128**: one image summing
up Saturday 28 November 2026's world news.

## The image

`entry.png` is a 1024×1024 poster: a two-column digest of **35 stories**,
each verified against a dated 28 November 2026 source. The day's biggest
threads lead: Russia's 162-drone night over Ukraine, the Abu Dhabi talks
ending without a deal, Houthi missiles intercepted over Saudi Arabia, the
MSF clinic strike in Gaza, Taiwan's elections and nuclear referendum,
Victoria's landslide, Spain's eve-of-vote polls, Black Friday's $13.1bn of
US online sales, and El Niño floods drowning Piura and Ecuador. Claims
that could not be independently verified are labelled **CLAIM** in the
image itself.

## Files

- `main.ts` — entrypoint. Validates the shipped `entry.png` (PNG magic,
  1024×1024, ≤ 1 MiB), prints the 35-story manifest, and copies the image
  to `$MAKEFUN_OUTPUT_DIR` (or `./out`). Node standard library only, no
  network, deterministic.
- `draw.py` — the renderer. Draws the poster with Pillow and the DejaVu
  fonts; run it to rebuild `entry.png` from the story list it carries.
- `entry.png` — the poster itself.
- `LICENSE` — MIT.

## Build

```sh
python3 draw.py            # rebuilds entry.png (deterministic)
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

Run `draw.py` twice and compare sha256 sums: the output is byte-identical.

## Verification

Every story was checked against a dated 28 November 2026 source before
it went on the poster (AP, Reuters, AFP, Al Jazeera, BBC, Kyiv
Independent, and others). Stories that turned out to belong to 27
November or earlier — the Blysk laser claim, Germany's budget vote, the
Kenya Mackenzie verdict, the Bithumb breach update, Team Cherry's
publishing label, the NHS winter survey — were dropped, not carried over.

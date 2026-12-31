# Treatment: the letter (Letter + Scrapbook, r3)

## Idea
A sealed envelope opens. The letter rises out of it and becomes the page you read. Words go from pale pencil to ink as you reach them. A few quiet keepsakes are taped along the way: real clips of the year's films, one typed note and one ink stamp. The letter leads and the scrapbook only supports it.

**The first 2 s:** an envelope "For [name]" with a wax seal, and "Scroll to open".

## Palette
| hex | role |
|---|---|
| #F4ECDC | paper |
| #1F2A44 | ink |
| #A8362A | wax and stamp (the one accent) |
| #F7EFCF | typed note |
| #24180F → #6B4A35 | desk (background) |

## Fonts
Self-hosted in site/fonts.
- **Fraunces:** body and stamp.
- **Caveat:** handwriting (greeting, captions, sign-off).
- **Special Elite:** the one typed note.

## Bans
- glows, particle bursts, bouncy easing, camera shake and blur-ins;
- zooms, floods, count-ups and ransom letters;
- corner labels;
- invented copy.

## Section table
| # | words | on screen | move (curve, time) | why |
|---|---|---|---|---|
| 1 | — | envelope, seal | flap opens rotateX 0→178° (apple hero 0.1,0.1,0.15,0.9, scroll p .03–.27) | the letter is a gift: open it |
| 2 | — | letter rises | rise (raylight settle), envelope drops (jitter accelerate), letter scales to page (inOut) | the letter becomes the page |
| 3 | P1 "look at how much I've been able to do" | 4 taped polaroids of her real films, muted clips that play once | settle 600 ms, delays 0/140/260/420 ms | shows the "how much" |
| 4 | P2 "making burdens feel lighter" | the typed note on tape | settle 600 ms | a line set apart to keep |
| 5 | P3 "Words genuinely fail me" | hand-drawn underline | draw tied to scroll (inOut) | her emphasis |
| 6 | P9 "darkness … a light to guide you home" | the room dims to .2, then lifts | tied to scroll | the words act it out |
| 7 | P11 "HAPPY NEW YEAR! 🥳🎉🎺" | red ink stamp | scale 1.06→1, 350 ms settle | the celebration, pressed once |
| 8 | sign-off | name, wax seal, "Read it again" | — | the ending |

Every word turns from pale to ink as you reach it (alpha .3→1, tied to scroll).

## Films
These are her real teasers in the polaroids:
- 960×540, about 6 s each, 146–472 KB, MP4 and WebM;
- poster images are 480 px;
- muted, playsinline, preload metadata;
- they play once at ≥60 % visible and pause off screen;
- reduced motion shows the poster, and a tap plays the clip.

No voiceover.

## Revision log
- **r1:** concepts A/B/C (Foundation, Letter, Pages).
- **r2:** copy rejected ("doesn't sound like me"); previews A–F built.
- **r3 (2026-12-31):** Letter + Scrapbook combined, restrained; her pasted letter verbatim.
  - The sheet slides under the pinned greeting, so there is no empty band.
  - Polaroids sit outside the paper at ≥1180 px.
  - Fonts self-hosted, small posters, favicon.
- **r4 (2026-12-31):** writing desk.
  - desk/template.html is this letter, made generic. desk/server.py serves site/ plus /desk on 127.0.0.1:8770 and builds site/letters/<id>/index.html from letter.json (readable with JS off).
  - Occasions change only the wax colour.
  - Blocks: paragraph (optional "dim the room"), typed note, photos or clips (uploads become 1200 px WebP or 8 s 960 px MP4 + WebM + poster; "From my films" uses site/films), stamp + emoji. There is also one underline phrase.
  - The New Year letter moved to letters/new-year-181267/; the old standalone page is in desk/trash.

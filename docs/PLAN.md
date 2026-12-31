# Thank-you letter site: plan r1 (2026-12-30), awaiting go

Stills: ../concepts/stills/{a-foundation,b-letter,c-pages}-1440.png (+ -390.png)

## Concepts
| | Concept | Technique | Text placement | Carrier |
|---|---|---|---|---|
| A | Foundation | lit three.js: generic laptop on a stone plinth, the year's films as bricks | centred above the object, framed from DOM rects | the laptop's screen light |
| B (recommended) | The Letter | real paper in CSS 3D (folds, thickness, shadow), polaroids, wax seal; ink fills word by word as you scroll | inside the sheet, centred; varies per section | the letter itself (camera = one world over the sheet) |
| C | Twelve Pages | editorial tear-off calendar, 2026 pages fall away, 1 Jan 2027 underneath | giant poster band at the bottom | the calendar pad |

## Palette / fonts (B)
paper #F4ECDC · ink #1F2A44 · wax red #A8362A. Fraunces (SOFT/WONK) display + body, Caveat for handwritten notes; signature = her real handwriting if provided.

## Sections (B)
| # | section | what is seen | what moves | skill + exact curve | film / 3D | why |
|---|---|---|---|---|---|---|
| 1 | Envelope | sealed envelope on a walnut desk, "For [Name]" in hand | scroll opens flap (rotateX 0 → −180°, hinge top), letter rises out; camera tilts 55° → 12° | apple hero cubic-bezier(0.1,0.1,0.15,0.9) as scrub ease over 150vh; higgsfield tiltDown | — | the promise: a letter for them |
| 2 | Words fail me | headline + first paragraph | words ink 22 % → 100 % as they cross 70 % → 45 % of viewport | caption-motion karaoke grey→ink, CSS animation-timeline: view(); readable with JS off (default full ink) | — | reading *is* the motion |
| 3 | Built on the Mac | 6 polaroids slide out from under the sheet: real posters | slide + rotate settle, staggers 0/90/170/260/340/450 ms; hover lift; tap opens film | raylight rl.settle cubic-bezier(0.25,1,0.5,1) 600 ms; hover M3 standard fastSpatial spring k1400 ζ0.9 (damping 67.3); tap → M3 PillToCard emphasized cubic-bezier(0.2,0,0,1) 500 ms via View Transitions | Film F1 | proof of what the Mac made possible |
| 4 | Dreaming bigger | the line "dreaming bigger has become my MO" | camera dollies into that line until it fills the screen | higgsfield dollyIn (steady, log-space, prompt-motion worldCam) scale 1 → 6 over 100vh | — | mindset shift shown as scale |
| 5 | Foundation | the polaroids drop and stack into a low wall under "a solid foundation…" | drop + land | jitter Slow down cubic-bezier(0.22,1,0.36,1) 700 ms, staggers 0/110/200/330/420/560 ms, once | — | her metaphor made literal |
| 6 | Favourite year | blind-embossed "2026" in the paper behind the text | emboss moves at 0.6× scroll | higgsfield parallax Plane | — | "one of my favourite years" |
| 7 | 1000× | NumberCard: "Everything you behold" → 1 → 1000× → "because you are in it" | count-up once on enter | scene-craft NumberCard, OUT cubic-bezier(0.16,1,0.3,1) 900 ms, tabular nums | — | the wish as a number |
| 8 | Prayers | P.S. lines: long life, prosperity, heart's desires, ease, lighter burdens, strength in storms | ink-in as §2; on "storms" desk light dims 0 → 25 % overlay, lifts on "(fewer storms)" | same ink system; overlay opacity scrub rl.inOut cubic-bezier(0.42,0,0.58,1) | — | movement explains: storm, then calm |
| 9 | Sign & seal | signature draws, wax seal presses "2027" | stroke-dashoffset scrub; seal film plays once in view; wax red floods from the seal into the final screen | rl.inOut; prompt-motion Flood via clip-path circle() scrub | Film F2 | the ending + new year |
| 10 | Happy New Year | "Happy New Year, [Name]." on wax red; replay button 44 px | — | — | — | clear ending (rule 12) |

## Films
F1 "Built on it", 20 s, 1920×1080 + 1080×1920, 30 fps, no VO, original code-synth score ~84 BPM, −14 LUFS, BT.709.
| time | on screen | what moves | in | why |
|---|---|---|---|---|
| 0–2.1 | empty desk, one polaroid slides in, develops cream → image | slide rl.settle, develop 1.4 s | — | promise: "Built on the Mac you got me." |
| 2.1–14.3 | real teasers develop in polaroids: Botome, WeShopAfrica, Skill Club, AfIMPP, FundVestor, Code & Cocktails (~2 s each, on beats) | each pushes the last off (jitter Natural cubic-bezier(0.65,0,0.35,1) 667 ms) | push | the year's work, true footage |
| 14.3–17.1 | camera pulls back: all six pinned around the letter | higgsfield dollyOut steady | dolly | becomes the page's world |
| 17.1–20 | "Thank you." inks in by hand, hold readSec | slow drift 1.00 → 1.03 | ink | ending |
Web: MP4 + WebM, poster from best frame (stills.py), sound off until play, play/pause, lazy-loaded.

F2 "Seal", 5 s, 1080×1080, 30 fps, lit 3D (@remotion/three): wax pool → brass stamp lowers (CRIT spring k300) → lifts → "2027" impressed → one light sweep → hold. Muted, plays once, poster for reduced motion, < 3 MB.

## Assets
Have: posters + teasers in ~/Desktop/devemy/public/films. Fonts Fraunces + Caveat (OFL). Score + paper SFX in code.
Need: recipient's name, her sign-off name, hosting choice, voice choice, the meaning of "i wouldn't have known what other", OK to show client films; optional: signature photo, real photo of the Mac on her desk, the month the Mac arrived.

## Revision log
- r2 (2026-12-30): copy rewritten in her own words (docs/COPY.md, rule in docs/CORRECTIONS.md). Three working scroll previews built: concepts/preview-a.html (3D foundation), preview-b.html (paper letter), preview-c.html (calendar, now 25 Dec 2026 → 6 Jan 2027 countdown, one of her lines per page). Scroll-through videos in concepts/videos/. Checked at 1440/390 (+840, 1024, 768, 360 for A), reduced motion, no console errors, no horizontal scroll. Fixes found in review: A text over 3D (now runtime framing from text + projected box), A bricks over screen (now towers), A fog on phones, B zoom line too big to grow / paper width jump / snap at the end, C lines stacked while fonts load, C binding over the back link.
- r3 (2026-12-30): she noted "you listed more than 3 concepts initially" (only 3 were listed; the stills folder holds 2 sizes each) and asked for 3 more with previews. Added D Blueprint (self-drawing house, callouts beside the parts), E Words fail me (kinetic marquee rows + reading band), F Scrapbook (cut paper on twos, ransom letters, stamp, sticker, crossed-out storm). Index now has 6 cards; A–C posters refreshed from the current previews (old B still had the rejected wording). Checked 1440/390 + reduced motion, no errors, no sideways scroll. Fixed in review: D drawing too small, E lines not masked, E rows sparse on phone, F ransom words split mid-word, F stamp/title cut off on phone.

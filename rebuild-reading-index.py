import re
import sys

# Manifest data, in manifest order: (slug, family, date, other_ai).
# date is YYYY-MM-DD, "2026-08" (month only), or None (undated).
# other_ai is 1 for the 28 other-AI writeups (manifest status "uncertain").
DATA = [
    ("alien-mechanics-pure-gen-theory", "Book", "2026-10-08", 0),
    ("the-big-paciphier-of-equilibrium-master-v5-6", "Book", "2026-10-08", 0),
    ("tonight-s-riffs-the-big-paciphier-rebuild-session", "Book", "2026-10-08", 1),
    ("pure-gen-theory-the-friction-addendum", "Book", "2026-10-10", 0),
    ("no-now-and-the-arc-of-time", "Book", "2026-10-13", 0),
    ("the-friction-gradient-and-the-tug-of-war", "Book", "2026-10-14", 0),
    ("bubble-tank-and-fractal-fuel", "Book", "2026-10-15", 0),
    ("harmony-and-the-fractal-stretcher", "Book", "2026-10-15", 0),
    ("the-cosmic-fractal-blueprint-merged-edition", "Book", "2026-10-15", 0),
    ("alien-mechanics-pure-gen-theory-blended-notes", "Book", "2026-10-16", 0),
    ("physics-in-alien-space-the-chapters-introduction-and-chapters-one-through-nine", "Book", "2026-10-16", 0),
    ("physics-in-alien-space-chapter-ten-the-vr-node-partial", "Book", "2026-10-16", 0),
    ("the-red-giant-and-the-gas-station", "Book", "2026-10-16", 0),
    ("eyes-centers-and-what-lives-before-reflection", "Book", "2026-10-17", 0),
    ("freedom-ai-a-candidate-for-chapter-ten", "Book", "2026-10-17", 0),
    ("stokes-flow-pi-and-closicity", "Book", "2026-10-18", 0),
    ("the-fractal-birth", "Book", "2026-10-18", 0),
    ("roundish-rules-the-sphere-rolling-note", "Book", "2026-10-20", 0),
    ("chats-are-valuable", "Book", "2026-10-21", 0),
    ("language-around-a-zero", "Book", "2026-10-21", 0),
    ("macro-diamond-and-the-fractal-vacuum", "Book", "2026-10-21", 0),
    ("no-now-as-motion", "Book", "2026-10-21", 0),
    ("rick-s-music-video-workflow", "Book", "2026-10-21", 0),
    ("take-a-ride-on-an-arc-of-dust-and-the-shedding-lines", "Book", "2026-10-21", 0),
    ("the-back-row-a-page-for-the-book", "Book", "2026-10-21", 0),
    ("the-boundary-between-all-no-onezies", "Book", "2026-10-21", 0),
    ("the-four-pairs-safety-lock", "Book", "2026-10-21", 0),
    ("the-maker-s-mark", "Book", "2026-10-21", 0),
    ("the-universe-is-a-speaker", "Book", "2026-10-21", 0),
    ("father-of-the-burdock-people-book-seed", "Book", "2026-10-22", 0),
    ("wordabet-a-book-of-circles", "Book", "2026-10-26", 0),
    ("the-ocean-of-pressure", "Book", "2026-10-27", 0),
    ("physics-in-alien-space-fourth-binding-frame-contents-and-binding-notes", "Book", "2026-10-28", 0),
    ("the-new-dictionary-book-one", "Dictionary", "2026-10-19", 0),
    ("the-new-dictionary-addendum-candidates-october-20", "Dictionary", "2026-10-20", 0),
    ("brainiac-flashcard-dictionary-addendum-a", "Dictionary", "2026-10-26", 0),
    ("gold-diamond-reactor-numbers-run", "Framework", "2026-11-14", 0),
    ("the-space-medium-spinning-gold-diamond-reactor-framework", "Framework", "2026-11-14", 0),
    ("gold-diamond-reactor-exhaust-and-sun-numbers", "Framework", "2026-11-15", 0),
    ("physical-re-gearing-specification-speed-advantage-ratio-sar-v5-1", "Framework", None, 1),
    ("system-architecture-compass-the-yo-yo-oscillation-model-unified", "Framework", None, 0),
    ("the-crypto-current-blueprint", "Other", "2026-09-30", 0),
    ("the-shift-from-corporate-utilities-to-the-alien-evolution", "Other", "2026-09-30", 0),
    ("unified-pulse-architecture-original-spec", "Other", "2026-09-30", 0),
    ("sweet-onion-and-pepper-butter", "Other", "2026-10-09", 0),
    ("centrifuge-reading-footnotes-from-mouse", "Other", "2026-10-10", 1),
    ("landing-gear-brief-corrected-version", "Other", "2026-10-14", 0),
    ("no-king-the-guard-footnotes", "Other", "2026-10-15", 1),
    ("add-on-the-harvested-spirit-story-material", "Other", "2026-10-16", 0),
    ("proposal-the-pure-gen-protocol-and-freedom-lottery", "Other", "2026-10-16", 0),
    ("the-gel-packed-node-pitch", "Other", "2026-10-16", 0),
    ("the-path-to-1-000-years-a-blueprint-for-universal-true-freedom", "Other", "2026-10-16", 0),
    ("the-round-ship-a-man-made-atom", "Other", "2026-10-16", 0),
    ("theories-working-session-document", "Other", "2026-10-16", 0),
    ("toy-model-plan-nested-voids-nonlocal-signaling-and-radiative-release", "Other", "2026-10-16", 0),
    ("the-deep-harvest-movie-concept", "Other", "2026-10-17", 0),
    ("vibration-glasses-an-evolution-tool", "Other", "2026-10-17", 0),
    ("rick-s-song-set-list-first-sketch", "Other", "2026-10-19", 1),
    ("the-matching-code-ballot-verification-proposal", "Other", "2026-10-19", 0),
    ("top-of-the-stairway-song-note", "Other", "2026-10-19", 0),
    ("mocing-campaign-first-piece-starter", "Other", "2026-10-22", 1),
    ("sister-s-portrait-custody-note", "Other", "2026-10-22", 1),
    ("the-burdock-run-an-event-sketch-offered-not-yet-chosen", "Other", "2026-10-22", 0),
    ("the-nonprofit-world-lottery-a-detailed-read", "Other", "2026-10-22", 0),
    ("moc-a-world-link-statement", "Other", "2026-10-24", 0),
    ("the-moc-bargain-people-are-the-value", "Other", "2026-10-27", 1),
    ("capture-of-atmospheres-concept-sheet", "Other", None, 0),
    ("parametric-ship-sizing-rick-s-design-rule-worked", "Other", None, 0),
    ("thermos-gravity-habitat-numbers-for-the-long-one", "Other", None, 0),
    ("latimer-universe-podcast-script", "Podcast script", "2026-10-16", 0),
    ("fluid-planck-theory-paper", "Standalone", "2026-08", 0),
    ("the-two-spirals", "Standalone", "2026-10-06", 0),
    ("the-bubble-maker-a-morning-s-cosmology", "Standalone", "2026-10-08", 0),
    ("breathing-atomic-fractal-design-notes", "Standalone", "2026-10-09", 0),
    ("little-red-dots-footnote-brief", "Standalone", "2026-10-09", 0),
    ("perspectives-and-babies", "Standalone", "2026-10-09", 0),
    ("the-light-loop-a-piece-of-the-sun-in-a-ball", "Standalone", "2026-10-09", 0),
    ("the-morning-gold-veins", "Standalone", "2026-10-09", 0),
    ("the-spiral-core-addition", "Standalone", "2026-10-09", 0),
    ("the-universe-as-a-thruster", "Standalone", "2026-10-09", 0),
    ("bright-centers-and-the-trapper-engine", "Standalone", "2026-10-10", 0),
    ("on-the-list-free-personal-ai-for-learning", "Standalone", "2026-10-10", 0),
    ("team-pulse-the-wave-starts-at-home", "Standalone", "2026-10-10", 0),
    ("the-library-link-and-the-vr-zoom", "Standalone", "2026-10-10", 0),
    ("the-universal-spinning-fluid-engine", "Standalone", "2026-10-10", 0),
    ("virtual-knick-knacks-the-snow-globe-picture", "Standalone", "2026-10-10", 0),
    ("wrinkles-and-the-still-point", "Standalone", "2026-10-10", 0),
    ("the-fractal-cmb-lines", "Standalone", "2026-10-14", 0),
    ("we-are-the-black-hole-and-the-photon-at-the-horizon", "Standalone", "2026-10-15", 0),
    ("a-quick-question-for-cosmologists-are-we-confusing-a-radius-with-an-edge", "Standalone", "2026-10-16", 0),
    ("cmb-perspective-saved-research-session", "Standalone", "2026-10-16", 1),
    ("dig-sideways-crater-mining-and-the-mars-water-race", "Standalone", "2026-10-16", 0),
    ("maps-compilation-crypto-current-and-unified-pulse-material", "Standalone", "2026-10-16", 1),
    ("mining-without-digging", "Standalone", "2026-10-16", 1),
    ("multiple-discovery-a-note-from-another-ai", "Standalone", "2026-10-16", 1),
    ("quantum-foam-as-micro-eddies", "Standalone", "2026-10-16", 1),
    ("radiant-heat-as-a-thread", "Standalone", "2026-10-16", 1),
    ("the-biomechanical-starship-nature-s-blueprint", "Standalone", "2026-10-16", 0),
    ("the-breathing-universe-a-scale-loop-cosmos", "Standalone", "2026-10-16", 1),
    ("the-bubble-pressure-universe", "Standalone", "2026-10-16", 0),
    ("the-equator-gateway-and-centerish", "Standalone", "2026-10-16", 0),
    ("the-expansion-valve", "Standalone", "2026-10-16", 1),
    ("the-gatekeepers-and-the-flashlight", "Standalone", "2026-10-16", 1),
    ("the-latimer-atmospheric-re-entry-and-braking-system", "Standalone", "2026-10-16", 0),
    ("the-neutrino-reread-a-smaller-trapped-space-disconnected", "Standalone", "2026-10-16", 0),
    ("the-oblong-spin-universe", "Standalone", "2026-10-16", 0),
    ("the-river-pillar-and-the-klein-bottle-current", "Standalone", "2026-10-16", 1),
    ("the-tesorex-fluid-dynamic-universe-core-principles", "Standalone", "2026-10-16", 0),
    ("the-ultimate-spin-battery", "Standalone", "2026-10-16", 1),
    ("the-yo-yo-modules-as-a-solar-microgrid-control-system", "Standalone", "2026-10-16", 1),
    ("afternoon-chain-eyes-to-the-proton-house", "Standalone", "2026-10-17", 1),
    ("chart-by-size-and-motion-draft-one", "Standalone", "2026-10-17", 0),
    ("evening-closing-chain-the-stubborn-atom-to-the-vibrating-wave", "Standalone", "2026-10-17", 0),
    ("eyes-want-four-two-perspectives-for-each-eye", "Standalone", "2026-10-17", 1),
    ("lunar-orbital-depot-the-solar-oberth-dive-and-ships-that-never-land", "Standalone", "2026-10-17", 0),
    ("snowball-to-chart-the-smallest-bubbles-own-the-rim", "Standalone", "2026-10-17", 0),
    ("latimer-universe-dark-matter-threading-google-doc", "Standalone", "2026-10-18", 1),
    ("vibrations-within-vibrations-short-note", "Standalone", "2026-10-18", 0),
    ("the-element-chart-turned-on-its-head", "Standalone", "2026-10-20", 0),
    ("the-three-doors-for-the-can-of-speed-and-the-speed-paint", "Standalone", "2026-10-20", 0),
    ("brainiac-circle-technical-writeup-other-ai", "Standalone", "2026-10-21", 1),
    ("harmony-the-song-the-echo-chamber-the-band-and-the-perfect-speaker", "Standalone", "2026-10-21", 0),
    ("keep-the-knowledge-moving-the-sister-writeup", "Standalone", "2026-10-21", 1),
    ("the-brainiac-three-days-of-building", "Standalone", "2026-10-21", 0),
    ("the-difference-between-inside-and-outside-other-ai-writeup", "Standalone", "2026-10-21", 1),
    ("the-math-and-english-bridge-the-brainiac-circle", "Standalone", "2026-10-21", 0),
    ("the-reciprocal-universe-other-ai-session", "Standalone", "2026-10-21", 1),
    ("deficit-macro-system", "Standalone", "2026-10-22", 0),
    ("governing-ai-and-the-new-social-security-the-quiet-way-in", "Standalone", "2026-10-22", 0),
    ("the-burdock-universe", "Standalone", "2026-10-22", 0),
    ("drag-and-drop-and-the-smarter-keyboard", "Standalone", "2026-10-23", 0),
    ("only-vibrations-voice-and-drum-note", "Standalone", "2026-10-23", 0),
    ("the-birth-of-eddies", "Standalone", "2026-10-23", 0),
    ("the-burdock-and-the-circle", "Standalone", "2026-10-23", 0),
    ("the-free-side-doors-doctrine-note", "Standalone", "2026-10-23", 0),
    ("time-as-separation", "Standalone", "2026-10-23", 0),
    ("brainiac-alphabet-degrees-and-directions", "Standalone", "2026-10-25", 0),
    ("brainiac-s-circle-word-shapes-and-sentence-circles", "Standalone", "2026-10-25", 0),
    ("chip-heat-chain-the-vertical-relay-note", "Standalone", "2026-10-25", 0),
    ("how-lines-and-colors-separate-the-words-in-brainiac-s-circle", "Standalone", "2026-10-25", 0),
    ("latitude-and-longitude-on-a-micro-scale-the-gps-alphabet", "Standalone", "2026-10-25", 0),
    ("brainiac-a-curiosity-based-learning-system", "Standalone", "2026-10-26", 0),
    ("gravity-through-permanent-eddies", "Standalone", "2026-10-26", 0),
    ("light-in-a-sphere-the-opposite-note", "Standalone", "2026-10-26", 0),
    ("gravity-shedding-planetary-pauses-and-the-river-refined-package", "Standalone", "2026-10-27", 0),
    ("gravity-shedding-as-the-carrier", "Standalone", "2026-10-27", 0),
    ("gyro-paver-vacuum-and-photon-idea-with-the-turn-around-addendum", "Standalone", "2026-10-29", 0),
    ("ocean-of-pressure-addendum-the-october-29-extension", "Standalone", "2026-10-29", 0),
    ("platform-friction-and-centralized-control", "Standalone", "2026-10-29", 0),
    ("two-spaces-all-vibrations", "Standalone", "2026-11-01", 0),
    ("elon-musk-micro-gps-and-chips-built-in-space", "Standalone", "2026-11-08", 0),
    ("space-the-only-thing-that-touches-everything", "Standalone", "2026-11-08", 0),
    ("brainiac-s-night-the-reactor-pictures-night", "Standalone", "2026-11-14", 1),
]

META_FAMILY = {
    "Book piece": "Book",
    "Dictionary": "Dictionary",
    "Framework": "Framework",
    "Other": "Other",
    "Podcast script": "Podcast script",
    "Standalone": "Standalone",
}

DOORS = [
    ("book", "Physics &amp; Science", ("Book", "Framework"), "asc"),
    ("dict", "The Dictionary", ("Dictionary",), "asc"),
    ("stories", "Stories &amp; Pieces", ("Standalone", "Other"), "desc"),
    ("transcripts", "Transcripts", ("Podcast script",), "asc"),
]

PER_PAGE = 13

COUNTER_SNIPPET = '<script> fetch("https://moc-arcade-default-rtdb.firebaseio.com/counters.json",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({"reading":{".sv":{"increment":1}}})}).catch(function(){}); </script>'

# The built file already resolves the opening hash to a layer by id
# (its startHash block); it only lacks a listener for hash taps while
# already on the page. Insert that listener after the startHash line.
HASH_LISTENER = ("  window.addEventListener('hashchange',function(){var h=(location.hash||'').replace('#','');"
                 "for(var k=0;k<layers.length;k++){if(layers[k].id===h){i=k;show(k);return;}}});\n")

DOOR_CSS = "  .door { text-align:center; font-size:1.35rem; margin:.7rem 0; width:100%; }\n"


def date_key(d):
    if d is None:
        return "9999-99-99"
    if len(d) == 7:
        return d + "-01"
    return d


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main():
    with open("reading.html", encoding="utf-8") as f:
        html = f.read()

    m = re.search(r"<main class=\"stack\">", html)
    if not m:
        fail("no main stack found")
    head, rest = html[:m.start()], html[m.start():]
    m2 = re.search(r"</main>", rest)
    if not m2:
        fail("no closing main found")
    stack, tail = rest[:m2.start()], rest[m2.start():]

    pat = re.compile(
        r'<div class="entry"><a href="readings/([^"]+)\.html">(.*?)</a>'
        r'<span class="meta">(.*?)</span></div>'
    )
    entries = []
    for mm in pat.finditer(stack):
        entries.append({"slug": mm.group(1), "title": mm.group(2), "meta": mm.group(3)})
    print("entries found:", len(entries))
    if len(entries) != 153:
        fail("expected 153 entries, found %d" % len(entries))

    by_slug = {}
    for (s, fam, d, o) in DATA:
        if s in by_slug:
            fail("duplicate slug in DATA: " + s)
        by_slug[s] = (fam, d, o)
    if len(by_slug) != 153:
        fail("DATA has %d slugs" % len(by_slug))
    slugs = {e["slug"] for e in entries}
    missing = [s for s in by_slug if s not in slugs]
    extra = [e["slug"] for e in entries if e["slug"] not in by_slug]
    if missing or extra:
        fail("slug mismatch missing=%r extra=%r" % (missing, extra))

    order = {s: i for i, (s, _, _, _) in enumerate(DATA)}
    for e in entries:
        fam, d, o = by_slug[e["slug"]]
        fam_meta = re.split(r"\s*(?:&middot;|\u00b7)\s*", e["meta"])[0]
        if META_FAMILY.get(fam_meta) != fam:
            fail("family mismatch for %s: meta %r vs manifest %s" % (e["slug"], fam_meta, fam))
        e["family"] = fam
        e["date"] = d
        e["other"] = o
        e["order"] = order[e["slug"]]
    other_count = sum(e["other"] for e in entries)
    print("other-AI count:", other_count)
    if other_count != 28:
        fail("expected 28 other-AI writeups")

    entry_by_slug = {e["slug"]: e for e in entries}

    def render_entry(e):
        title = e["title"]
        if e["other"]:
            title = title + " (other AI writeup)"
        return ('<div class="entry"><a href="readings/%s.html">%s</a>'
                '<span class="meta">%s</span></div>') % (e["slug"], title, e["meta"])

    doors_html = "\n".join(
        '    <div class="door"><a href="#%s1">%s</a></div>' % (prefix, heading)
        for (prefix, heading, _, _) in DOORS
    )
    p1 = (
        '  <section class="layer active" id="p1">\n'
        '    <div class="roomhead">MOCGOOGLE.COM</div>\n'
        '    <h1>Reading</h1>\n'
        '    <p class="roomline">Every writing in the store, all of it free: tap a name and read it right here, one page at a time.</p>\n'
        + doors_html + '\n'
        '    <div class="back"><a href="index.html">Back to Main Box</a></div>\n'
        '  </section>'
    )

    layer_html = []
    total_layers = 1
    for (prefix, heading, fams, direction) in DOORS:
        members = [entry_by_slug[s] for (s, fam, _, _) in DATA if fam in fams]
        dated = [e for e in members if e["date"] is not None]
        undated = [e for e in members if e["date"] is None]
        dated.sort(key=lambda e: date_key(e["date"]), reverse=(direction == "desc"))
        ordered = dated + undated
        print(heading, len(ordered), "first:", ordered[0]["slug"], "last:", ordered[-1]["slug"])
        if not ordered:
            fail("empty group " + heading)
        for i in range(0, len(ordered), PER_PAGE):
            chunk = ordered[i:i + PER_PAGE]
            lid = "%s%d" % (prefix, i // PER_PAGE + 1)
            parts = ['  <section class="layer" id="%s">' % lid,
                     '    <h2>%s</h2>' % heading]
            for e in chunk:
                parts.append("    " + render_entry(e))
            if i + PER_PAGE >= len(ordered):
                parts.append('    <div class="back"><a href="#p1">Back to the kinds</a></div>')
            parts.append("  </section>")
            layer_html.append("\n".join(parts))
            total_layers += 1
    print("total layers:", total_layers)

    if "</style>" not in head:
        fail("no </style> in head")
    head = head.replace("</style>", DOOR_CSS + "</style>", 1)

    hash_pat = re.compile(r"if\(startHash\)\{[^\n]*\n")
    tail2, n_sub = hash_pat.subn(lambda m: m.group(0) + HASH_LISTENER, tail, count=1)
    if n_sub != 1:
        fail("startHash line not found in script")
    tail = tail2

    if "counters.json" in tail:
        fail("reading.html already counts room openings")
    if "</body>" not in tail:
        fail("no </body> in tail")
    tail = tail.replace("</body>", COUNTER_SNIPPET + "\n</body>", 1)

    new_html = head + '<main class="stack">\n' + p1 + "\n" + "\n".join(layer_html) + "\n" + tail
    with open("reading.html", "w", encoding="utf-8") as f:
        f.write(new_html)
    print("reading.html rebuilt OK")


if __name__ == "__main__":
    main()

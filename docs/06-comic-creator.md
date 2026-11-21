# 06 · Comic Creator (Automatic Pages from Stories, Script & Media)

> Product behaviour. Exact models and algorithms: `docs/domain/09-comics.md` (read before coding). Decisions: ADR-0006, ADR-0013.
> Slices (after the whole novel phase): 014 (adaptation script & visual matching), 015 (auto layout, lettering & canvas editor), 016 (exports & webtoon).

## 1. Principle: automatic first, hand fixes second
The author **does not arrange panels by hand**. The studio turns chosen scenes into a **comic script**, picks matching artwork from galleries (aware of story time, outfits and faces), lays out pages, places balloons, and fits the lettering. The author then adjusts anything and **locks** it; re-running the automatic steps never touches locked items.

## 2. Steps
1. **Choose source:** a comic series (a Work of kind *comic series*) → new issue → pick finalized scenes (or passages inside them) in reading order. Revised scenes allowed with a toggle.
2. **Adaptation script** (editable table, also exportable as a standard comic script "PAGE 1 / PANEL 1 / CAPTION / MAYA: …"):
   - One row per **beat** (future panel): kind (establishing, action, dialogue, reaction, reveal, transition, splash, insert), description (art direction), shot size, location, story time, characters with their look and expression, mood, importance (1–5), "page-turn reveal", "new page".
   - Lines under each beat: speech, thought, shout, whisper, caption, SFX, with speakers.
   - Built automatically from the prose (dialogue marks, quotes, names/aliases of the scene's cast, Hindi and English speech verbs); rows needing attention are flagged ("Who speaks?").
   - **Drift warning** if the source prose changes later, with per-source re-extract.
3. **Visual matching:** for each beat the studio picks art in this order: the scene's `panel-ready`/storyboard images → other scene images → images of the focus character **in the look they wear at that moment** (preferring images with their face marked and a matching mood tag) → the location's images for that period → otherwise a "needs art" card showing the art brief. Each choice says why ("Scene gallery, tagged panel-ready").
4. **Auto layout:** pages built from a template library (splash, duos, trios, grids, tiers) so important beats get bigger panels, image shapes fit their panels, text isn't crammed, establishing shots get wide panels, and **page-turn reveals land at the top of an even page**. Western (left-to-right) and manga (right-to-left) reading.
5. **Balloons & lettering:** balloons placed in reading order, avoiding faces; tails point at the speaker's face; text is fitted by the **server** with the same fonts the canvas uses (English + Devanagari), so what you see is exactly what exports.
6. **Canvas editor:** page strip; switch template (unlocked panels reflow); drag art from the library; pan/zoom crops; split/merge panels; move/resize balloons and tails; edit text; lock panels/pages/balloons.
7. **Export:** 300 DPI PDF, CBZ, PNG pages, vertical **Webtoon** strips. Panels using "reference only" art block export with a list.

## 3. Comics as storyboards later
The same adaptation script (beats with shot sizes, looks, moods, art) is the storyboard layer for films (`docs/domain/10-film-reserved.md`). Nothing is redone.

# Guide 04 · Testing Rules & the Golden Universe ("Aryavarta")

## 1. What every slice must test
| Area | Minimum tests |
|---|---|
| Every model | Constraints (unique, check, exactly-one-of) raise as expected; factory builds a valid row. |
| Every service | Happy path; each domain error code it can raise; same-project check; revision conflict (if revisioned). |
| Every endpoint | 401 anonymous; 404 non-member; allowed role succeeds; one denied role gets 403; validation error shape; list query count bound. |
| Every rule/algorithm in `docs/domain/*` | One test per bullet/row of the rule, including each safeguard. Golden-universe expectations (§4) where listed. |
| Every user story | ≥ 1 Playwright E2E using the golden universe; `axe` check on new screens. |
| Devanagari | Word count, search, export, lettering paths each get a Hindi fixture. |

Naming: `test_<unit>_<behaviour>` (e.g. `test_min_travel_inherits_city_routes`). One assert-concept per test.

## 2. Two ways to load the golden universe
- **Python builder** `apps/api/core/tests/golden.py::build_golden_universe(owner) -> GoldenRefs` creates everything below **through services** (not raw ORM), so it also tests the services. `GoldenRefs` gives named handles (`refs.maya`, `refs.ev["EV_S2"]`, …).
- **Management command** `python manage.py seed_golden --owner <email>` (and `just seed-golden`) for E2E and demos.
Each slice extends the builder only with the parts its features need (the sections below say which slice). Earlier expectations must keep passing.

## 3. Golden universe content

### 3.1 Universe & works (Slice 002)
- Universe **Aryavarta** (`slug: aryavarta`, default language `en`).
- Series **The Brass Compass Cycle**.
- Work 1 **The Brass Compass** (novel, series position 1, target 80,000 words):
  - Part One "The Valley": Ch 1 "The Observatory" → S1 **Arrival**, S2 **The Telescope**; Ch 2 "The Harbor" → S3 **The Docks**, S4 **Night Archive**.
  - Part Two "The Market": Ch 3 "Thieves" → S5 **Market Chase**, S6 **The Ledger**; Ch 4 "Farewells" → S7 **Old Wounds** (`is_flashback = true`), S8 **Departure**.
  - Front matter: dedication "For everyone who keeps a map in their pocket." Back matter: appendix "A Note on Aryavarta's Calendar".
- Work 2 **Night at Port Samudra** (short story) → S9 **बंदरगाह की रात** (no chapter), Hindi prose (§3.6).
- Work 3 **Tales of Aryavarta** (anthology) containing Work 2.

### 3.2 Story Bible (Slices 004–005)
| Kind | Entries |
|---|---|
| Characters | **Maya Rao** (protagonist, aliases ["Maya"]), **Aarav Sen** (deuteragonist, ["Aarav"]), **Ravi Kumar** (antagonist, ["Ravi"]), **Meera** (supporting), **Old Bansi** (minor, ["Bansi"]) |
| Locations (tree) | Aryavarta (world) › Northern Valley (region) › Devgarh (city) › Old Observatory (building) › {Telescope Dome (room), Underground Archive (room)}; Devgarh › Brass Market (district); Northern Valley › Cedar Ridge Pass (landmark); Aryavarta › Port Samudra (city) › Harbor Warehouse (building); Aryavarta › **The Monsoon Queen** (vehicle, `is_mobile = true`) |
| Routes | Devgarh ↔ Port Samudra car **360** · Devgarh ↔ Port Samudra foot 20160 · Devgarh ↔ Cedar Ridge Pass horse **240** · Cedar Ridge Pass ↔ Port Samudra horse **600** |
| Items | **Brass Compass** (unique), **Stolen Ledger** (unique), **Lantern** (not unique) |
| Faction | **Skyward Guild** (Maya `member_of`, Aarav `member_of`, Meera `leads`) |
| Relationships | Old Bansi `parent_of` Meera; Maya `friend_of` Aarav (plus the faction relations above) |
| Looks (Maya) | "Blue coat" (outfit), "Rain-soaked blue coat" (outfit) |
| Custom type (Slice 004) | **Spell** with fields `incantation` (text), `difficulty` (select: easy/hard/forbidden); entry "Star-Binding" (difficulty hard) |
| Slice 005 | Species "Human"; Culture "Valley Folk" (language "Old Valley Tongue" with glossary term "dhruva — the guiding star"); Magic system "Star-Binding Craft" (rules: 2 items) |

### 3.3 Calendar (Slice 007)
Primary calendar **Story Days** (`tick_offset = 0`, default presets). `tick(day, minute) = (day - 1) * 1440 + minute`. Day 1 = 0, Day 2 = 1440, Day 3 = 2880, Day 4 = 4320, Day 5 = 5760, Day 6 = 7200.

### 3.4 Events (Slice 007)
| Key | Title | Scene / role | Time input | Ticks `[start, end)` | Location | Participants | Items |
|---|---|---|---|---|---|---|---|
| EV_MAYA_BIRTH | Maya is born | — (`birth`) | day, Day −6204 | [−8935200, −8933760) | Devgarh | Maya present, `born` | |
| EV_S7 | Old Wounds | S7 primary | time_of_day Day 1 night | [1320, 1800) | Devgarh | Maya pov | |
| EV_M1 | Meera is hurt | off-screen | exact Day 2 10:00, 30 min | [2040, 2070) | Brass Market | Meera present, tags `["injured:left_arm"]` | |
| EV_B1 | Bansi sails | off-screen | exact Day 2 10:00, 60 min | [2040, 2100) | The Monsoon Queen | Old Bansi present | |
| EV_M2 | Meera reports to the Guild | off-screen | exact Day 2 11:00, 30 min | [2100, 2130) | Brass Market | Meera present, tags `["wet"]` | |
| EV_B2 | Bansi at the harbor | off-screen | exact Day 2 11:10, 20 min | [2110, 2130) | Port Samudra | Old Bansi present | |
| EV_S6 | The Ledger | S6 primary | time_of_day Day 2 evening | [2580, 2760) | Underground Archive | Ravi pov | Stolen Ledger present, holder Ravi |
| EV_S1 | Arrival | S1 primary | time_of_day Day 3 morning | [3420, 3600) | Telescope Dome | Maya pov, look "Blue coat" | |
| EV_BREAD | Maya buys bread | off-screen | exact Day 3 09:30, 30 min | [3450, 3480) | Devgarh | Maya present | |
| EV_S2 | The Telescope | S2 primary | time_of_day Day 3 evening | [4020, 4200) | Old Observatory | Maya pov, Aarav **mentioned** | Lantern present |
| EV_S3 | The Docks | S3 primary | time_of_day Day 3 evening | [4020, 4200) | Harbor Warehouse | Meera pov, Maya present | Lantern present |
| EV_A1 | Aarav camps at the pass | off-screen | exact Day 4 09:00, 60 min | [4860, 4920) | Cedar Ridge Pass | Aarav present | |
| EV_A2 | Aarav reaches the harbor | off-screen | exact Day 4 11:00, 30 min | [4980, 5010) | Port Samudra | Aarav present | |
| EV_S5 | Market Chase | S5 primary | time_of_day Day 4 afternoon | [5220, 5460) | Brass Market | Maya pov, look "Rain-soaked blue coat" | Brass Compass present, holder Maya |
| EV_A3 | Aarav takes the compass | off-screen | exact Day 4 16:00, 60 min | [5280, 5340) | Harbor Warehouse | Aarav present | Brass Compass present, holder Aarav |
| EV_R1 | Ravi falls from the tower | off-screen (`death`) | exact Day 5 12:00, 30 min | [6480, 6510) | Old Observatory | Ravi present, `dies` | |
| EV_S8 | Departure | S8 primary | time_of_day Day 6 morning | [7740, 7920) | Port Samudra | Maya pov, Ravi present | |
S4 and S9 have **no** timeline event (tests the "missing timeline slot" filter).

### 3.5 Knowledge & threads (Slice 010)
- Secret **"Ravi is the thief"** (subject Ravi): Aarav `acts_on` at EV_A2; Aarav `learns` at EV_A3; Maya `learns` at EV_S8. Reader reveal `full` at S6.
- Thread **"The locked drawer"** (chekhov, open): setup at S2, no payoff.

### 3.6 Hindi scene S9 (Slices 003, 011, 014)
```text
मीरा बंदरगाह पर खड़ी थी। हवा में नमक की गंध थी।
“चलो, घर चलें,” मीरा ने कहा।
```
`content_json`: paragraph 1 plain; paragraph 2 with `dialogue` mark (speaker = Meera) over `“चलो, घर चलें,”`. Expected word count: **17** — line 1 has 11 words (मीरा · बंदरगाह · पर · खड़ी · थी · हवा · में · नमक · की · गंध · थी), line 2 has 6 (चलो · घर · चलें · मीरा · ने · कहा).

### 3.7 Media (Slice 006)
Three generated PNG fixtures (solid colours with text, made by Pillow in the test): `maya-portrait.png` (portrait, attached to Maya as primary, region `face` for Maya at x .35 y .15 w .3 h .3), `devgarh-dusk.png` (landscape, Devgarh, tag `establishing`), `s2-panel.png` (scene S2, tag `panel-ready`). One PDF `valley-research.pdf` attached to a Note.

### 3.8 Map (Slice 009)
World map image `aryavarta-map.png`; pins: Devgarh (0.30, 0.30), Cedar Ridge Pass (0.50, 0.40), Port Samudra (0.70, 0.60).

## 4. Golden expectations
### 4.1 Continuity after Slice 008 (exactly these, nothing else)
| # | Rule | Severity | Subject | Event A | Event B |
|---|---|---|---|---|---|
| 1 | location_overlap | error | Maya | EV_S2 | EV_S3 |
| 2 | impossible_travel | error | Aarav | EV_A1 | EV_A2 (required 600, actual 60) |
| 3 | lifespan_violation | error | Ravi | EV_S8 | EV_R1 |
| 4 | unique_item_overlap | error | Brass Compass | EV_S5 | EV_A3 (reasons: location, holder) |
| 5 | chronology_order | info | — | EV_S6 | EV_S5 |
| 6 | state_continuity | warning | Meera | EV_M1 | EV_M2 |
Summary: **4 errors · 1 warning · 1 info**. After Slice 010 add: `knowledge_order` warning, Aarav, EV_A2 → **4 · 2 · 1**.

**Proven safeguards (must produce nothing):** Maya at Telescope Dome vs Devgarh (EV_S1/EV_BREAD, containment); Aarav mentioned in EV_S2; Lantern (not unique) in two places; S7 flashback; Ravi Underground Archive → Old Observatory (containment); Old Bansi on the mobile ship (EV_B1 → EV_B2); Maya's birth event itself.

**Fix-and-resolve E2E:** in scene S3, change Maya from *present* to *mentioned* → conflict 1 becomes `resolved`; the badge shows **3 errors · 1 warning · 1 info**. (Do not "fix" it by moving S3 to Day 3 · Night: that would create a new impossible-travel error for Maya, because Old Observatory → Harbor Warehouse needs 360 minutes.)

### 4.2 World state (Slice 009)
| Query | Expected |
|---|---|
| Maya at 3420 | location Telescope Dome, status `at`; age 17; alive true; look "Blue coat"; items none |
| Brass Compass holder at 5250 | Maya |
| Brass Compass holder at 5300 | Aarav |
| Aarav at 5000 | Port Samudra, `at` |
| Aarav at 5100 | Port Samudra, `last_seen` |
| Meera at 2110 | state_tags `["wet"]` |
| Ravi at 7800 | alive false |
| Map positions at 3420 | Maya on pin Devgarh (via Telescope Dome → Old Observatory → Devgarh) |
| Scene context S5 | Maya: Brass Market, look "Rain-soaked blue coat", carries Brass Compass; changes since her previous POV scene (S2): location Old Observatory → Brass Market, look "Blue coat" → "Rain-soaked blue coat", gained Brass Compass |

### 4.3 Other expectations
- Word counts: S9 = 17 (§3.6). Reading order of Work 1 = S1…S8.
- Thread report: "The locked drawer" listed as unpaid setup.
- Comic extractor on S2 + S3 (Slice 014) — fixture prose and expected beats are added by Slice 014 in `comics/tests/fixtures/` and referenced here.

## 5. Scale test (Slices 008 and 011)
`python manage.py seed_scale --works 15 --words 2000000 --characters 1500 --locations 3000 --events 20000 --images 10000 --fake-media` (images are 1×1 px placeholders). Budgets measured in CI (`validation.md`):
| Measure | Budget |
|---|---|
| Binder tree for a 300-scene work | < 300 ms API |
| Entity search `q=ma` | < 150 ms |
| Incremental continuity, 1 character with 500 events | < 50 ms |
| Full continuity, 20,000 events (background job) | < 15 s |
| Timeline lanes, 10 characters, 1 story year window | < 400 ms |
| Folder export (no media) | < 60 s |

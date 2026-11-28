# Zilan worklog addendum - UI overhaul (component system, story, teacher data entry)

Owner: Zilan (frontend only). Same branch: `feat/zilan-gamification`. Main worklog: `docs/worklogs/zilan.md`.

## Goals (user request)
1. Everything component-based, no one-off HTML/CSS
2. UI touches that fit Kiko and the gamification story, including flows planned for later (shown as previews)
3. Define the fields a teacher uses to enter student data
4. Different wording and limits for ContentTwin items in the student and teacher portals
5. A new color theme that does not look "AI generated"

## What changed
### Design system (`src/ui`, 14 components, each with its own css)
Button, Card, Tag, ProgressBar, Stat, PageHeader, StatusMessage, Stepper, AchievementBadge, PreviewCard, CountUp, Icon, form fields (TextField, NumberField, SelectField, ChipGroup).
- Pages only compose these; raw `.btn` / `.card` classes are gone
- `PageHeader` owns the single h1 of each page; `StatusMessage` is the one place for loading/error/empty/info/success
- Meaning is always carried by text, icons are decorative

### Theme (`src/styles/tokens.css`)
- Student "Baros" theme: warm paper, purple ink, sunny accent, chunky 2px outlines and hard shadows (sticker look), no gradients on surfaces, no glass, no neon
- Teacher theme (`data-theme="teacher"`): cool paper, blue ink, thinner lines; same components, calmer feel
- Palette was picked from the mascot (purple, blue wing, cream belly); contrast checked by axe on every page

### Student story and flows
- Sidebar: Ana Sayfa, Gezegenim, Görevlerim, Rozetlerim, Sana Önerilenler
- Home: Kiko speech bubble, progress bars (independent / assisted / Kiko energy from `kiko_state.energy_level`), next mission
- Gezegenim: original planet art + numbered journey stations with a dotted trail
- Görevlerim: mission brief (story), 4-step quest stepper tied to the simulation state, chat, celebration card (score count-up, new badge, next actions)
- Rozetlerim: badges derived only from StudentTwin zone progress; extra badges are previews
- Preview (vision) items, always labelled "Önizleme · yakında": daily streak, Kiko costumes, two future badges, teacher decision buttons

### Teacher data entry (`Öğrenci Profilleri`)
Fields (map to `StudentTwin.learning_profile`): name (2-40), grade (5-8), attention span (2-20 min), preferred formats (>=1), strengths (max 3), challenges (max 3), all from fixed option lists.
- Scores/mastery are NOT enterable: they come only from student tasks (human-in-the-loop rule)
- The form validates and builds a draft; it is not saved (no endpoint in the locked contract)

### ContentTwin: two audiences, two rule sets (`features/content/policy.ts`, `labels.ts`)
| | Student | Teacher |
|---|---|---|
| Items | only duration <= attention span, max 3, sorted by score | all, with "shown / hidden" tag |
| Wording | "Neden sana önerdik?", "Dene ve gör", "Takıldığın konuya uygun" | "Sistem gerekçesi", "Etkileşimli simülasyon", "Aktif yanılgı eşleşmesi" |
| Data shown | title, time, format, level, short why | + content_id, source, link host, target misconception, score, checks (duration, https, misconception match) |

## CROSS_TEAM_REQUESTs
- Zeynep: endpoint + contract for creating/updating a student profile (fields above) so the teacher form can save
- Zeynep/Gizem: expose source verification date and `needs_human_review` on ContentTwin (AGENTS.md requires them in seeds); the teacher content view will show them. Not added to the UI now because the locked ContentTwin has no such fields
- Zeynep: XP/streak/badge data (if wanted) must come from the contract; today badges are derived from zone progress and the rest are previews
- Zeynep: `POST /api/teacher/...` decision endpoint if the "Kanıtı onayla / Daha fazla kanıt iste" buttons should become real

## Verification
- `npx tsc -b`, `npm run lint`: clean
- `npm test`: 70 passed (policy, badges, quest steps, profile validation, UI kit, student/teacher content, profile form)
- `npm run build`: pass
- `npm run test:e2e`: 50 passed (every page of both portals at 360/768/1024/1440 px: one h1, no overflow, axe 0 violations, no console errors; keyboard-only task; reduced motion; 44 px targets; quest flow; badges; theme difference; teacher form and content rules)
- Screenshot review at 1200 and 360 px

## Known limits
- Only the MSW mock was exercised (no real backend yet)
- Mascot has a single pose; moods use motion + badge + label
- Mascot image license must be confirmed before a public demo
- Axe only, no manual screen-reader pass

## Theme change: "Kiko's world" as an Excalidraw board (product owner request)

The notebook/cover look was replaced by a hand-drawn whiteboard look in the style of Excalidraw. Decision recap: UI in Excalidraw style + a `.excalidraw` design file (hybrid), controlled layout (no free-form canvas), new color palette.

- Palette (Excalidraw pen colors): ink `#1e1e1e`, Kiko violet `#6741d9`, highlighter yellow `#ffd43b`, blue `#1971c2` for the teacher board, pastel fills for status. White canvas with a dot grid. Notebook cover/margin/tape removed
- Hand-drawn lines: `src/styles/sketch.css` redraws each element's border on a `::before` layer through an SVG displacement filter (`SketchDefs`), so only the line wobbles, never the text. Student board uses a lively filter, teacher board a calmer one
- Font: Virgil (Excalidraw's hand font) bundled locally in `src/assets/fonts` for headings, Kiko's speech and notes. Excalifont was rejected because it has no g-breve, s-cedilla or dotted capital I. LICENSE NOTE: no font-specific license file ships next to Virgil (it lives in the MIT-licensed Excalidraw repo); confirm before a public release. See `src/assets/fonts/NOTICE.md`
- Names: student "Keşif Tahtası", teacher "Gözlem Tahtası"
- Design source: `apps/web/design/kiko-world.excalidraw` (Baros map, Kiko reaction table, student flow, teacher flow, palette, landing wireframe). Generated and structure-checked; not yet opened in the Excalidraw app itself
- Tests: theme e2e now checks different pen colors and the Virgil/dotted-canvas look

Known: overflow:hidden/auto containers cannot host the wobbly ::before border (it gets clipped); the chat log keeps a plain border and the Baros station cards no longer clip their fog.

## Theme and product change: Kiko's universe (product owner request)

Decisions (confirmed): either key opens a planet door and the seal records how (silver = guided, gold = independent); treasure = one simulation question, reward = discovery card; content completion = Kiko-guided 3 steps + mini check; other units shown as locked "yakında" planets.

- Theme: the Excalidraw look was dropped. Warm "Masal" palette taken from the mascot (purple, peach, wing blue), Baloo 2 + Nunito (SIL OFL, bundled, full Turkish glyphs). The deep-space look exists only on the universe map. Removed: sketch layer, Virgil, temporary look switcher
- New student IA: Ana Sayfa, Evren, Görevlerim, Koleksiyonum, Sana Önerilenler. Routes: `#/ogrenci/evren`, `#/ogrenci/gezegen/baros`, `#/ogrenci/gezegen/baros/rehber` (pure resolver in `features/navigation/studentRoutes.ts`)
- Domain (pure, tested): `features/universe/{planets,state,treasures,guide,guideProgress}.ts`
- UI: UniversePage, PlanetPage (door, keys, chests, zones), GuidedPath, SealBadge, Collection page, "Sandık açıldı!" completion
- Spec: `apps/web/design/universe-spec.md`
- AGENTS.md rule kept and tested: the guide key never raises the independent score

CROSS_TEAM_REQUESTs: unit catalog and completion rule, guided-progress endpoint (teacher cannot see silver seals yet), chest scenarios per misconception, guide scripts and mini questions as content data.

Verification: `npm test` 99 passed, `npx tsc -b` and `npm run lint` clean, `npm run test:e2e` 62 passed (all pages of both portals at 360/768/1024/1440 px: axe, overflow, console; new universe flows).

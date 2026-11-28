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

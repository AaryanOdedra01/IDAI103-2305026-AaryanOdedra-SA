# ArtRestorer AI — Master Creative, UX & Technical Specification

## Project Context
- **Product:** ArtRestorer AI — generative AI-powered cultural heritage, historical research, and digital conservation platform
- **Developer:** Aaryan Odedra · IBCP Year 1 · CRS: Artificial Intelligence · Course: Generative AI · Summative Assessment (60 marks)
- **Positioning:** Commissioned-museum digital product (think a private conservation reading room inside the Louvre's C2RMF paired with a printed exhibition catalogue from The Met) — never a generic SaaS/AI dashboard.
- **Core Epistemic Principle:** Every output, annotation, and comparison must visually and textually separate **Documented Historical Fact**, **Speculative AI Reconstruction**, and **Conservation Uncertainty / Limitation**. Never present generated ideas or simulated previews as authenticated restorations.
- **Technical Stack:** Python, Streamlit 1.68, custom CSS/HTML, local inline SVG, Pillow, Altair/native charts, `requests`, GitHub, Streamlit Community Cloud.

---

## 1. Creative Concept & Navigation Architecture

### Concept: "The Conservation Folio"
Every screen reads like turning thick cotton-rag exhibition plates inside a monograph bound in oxblood linen and stamped with muted bronze rules. Asymmetry, generous negative space, crisp museum wall-placard labels, and quiet precision replace card-grid clutter.

### Key Architectural Decision: Two-Tier Museum Wayfinding (5 Wings → 9 Galleries)
Placing 9 full page labels in a single horizontal navbar causes wrapping, truncation, and crowding on laptops and tablets. Instead, organize all 9 required pages inside **5 airy top-level Wings** in the masthead, with a refined secondary hairline room-selector appearing only inside multi-room wings:
1. **Grand Gallery** → Page 1: Home / The Grand Gallery
2. **Atelier** → Page 2: Restoration Studio | Page 3: AI Conservation Assistant
3. **Archive** → Page 4: Interactive Art Archive | Page 5: Restoration Comparison
4. **Research** → Page 6: Conservation Journal | Page 7: Research Library
5. **Lab & Info** → Page 8: AI Validation Laboratory | Page 9: About the Project

*Why:* Every single one of the 9 pages remains one or two obvious clicks away (and deep-linkable via `st.query_params`), while the masthead stays dignified, single-row, and uncrowded down to ~960px. On narrow tablets/mobile, the masthead stacks cleanly into logo + compact horizontal-scroll pill strip with zero overlap or clipping.

---

## 2. Exact Color Palette & Semantic Roles

Use CSS custom properties locked to a warm archival light palette via `.streamlit/config.toml` (`base = "light"`). Never allow browser dark-mode overrides to invert text/surfaces unpredictably.

| Token | Name | HEX | Intended Role |
|---|---|---|---|
| `--canvas` | Aged Warm Ivory | `#F7F3EA` | Primary page background (never sterile `#FFFFFF`) |
| `--vellum` | Soft Vellum | `#EFE8D8` | Secondary panels, form housings, inset reading areas |
| `--travertine` | Warm Travertine | `#E4DAC4` | Recessed surfaces, code/prompt plates, subtle hover tints |
| `--rule` | Limestone Hairline | `#D2C7B0` | 1px archival borders, dividers, table rules |
| `--ink` | Obsidian Ink | `#1F1B18` | Primary body copy, headings (very high contrast on ivory) |
| `--ink-muted` | Charcoal Sepia | `#4F4740` | Captions, metadata, plaque subtext, labels (meets WCAG AA+) |
| `--oxblood` | Deep Oxblood | `#5E1922` | Brand wordmark accent, primary CTAs, active indicators |
| `--oxblood-dark` | Burgundy Velvet | `#3E1016` | CTA hover, dark exhibition accents |
| `--noir` | Exhibition Charcoal | `#1A1513` | Hero spotlight band, dark frame mattes, inverted callouts |
| `--gold` | Antique Gold | `#B8934A` | Ornamental SVG rules, frame inlays, highlights ON `--noir`/`--oxblood-dark` ONLY |
| `--bronze-text` | Darkened Bronze | `#76581B` | Gold-family text/links/labels ON light ivory/vellum surfaces (contrast-safe) |
| `--olive` | Veronese Olive | `#43513E` | Epistemic status: **Documented / Verified Historical Fact** |
| `--olive-tint` | Olive Wash | `#E8ECE4` | Subtle background wash for documented-fact callouts |
| `--sienna` | Sienna Ochre | `#8A4B22` | Epistemic status: **Speculative Reconstruction / Hypothesis** |
| `--sienna-tint` | Ochre Wash | `#F4EAE1` | Subtle wash + dashed hairline border for speculative proposals |
| `--slate` | Prussian Slate | `#2D4150` | Analytical metadata, Validation Lab technical tags, neutral notices |
| `--slate-tint` | Slate Wash | `#E6ECF0` | Technical callout background |
| `--crimson-err` | Oxide Red | `#8C2323` | Errors, critical damage flags, destructive actions |

**Hard contrast rule:** Never place `--gold` (`#B8934A`) as small text on `--canvas` (`#F7F3EA`) or `--vellum` (`#EFE8D8`). Reserve `--gold` for borders, lines, decorative dots, icons ≥ 24px, or text inside dark `--noir` / `--oxblood-dark` panels.

---

## 3. Font Combinations & Typography Hierarchy

Load via Google Fonts inside `assets/style.css` with graceful system fallbacks (including Devanagari support for historical inscriptions/terms).

- **Display / Exhibition Titles / Editorial Pull Quotes:** `Cormorant Garamond` (400, 500, 600, regular & italic) — fallback: `'EB Garamond', Georgia, 'Times New Roman', serif`
- **Plaque Subheads / Compact Serif Headings:** `Libre Baskerville` (400, 700) — crisp readability at smaller heading sizes
- **UI Controls / Body Copy:** `Plus Jakarta Sans` (400, 500, 600) — fallback: `'Noto Sans Devanagari', system-ui, sans-serif`
- **Accession Numbers / Dates / Prompts / Token Metadata:** `IBM Plex Mono` (400, 500) — fallback: `ui-monospace, monospace`

| Level | Font | Size (Desktop / Mobile) | Weight | Line Height | Tracking | Usage |
|---|---|---|---|---|---|---|
| Display Hero | Cormorant Garamond | `3.8rem / 2.4rem` | 500 | `1.04` | `-0.02em` | Grand Gallery opening headline |
| Page Title (H1) | Cormorant Garamond | `2.7rem / 2.0rem` | 500 | `1.10` | `-0.015em` | One H1 per page |
| Section Head (H2) | Cormorant Garamond | `1.85rem / 1.5rem` | 600 | `1.18` | `-0.01em` | Editorial room breaks |
| Card / Plaque Title (H3) | Libre Baskerville | `1.12rem / 1.05rem` | 700 | `1.32` | `0` | Artwork titles, essay heads |
| Eyebrow / Plaque Key | Plus Jakarta Sans | `0.78rem` (min 12px+) | 600 | `1.2` | `0.14em` uppercase | Section eyebrows, field tags |
| Body Prose | Plus Jakarta Sans | `1.0rem` (16px; 18px opt.) | 400 | `1.65` | `0` | Long-form analysis, measure `<= 68ch` |
| Caption / Label | Plus Jakarta Sans | `0.85rem` | 400 | `1.5` | `0` | Museum attribution lines, notes |
| Accession / Mono | IBM Plex Mono | `0.78rem` | 400 | `1.4` | `0.04em` | `AR-004 · c. 1665`, token stats |

---

## 4. Detailed Design System

- **Spacing Scale:** Base 8px rhythm (`8 / 16 / 24 / 32 / 48 / 64 / 96px`). Section bands separated by generous vertical breathing room (`48–72px`) and delicate `1px solid var(--rule)` hairlines rather than heavy nested boxes.
- **Border & Frame Language:** Use sharp architectural radii (`2px–4px`) for framed artworks, archival plaques, and manuscript plates; subtle (`6px–10px`) for form containers and drawers; pill (`999px`) strictly for compact chips, filter tags, and mode toggles. Double-line ornamental picture-frame border (`1px` outer `--rule` + `6–10px` `--canvas` mat + `1px` inner `--gold`/`--rule`) for featured artworks.
- **Elevation & Textures:** Restrained soft archival shadow only on hovered artwork plates and floating drawers. Ultra-light inline SVG linen/cotton-paper grain texture overlay (`opacity: 0.03–0.05`) on `--canvas`, plus subtle manuscript corner filigree SVGs strictly on hero/spotlight plates (never repeated inside dense forms).
- **Epistemic Status System (used app-wide):**
  1. **Documented Fact:** Solid left bar `3px solid var(--olive)` + `--olive-tint` wash + text label `DOCUMENTED` + small check-in-seal SVG.
  2. **Speculative Reconstruction:** Dashed left bar `3px dashed var(--sienna)` + `--sienna-tint` wash + text label `SPECULATIVE` + compass/spark SVG.
  3. **Uncertainty / Limitation:** Solid left bar `3px solid var(--oxblood)` + ivory surface + text label `LIMITATION`.
  4. **Simulated / Illustrative Visual:** Top-left museum-tag overlay explicitly stating `SIMULATED DAMAGE` or `ILLUSTRATIVE PREVIEW` — never ambiguous.
- **Museum Artwork Plaque Pattern:** Below every framed work, render an understated flush-left label: *Artist (Dates)* · **Title**, Date · Medium · Origin · Repository / License · Accession ID in mono.
- **Content Width:** Main reading container capped at `1320px`, editorial essays capped at `68ch`, forms capped at `920px` so lines stay balanced on ultrawide monitors.

---

## 5. Page-by-Page Layout Specifications

### Page 1 — Home / The Grand Gallery
- **Masthead + Hero Band:** Full-width asymmetrical composition inside a subtle double-ruled frame. Left (45%): eyebrow (`DIGITAL CONSERVATION ARCHIVE`), Display Hero headline (*"Reading what time has obscured"*), crisp 2-line mission statement distinguishing history from hypothesis, primary CTA (`Open Restoration Studio`) + quiet underline link (`Explore Archive`). Right (55%): immersive framed artwork showcase (curated plate with subtle damaged-vs-restored interactive teaser toggle or miniature slider + museum plaque).
- **Curatorial Ticker / Index Strip:** Subtle hairline row showing live counts from real JSON data (no fake stats!): archived works, supported movements, 15 conservation lenses, 10 validation prompts.
- **Interactive Gallery Wall (Featured Collection):** Staggered masonry-like asymmetric 3-plate layout (varying heights/aspect ratios — not a uniform 3×3 grid!) with quiet hover mat lift, plaque reveal, and click-through to the Archive detail view or Restoration Studio.
- **Digital Conservation Manifesto (Editorial Split):** Dark `--noir` exhibition band contrasting Documented History vs. Speculative Reconstruction vs. Human Conservator Oversight, accented with delicate `--gold` ornamental dividers.
- **Timeline of Periods & Movements:** Clean horizontal typographic ribbon (`Ancient & Classical` → `Medieval & Manuscript` → `Renaissance` → `Baroque & Chiaroscuro` → `South Asian Miniature & Fresco` → `Impressionism & Modern`) clicking directly into filtered Archive views.
- **Artwork Spotlight:** Full-width two-column feature plate highlighting one curated work with provenance narrative, pigment swatch strip, conservation story, and `Inspect in Comparison Room` button.

### Page 2 — Restoration Studio (Primary Functional Workspace)
- **Layout:** Asymmetric 2-column desktop split — Left (`60%`): progressive 4-stage atelier dossier (NOT one exhausting vertical form!); Right (`40%`): live sticky-style **Conservation Dossier Preview** card updating dynamically as fields fill (displaying an accession header, chosen medium/period summary, damage severity hairline gauge, completeness indicator, and epistemic reminder).
- **4 Progressive Input Stages** (clean numbered Roman numeral step tabs or structured expanders with Next/Back buttons):
  - **I. Identification:** Artwork title, Artwork type (selector + custom), Artist (if known / unknown toggle), Geographic & cultural origin.
  - **II. Historical & Material Context:** Historical period, Artistic movement, Materials & medium, Colour palette (interactive historical pigment preset chips + free text), Brushwork & texture.
  - **III. Description & Condition:** Artwork description, Damage type (multi-select chips: flaking, craquelure, water staining, yellowing varnish, missing fragments, fading, abrasion, structural tear, insect/mold, inscription wear), Damage location (structured zone selector + notes), Damage severity (gentle 5-step tactile scale: Negligible → Severe), Missing elements.
  - **IV. Analysis Intent:** Desired output (select/multi-focus aligned to conservation goals), Interpretation depth (`Concise Plaque` / `Curatorial Brief` / `Full Scholarly Essay`), quick-load **Sample Case Presets** (3–4 pre-filled historical scenarios so examiners can test in one click!).
- **Result View (post-generation):** Structured monograph report split cleanly into:
  - Executive Plaque Summary (direct answer)
  - Documented Historical Context (`--olive` epistemic lane)
  - Speculative Restoration Concept (`--sienna` dashed epistemic lane)
  - Pigment & Material Observations (with interactive palette swatches if HEX/names parsed)
  - Condition & Intervention Plan (numbered, reversible-ethics-first steps)
  - Uncertainties, Alternatives & Limitations (`--oxblood` lane)
  - Supporting References + Save to Conservation Journal + Send to AI Assistant + Download Markdown / JSON / **Printable Wall-Placard View**.

### Page 3 — AI Conservation Assistant
- **Layout:** Calm museum consultation room — compact collapsible **Active Artwork Context Ribbon** at the top (inherits artwork from Studio or Archive seamlessly, or allows fresh free-form inquiry); left narrow rail (collapsible on mobile) with **15 Lens Quick-Starters** grouped neatly under 4 curatorial themes + Recent Thread switcher; center conversation canvas styled as clean typographic correspondence (not bubbly neon chat boxes!).
- **All 15 Supported Conservation Capabilities:**
  1. Digital restoration suggestions
  2. Missing artwork reconstruction concepts
  3. Historical style analysis
  4. Colour palette interpretation
  5. Brushwork and texture analysis
  6. Symbolism interpretation
  7. Cultural significance analysis
  8. Historical inscription interpretation
  9. Material and medium identification suggestions
  10. Damage assessment
  11. Artistic movement comparison
  12. Museum exhibition descriptions
  13. Simplified visitor-friendly narratives
  14. Ethical restoration considerations
  15. Historical preservation recommendations
- **Structured Response Anatomy:** Direct answer prose first → expandable *Historical & Cultural Context* → *Structured Restoration Proposals* (clearly separating Documented vs. Speculative) → *Alternative Interpretations* → *Supporting References* → *Uncertainty & Limitations* → clickable *Suggested Follow-up Chips* → subtle action row (`Save to Journal`, `Copy/Export MD`, `Export JSON`).
- **Quota & State Controls:** Clear New Conversation, Cached-Response pill when reused, manual Regenerate button, discreet mono session meter (`X live calls · Y cache hits`).

### Page 4 — Interactive Art Archive
- **Header & Controls:** Clean editorial search bar + minimal filter ribbon (`Movement`, `Period`, `Geographic Region`, `Medium`) + view mode switcher (`Gallery Plates` | `Timeline` | `World Regions`).
- **Gallery Plates View:** Asymmetric curated exhibition grid (2–3 columns desktop) with framed works, subtle hover reveal, and clean museum plaques.
- **Timeline View:** Vertical or horizontal alternating editorial chronology with delicate gold/rule spine, expandable period notes, and artwork thumbnails.
- **World Regions View:** Clean regional exploration grid / Altair scatter-map or stylized SVG regional index (India/South Asia, East Asia, Europe, Middle East/North Africa, Americas) avoiding broken tile APIs.
- **Artwork Detail Drawer / Sub-view:** High-resolution framed plate, **Enlargement / Detail Inspection Toggle** (crisp zoomed crops or Pillow-powered focus viewer), verified Artist Biography, Historical Context, Movement profile, Materials & Techniques, Cultural Significance, Attribution & Public-Domain License block, Related Artworks strip, `Save Favourite`, and `Open in Restoration Studio` (pre-populates Studio fields via `st.session_state`!).
- **Attribution Integrity:** Every single entry must store `source_url`, `institution`, `license`, and `verification_note`. No fabricated dates, museums, or attributions.

### Page 5 — Restoration Comparison
- **Layout:** Dedicated quiet viewing gallery centered around a large comparison stage.
- **Artwork / Case Selector:** Choose from curated comparison pairs with explicit provenance tag (`ILLUSTRATIVE SIMULATED CONDITION`, `DOCUMENTED CONSERVATION EXAMPLE`, or `UPLOAD OWN REFERENCE IMAGE` for local user-side inspection without storing externally).
- **4 Viewing Modes:**
  1. **Interactive Before / After Drag Slider:** Built via a lightweight, self-contained HTML/CSS/JS block inside `st.components.v1.html` (keyboard-accessible arrow keys + touch drag + clean ivory hairline divider & brass handle).
  2. **Side-by-Side Plates:** Synchronized framed comparison with caption tags directly underneath.
  3. **Magnification Loupe Mode:** Interactive zoom crop lens (via HTML/JS hover/touch loupe or region selector using Pillow crop coordinates).
  4. **Stage Progression Stepper:** 3–4 steps (`Current / Simulated Aged State` → `Surface Cleaning Concept` → `Chromatic Reintegration` → `Interpretive Reconstruction`) with an annotation panel explaining each discrete change and why it respects reversibility.
- **Below Stage:**
  - **Annotated Damage Map:** Numbered circular brass/oxblood callout pins linked to concise inspection notes below the plate.
  - **Colour Palette Comparison Strip:** Real Pillow-extracted dominant HEX swatches comparing State A vs. State B (showing warm varnish shift vs. cleaned tones when applicable), clickable/copyable hex labels.
- **Prominent Epistemic Banner:** Calm, unmistakable distinction labeling every simulated preview as *illustrative simulation* — never a claim of authentic conservation.

### Page 6 — Conservation Journal
- **Header:** Personal curator's desk masthead with subtle summary line computed from real session items (Saved Analyses, Favourites, Research Notes, Conversations, Reading/Review Progress bar).
- **Layout:** Clean tab bar (`Saved Analyses`, `Favourite Artworks`, `Assistant Transcripts`, `Research Notes`) + keyword search + movement/status filter + tag selector.
- **Features:** Create/edit personal curator notes linked to any artwork, mark review checklist items complete (with animated hairline progress indicator), reopen any saved analysis directly in the Studio/Assistant, bulk export entire journal as **Markdown Dossier** or **JSON Archive**, and two-step guarded clear/import (allow importing a previously exported JSON journal so users can persist research across Streamlit Cloud sessions!).

### Page 7 — Research Library
- **Editorial Layout:** Styled like a museum quarterly journal—one lead essay band at top, followed by clean thematic reading shelves (`Conservation Methods`, `Digital & AI Restoration`, `Ethics & Reversibility Debates`, `Academic & Museum Resources`, `Preservation Organisations`, `Conservation Glossary`).
- **Interactive Features:** Live keyword search across glossary & articles, topic filter pills, alphabetical glossary index (`Craquelure`, `Inpainting`, `Tratteggio`, `Pentimento`, `Varnish Yellowing`, `Reversibility`, `Minimum Intervention`, `Provenance`, `Pigment Loss`, etc.), and carefully attributed outbound links (`rel="noopener noreferrer"`) to genuine real-world institutions (e.g., ICOM-CC, Getty Conservation Institute, IIC, ICCROM, The Met, British Museum, Louvre C2RMF, Google Arts & Culture — verify URLs explicitly or mark domain references cleanly).
- **Dedicated AI Ethics Feature Essay:** Balanced scholarly section examining hallucinated history, cultural erasure, over-restoration vs. patina, training-data bias, and the *Venice Charter* / *minimum intervention* ethos.

### Page 8 — AI Validation Laboratory (Academic Assessment Core — 60-Mark Anchor)
- **Strict Integrity Rule:** Zero fabricated scores, fake latency charts, or pre-filled mock accuracy percentages. Empty state before testing must read clearly: *"Run a prompt template below to populate live evaluation data."*
- **Layout:** Research-grade split panel:
  - **Left:** **10+ Original Prompt Templates** library (spanning missing fragments, pigment ID, South Asian fresco damage, Renaissance varnish, calligraphy inscription, movement comparison, visitor wall label, ethical critique, cultural sensitivity, and restoration proposal), showing `Prompt Version History` (`v1 Original` vs. `v2 Optimised` with highlighted design improvements such as role framing, epistemic tags, JSON schema, and negative constraints).
  - **Parameter Controls:** `Temperature` (0.0–1.0), `Max Output Tokens`, `Top-P` (where supported by endpoint), `Top-K` (gracefully flagged as Gemini-only / disabled with tooltip on OpenAI-compatible endpoints), and `Mode` (`Live Run` vs. `Dry-Run Prompt Preview` costing zero API tokens).
  - **Comparison Stage:** Side-by-side **Original vs. Optimised** live output cards (explicitly counting API calls before running both so users don't burn quota accidentally!).
  - **Structured Evaluation Rubric:** Interactive human-scored sliders/checkboxes per run across: *Historical Accuracy*, *Epistemic Separation (Fact vs. Speculation)*, *Cultural Sensitivity*, *Conservation Ethics*, *Clarity & Tone*.
  - **Live Testing Logs & Charts:** Altair/native charts strictly plotting real logged runs (latency, token usage, rubric scores, version deltas) + downloadable **Validation Evidence Bundle** (JSON, Markdown Report, CSV Log).

### Page 9 — About the Project
- **Editorial Story Flow:** Project Introduction → Problem Definition → Curatorial Research Findings → Objectives & Intended Audience → Visual Architecture Diagram (clean custom inline SVG showing User → Streamlit UI → Core Router / Cache → Provider-Agnostic Transport → Epistemic Validator → Export) → Responsible AI & Cultural Heritage Principles → Honest Technical Limitations → **Accessibility Preferences Panel** (`Text Size: 16px / 18px`, `Reduce Motion: Auto / On`, `High Contrast Borders`) → Formal **Developer & Assessment Colophon**:
  - **Aaryan Odedra** · IBCP Year 1 · CRS: Artificial Intelligence · Generative AI · Summative Assessment (60 Marks)

---

## 6. Component-Level Design Specifications

Build reusable Python helpers in `core/ui.py` paired with scoped CSS classes in `assets/style.css`:
- `render_masthead(active_wing, active_room)`: Wordmark SVG left, 5 clean wing controls right, secondary room rule bar beneath when applicable.
- `artwork_frame(img_src, alt, plaque_dict, size="standard", aspect="4/5")`: Double-line archival mat border, safe `html.escape()` on all text, explicit `alt` text, museum plaque directly beneath.
- `epistemic_block(kind, title, body_html, meta="")`: Renders `documented` (`--olive`), `speculative` (`--sienna` dashed), `limitation` (`--oxblood`), or `technical` (`--slate`) with matching icon + text label + accessible border.
- `swatch_strip(colors)`: Interactive pigment chips showing visual square, pigment name, and mono HEX code.
- `section_eyebrow(numeral, title, subtitle)`: Roman-numeral editorial opener with hairline divider.
- `empty_state(title, guidance, cta_label, target_page)`: Quiet illustrated SVG empty frame + clear action (never blank whitespace).
- `error_banner(code, summary, fix_hint)`: Clear Oxide Red bordered plate showing exact HTTP status + actionable fix step — never leaking API keys.
- `loading_plate(message)`: Subtle botanical/quill SVG pulse message shown inside `st.spinner` / `st.empty` during live API calls.

---

## 7. Artistic Imagery & Asset Strategy

- **Zero broken external URLs:** Bundle 6–10 carefully selected, compressed (`<= 250–350 KB` WebP/JPEG) **public-domain artworks** inside `assets/artworks/` OR build a clean fallback SVG exhibition plate generator (`core/ui.py`) that renders an atmospheric period-styled archival placeholder frame if a local image file isn't present yet.
- **Recommended Public-Domain Selection (diverse global geography, verifiable institutions):** Mix European Renaissance/Baroque, South Asian Mughal/Rajput miniature or heritage mural/textile, East Asian ink-wash landscape, Islamic geometric manuscript/tilework, Ancient Mediterranean fresco/mosaic, and Impressionist/Post-Impressionist oil canvas — verify exact artist, date, dimensions, repository, and CC0/public-domain status directly from The Met Open Access, Art Institute of Chicago Open Access, Rijksmuseum, or Wikimedia Commons before embedding.
- **Custom Inline SVGs (`assets/brand/`):** Minimal classical arch + nib/brush restoration monogram logo (`<= 44px`), corner manuscript filigree accents, subtle paper-grain background tile, minimalist category emblems, and architecture flow diagram on About. Keep SVG code compact and semantic (`aria-hidden="true"` on decorative SVGs, `<title>` on meaningful ones).
- **Simulated Condition Previews (Comparison Page):** Generate authentic-looking *illustrative* aged/cleaned pairs deterministically via Pillow (controlled sepia varnish tint, mild vignette, gentle desaturated fade, crisp micro-grain/fine crack overlay, localized softened/occluded patch) and always stamp `ILLUSTRATIVE SIMULATION`. Users may also upload their own local photo (`st.file_uploader`) for client-side inspection + palette extraction.

---

## 8. Animation Specifications

Purposeful, quiet museum pacing — zero flashy bouncing or distracting loops. Wrap non-essential motion in `@media (prefers-reduced-motion: no-preference)` and respect the in-app `Reduce Motion` toggle.

- **Page / Room Entrance:** Gentle fade + vertical rise (`10px → 0`, `320ms cubic-bezier(0.22, 1, 0.36, 1)`).
- **Active Nav Indicator:** Smooth sliding/fading `--oxblood` underline (`220ms ease-out`).
- **Artwork Frame Hover:** Subtle plate scale (`1.0 → 1.025`, `480ms ease-out`) inside overflow-hidden mat + soft shadow deepening (`300ms`).
- **Button Press:** Micro tactile settle (`translateY(1px)`, `110ms`).
- **Comparison Slider & Loupe:** Direct 60fps pointer/touch tracking inside `components.v1.html` with crisp brass handle hover glow.
- **Progress Bars & Swatches:** Smooth width fill transition (`450ms ease-out`) on journal review progress and swatch hover expansion.
- **Hero Decorative Filigree / Brushstroke SVG:** One delicate line-draw stroke reveal on load (`1.2s ease-out`, plays once — no looping CPU burn).
- **AI Loading State:** Calm pulsing oxblood/gold compass-hairline animation inside the response area while waiting for the API.

---

## 9. Core User Journeys & Cross-Page State Handoffs

1. **First-time Examiner Flow:** Grand Gallery → clicks Hero Spotlight → inspects Artwork in Archive → clicks `Open in Restoration Studio` (fields auto-populate via `st.session_state`) → runs Restoration Studio analysis → saves to Conservation Journal → exports Markdown/JSON report.
2. **Deep Research Flow:** Archive (filters by *South Asian* or *Renaissance*) → clicks `Inspect in Comparison Room` → scrubs before/after slider + views pigment HEX swatches → clicks `Consult Assistant on Ethical Inpainting` → lands directly in AI Conservation Assistant pre-loaded with that artwork's context.
3. **Assessment Validation Flow:** Validation Lab → previews `v1 Original` vs. `v2 Optimised` prompt (dry run, 0 tokens) → executes live runs → scores 5-point rubric → logs real latency & tokens → views live Altair delta chart → downloads complete JSON + CSV evidence bundle.
4. **Offline / No-Key Flow:** App boots gracefully without any API key configured → Archive, Comparison, Research Library, Journal, dry-run Prompt Lab, and curated Sample Studio Briefs remain fully usable, while Live AI buttons display a refined connection banner linking to setup instructions.

---

## 10. Responsive Design Rules

- **Desktop Wide (`>= 1280px`):** Full asymmetric editorial grids, `1320px` max canvas, side-by-side Studio dossier + preview, spacious gallery margins.
- **Laptop / Compact Desktop (`960px–1279px`):** Tightened horizontal padding (`24–32px`), 2-column archive plates, masthead stays single-line cleanly.
- **Tablet (`640px–959px`):** Studio collapses cleanly to stacked flow (summary preview collapses into compact top bar), Comparison switches cleanly to stacked or full-width slider, 2-column gallery.
- **Mobile (`<= 639px`):** Single-column layout, horizontal-scroll-safe wing nav (no wrapping collisions!), minimum `44px × 44px` tap targets on all buttons/chips/nav items, zero horizontal overflow (`overflow-x: clip`), comparison slider supports touch dragging smoothly.

---

## 11. Accessibility Requirements

- **WCAG AA+ Contrast:** Minimum `4.5:1` for body text and `3:1` for large headings/UI borders everywhere, verified against `--canvas`, `--vellum`, and `--noir` backgrounds (no `--gold` small text on light backgrounds).
- **Dark-Mode Defense:** `.streamlit/config.toml` sets `base="light"` + explicit CSS foreground/background declarations on every Streamlit input, dropdown, textarea, expander, popover, radio, slider, button, and alert.
- **Non-Color Epistemic Signalling:** Pair color bars with distinct border styles (`solid` vs. `dashed`), icons, and explicit text badges (`DOCUMENTED`, `SPECULATIVE`, `LIMITATION`, `SIMULATED`).
- **Keyboard & Focus:** Crisp `2px solid var(--oxblood)` (`var(--gold)` on dark bands) `:focus-visible` outlines with offset; keyboard arrow-key support on the before/after slider; logical `h1 → h2 → h3` heading order.
- **Screen Readers & Controls:** Explicit visible labels on all inputs, `alt` text on all artworks, `aria-label` on icon-only buttons, `<title>` on informative SVGs, `aria-hidden="true"` on decorative motifs, and `lang` attribute on multilingual responses where appropriate.
- **In-App Accessibility Toggles:** Persistent session toggles on About (plus compact quick-access trigger in footer) for **Larger Text (`18px`)**, **Reduce Motion**, and **High Contrast Borders**.

---

## 12. Streamlit 1.68 & Provider-Agnostic Implementation Rules

- **Single Canonical Config (`core/config.py`):** Check `os.environ` first, then `st.secrets`, using:
  - `ARTRESTORER_API_URL` (base URL; strip accidental trailing slash and guard against duplicate `/chat/completions`)
  - `ARTRESTORER_MODEL` (never hardcode a retired model; display the configured model name cleanly in diagnostics)
  - `ARTRESTORER_API_KEY`
  - `ARTRESTORER_PROVIDER` (optional: `auto` | `gemini` | `openai`, default `auto`)
- **Dual Transport (`core/llm_client.py`):**
  - If `provider == "gemini"` or `"generativelanguage.googleapis.com"` in URL → POST `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` with `x-goog-api-key` header, `system_instruction`, `contents`, `generationConfig` (temperature, maxOutputTokens, topP, topK, `responseMimeType: "application/json"` where structured output requested).
  - Otherwise → POST `{base_url}/chat/completions` with `Authorization: Bearer {api_key}`, OpenAI-compatible payload (omitting `top_k` safely and noting unsupported params).
  - Disable blind HTTP redirects on auth headers; cap response size safely; use explicit timeout (e.g., 60–90s).
  - **Honest Error Reporting:** Never hide HTTP errors behind a generic string. Always surface `HTTP {code}` + sanitized short server message (redacting any key fragments), with tailored hints for `400`, `401/403`, `404` (check model name), `429` (wait/rate-limit, NO auto-retry loop!), and timeouts.
- **Quota Protection:** Zero automatic LLM calls on app load, nav switch, or widget change. Hash normalized request inputs into `st.session_state["ai_cache"]` for session deduplication. Keep conversational history to a compact sliding window (last 2–4 turns summarized). Track `live_calls`, `cache_hits`, and token usage metadata in session state.
- **Defensive Parsing (`core/schemas.py`):** Strip accidental Markdown fences before `json.loads()`; strip hallucinated `source_ids` rather than crashing and log them into `dropped_source_ids` for Validation Lab inspection; keep HTML output strictly escaped via `html.escape()`.
- **No Unnecessary Dependencies:** `requirements.txt` contains only lightweight packages (`streamlit`, `requests`, `Pillow`, `pandas`). Never use deprecated Streamlit calls (`use_column_width`, old cache decorators, experimental query params — use `st.query_params` and `width="stretch"` where supported in 1.68).

---

## 13. High-Value Innovative Features

1. **Epistemic Split Toggle ("Scholar Lens"):** A single clean toggle on Studio/Assistant outputs that highlights *Documented Claims*, *Speculative Hypotheses*, or *Both Side-by-Side*, making historical rigor immediately visible to examiners.
2. **Museum Wall-Placard Exporter:** Converts any Restoration Studio analysis into a clean, print-ready exhibition placard HTML/Markdown view (accession header, 60-word visitor label, provenance note, QR-style reference box).
3. **Real Pigment Swatch Extractor (`image_tools.py`):** Uses Pillow quantization on archived or user-uploaded artwork images to produce genuine dominant color hex swatches with rough warm/cool shift notes on the Comparison page.
4. **Curator's JSON Session Round-Trip:** Export and re-import the entire Conservation Journal + Validation Lab logs as one JSON file so work survives Streamlit Community Cloud restarts effortlessly.
5. **Interactive Prompt A/B Blind Review (Validation Lab):** Option to hide which output came from `v1 Original` vs. `v2 Optimised` while scoring the rubric, then reveal — serious academic rigor for a 60-mark summative.

---

## 14. Quality Assurance & Testing Requirements

- Run `python -m py_compile` across every `.py` file after each phase.
- Automated `pytest` suite (`tests/`):
  - `test_llm_client.py`: Mocked tests verifying native Gemini URL/header/payload, OpenAI-compatible URL/header/payload, trailing-slash normalization, error sanitization (key never leaked), caching hit/miss, and 429 no-retry behavior.
  - `test_schemas.py`: Fenced JSON stripping, invalid citation stripping + logging, HTML escaping, Markdown/JSON export backward compatibility, Journal import validation.
- Manual QA checklist across every phase:
  - Offline boot without `secrets.toml` (all non-live features stay functional).
  - Live API **Test Connection** pass + intentional bad-model 404 message clarity check.
  - Zero dead buttons, zero broken links, zero clipped text at `1440px`, `1024px`, `768px`, and `390px`.
  - Dark-mode browser check (OS dark mode enabled — page must still render crisp ivory + obsidian ink).
  - Keyboard focus traversal + reduced-motion + larger-text toggles.

---

## 15. Design Mistakes Strictly to Avoid

- Generic dark-purple/blue "AI SaaS" gradients, glassmorphism blur blobs, or glowing neon buttons.
- Repetitive uniform 3×3 card grids with identical rounded boxes on every page.
- Excessive emojis substituting for real custom iconography or refined typography.
- Small `#B8934A` gold text on `#F7F3EA` ivory (fails contrast) or unstyled Streamlit widgets breaking in dark-mode browsers.
- Dumping all 16 Studio fields into one giant intimidating vertical wall.
- Fake metrics, fabricated validation scores, fake museum attributions, or unlabeled AI/simulated images passed off as real restorations.
- Hotlinking fragile external museum image URLs without fallback plates, or duplicating `core/` modules inside nested subdirectories.
- Auto-calling the LLM on page load, retrying `429` errors in loops, or swallowing real HTTP status codes.
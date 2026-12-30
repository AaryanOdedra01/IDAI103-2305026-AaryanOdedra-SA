# ArtRestorer AI · The Conservation Folio

**Live Streamlit app** · Paste the deployed URL here after publishing.  
[Open the main Python script](app.py) · [Prompt bank](core/data/scenarios.json) · [Automated tests](tests/)

**Aaryan Odedra** · IBCP Year 1 · CRS: Artificial Intelligence  
Generative AI · Summative Assessment (60 Marks)

ArtRestorer AI is an educational museum workspace for asking how much of a damaged work we can reconstruct from available evidence. Visitors study nine public-domain works, inspect simulated surface changes, prepare a conservation dossier and compare model responses against a human rubric.

The exhibition, sample briefs, reading library, journal and validation previews run without credentials. Live text generation requires a compatible model server on the **same machine** as Streamlit. This edition has no Gemini or hosted model transport. Uploads never become model inputs.

## Visit all nine rooms

| Wing | Room | Try this |
|---|---|---|
| Grand Gallery | 01 · Grand Gallery | Toggle the aged and reference views of Turner’s Venice. Follow Renaissance to the Archive. |
| Atelier | 02 · Restoration Studio | Load the Mughal folio, inspect the four dossier stages and generate an offline sample. Explore Scholar Lens, download a wall label and save the study. |
| Atelier | 03 · AI Conservation Assistant | Continue with the selected artwork. Choose a lens and preview its prepared guide or send a local consultation. Save a letter or thread. |
| Archive | 04 · Interactive Art Archive | Search by artist, compare periods and regions, inspect a crop and favourite a work. |
| Archive | 05 · Restoration Comparison | Drag the divider or focus it and press the arrow keys. Inspect the loupe, condition map and four reversible digital states. |
| Research | 06 · Conservation Journal | Review saved work, resume a consultation, tag notes and export the desk. |
| Research | 07 · Research Library | Read the ethics feature, compare methods and browse the 16-term glossary. |
| Lab & Info | 08 · AI Validation Laboratory | Inspect the 11 fictional studies, compare prompt versions and preview exact request bodies. |
| Lab & Info | 09 · About the Project | Read the project rationale, inspect the architecture and adjust reading preferences. |

Reading preferences are also in the footer of every room. Larger type, enhanced borders and reduced motion last for the session. Automatic motion settings respect the browser preference.

## Evidence and interpretation

- **Documented Fact** ties a claim to supplied evidence. Check the museum accession and credit line. Acquisition credit alone does not establish a complete ownership history.
- **Speculative Reconstruction** identifies a hypothesis. Keep alternatives visible and overlays removable. Consult relevant communities before interpreting or circulating sensitive imagery.
- **Uncertainty** records gaps, limits of the available methods and questions for a qualified conservator.

The image tools create fictional wear on copies. The last comparison stage is the unchanged reference. Dominant HEX colours describe a reproduction and cannot identify pigments. A text model cannot examine a physical object, authenticate it or prescribe treatment. Source ID checks cannot determine whether a claim is true.

## Research and design decisions

The project began with a question about how to show a missing fragment without suggesting that we know its original appearance. The design separates catalogue evidence, a removable visual simulation and a written interpretation. The Studio records observations before generating a brief. The Lab keeps the question, settings and review together so the interpretation can be challenged.

- [Crack detection and inpainting for virtual restoration of paintings · The Ghent Altarpiece case study](https://www.sciencedirect.com/science/article/pii/S0165168412002526) examines detecting cracks and filling image regions. The Comparison room keeps the reference available so a visitor can inspect exactly what changed.
- [Liu et al., Image Inpainting for Irregular Holes Using Partial Convolutions, ECCV 2018](https://openaccess.thecvf.com/content_ECCV_2018/papers/Guilin_Liu_Image_Inpainting_for_ECCV_2018_paper.pdf) describes a method for generating plausible fills in irregular gaps. Plausibility alone cannot establish which historical details were present. This app uses deterministic Pillow layers, not an inpainting network.
- [The Venice Charter, Article 9](https://civvih.icomos.org/wp-content/uploads/2022/03/Charter-of-Venice_1964.pdf) addresses monuments and sites. The project applies its caution about conjecture by analogy to digital reconstructions.

## Demonstration

These screenshots show the running application without a connected model. Open a room below to see its interface.

<details>
<summary>01 · Grand Gallery</summary>

![ArtRestorer AI gallery view](docs/screenshots/gallery.png)

</details>

<details>
<summary>02 · Restoration Studio</summary>

![ArtRestorer AI studio view](docs/screenshots/studio.png)

</details>

<details>
<summary>03 · AI Conservation Assistant</summary>

![ArtRestorer AI assistant view](docs/screenshots/assistant.png)

</details>

<details>
<summary>04 · Interactive Art Archive</summary>

![ArtRestorer AI archive view](docs/screenshots/archive.png)

</details>

<details>
<summary>05 · Restoration Comparison</summary>

![ArtRestorer AI comparison view](docs/screenshots/comparison.png)

</details>

<details>
<summary>06 · Conservation Journal</summary>

![ArtRestorer AI journal view](docs/screenshots/journal.png)

</details>

<details>
<summary>07 · Research Library</summary>

![ArtRestorer AI library view](docs/screenshots/library.png)

</details>

<details>
<summary>08 · Validation Laboratory</summary>

![ArtRestorer AI lab view](docs/screenshots/lab.png)

</details>

<details>
<summary>09 · About the Project</summary>

![ArtRestorer AI about view](docs/screenshots/about.png)

</details>

## Local setup

From the folder containing `app.py`, create an isolated Python environment. The project was tested with Python 3.14 and Streamlit 1.68.0.

```shell
python -m venv .venv
```

In Windows PowerShell run `.\.venv\Scripts\Activate.ps1`. On macOS or Linux run `source .venv/bin/activate`.

```shell
python -m pip install -r requirements.txt
streamlit run app.py
```

Use the local URL printed by Streamlit. For offline operation, leave the settings below unset.

### Optional local model

Use a school-authorised local chat-completions server supporting system messages and structured JSON for the Atelier. Enter its settings in an untracked `.streamlit/secrets.toml` or equivalent environment variables. Environment variables take precedence. This empty template contains no credentials.

```toml
ARTRESTORER_API_URL = ""
ARTRESTORER_MODEL = ""
ARTRESTORER_API_KEY = ""
ARTRESTORER_PROVIDER = "auto"
```

The base URL must use localhost or a loopback address with an explicit port. Include the local server’s API base path. The app appends `/chat/completions` once. Use the installed model identifier and a private local credential. Provider accepts `auto` or `openai` for this local protocol. Never commit a secrets file or paste credentials in a prompt or report.

Open **API Connection Diagnostics** in the footer. **Test AI Connection** sends one manual request. Check the server address, model name and permissions if the test fails. A rate limit stops the request without retrying. No request runs on startup, navigation, slider changes or dry runs.

## Deploy on Streamlit Community Cloud

1. Extract the ZIP. Upload its **contents** to the root of a GitHub repository. Confirm that `app.py`, `requirements.txt`, `.streamlit/config.toml`, `.gitignore`, `assets/`, `core/`, `pages_ui/` and `tests/` sit together. Keep the artwork files and both hidden configuration paths. Exclude `.streamlit/secrets.toml`.
2. Sign in to [Community Cloud](https://share.streamlit.io/), select **Create app** and choose the GitHub deployment option.
3. Select the repository and its actual branch, normally `main`. Set **Main file path** to **`app.py`**. Choose an available app URL.
4. Under **Advanced settings**, select Python 3.14 if available. Leave Secrets empty for this hosted exhibition. The cloud server cannot access your laptop’s loopback address. Adding a remote key will not enable hosted inference in this edition.
5. Click **Deploy**. Inspect build logs in **Manage app**. Verify the gallery image, Studio sample, Comparison slider and Lab dry run. Save the public URL for submission.
6. After pushing helper module updates, download any session records first. From your workspace open the app menu, choose **Reboot app** and confirm. Rebooting resets in-memory work.

See Streamlit’s [deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [reboot guidance](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/reboot-your-app).

## Model settings and evaluation status

The optional local model is selected at runtime. No model was trained or fine-tuned. The Lab varies inference settings. Temperature (0–1) adjusts sampling randomness, Top-P (0.1–1) limits the candidate probability mass, and the output limit (256–1800 tokens) bounds response length. The starting settings are 0.3, 0.9 and 850 tokens respectively. Keep them fixed when comparing prompt wording. Top-K is excluded from this transport.

The [full scenario bank](core/data/scenarios.json) contains 11 baseline prompts and 11 revisions covering panel damage, miniature pigments, ink wash, mosaics, inscriptions, movement comparison, wall labels, inpainting ethics, provenance, textiles and shrine paintings. These are proposed test inputs. The [Studio and Assistant prompt builders](core/prompts.py) handle interactive requests.

**Verification status** · 72 automated software tests passed in the Phase 4 check. The tests use isolated fixtures. No live model assessment or Gemini execution evidence is included. Rubric results require an actual model run and an independent human review.

## Laboratory protocol

1. Choose a fictional case. Read the shared context, baseline question, refined prompt and version history. The system safety instruction is constant across both runs. Custom questions receive the version label `custom`.
2. Set temperature, output limit and Top-P. Top-K is disabled on this transport. Inspect the dry-run messages and parameter JSON. Input estimates use four characters per token and are excluded from usage evidence.
3. With a working local model, select one version or compare both. Optional blind review shuffles two completed responses. Confirm the stated call count. An identical session request can use the cache. The first failure stops the pair and any successful first reply remains a single trial.
4. Check historical accuracy, evidence separation, cultural sensitivity, conservation ethics and clarity against the sources. Select a score from 1 to 5 and confirm each criterion. Slider starting positions are never saved automatically. Record your reasons before revealing the pair. Prompt style may still suggest which version produced a response.
5. Download JSON for reloading, Markdown for reading, CSV for analysis or **Evidence + Journal** for a combined backup. Load evidence in the Lab. Imported records are marked as unverified. A combined file also merges journal entries. Use the Journal for journal-only files.

Charts use completed trials only. Latency is elapsed client time. Cache hits have no new timing or usage. Missing provider totals stay absent. Dropped IDs flag unsupported source identifiers, not every hallucination. The rubric chart averages saved human ratings by version, including reviewed cache hits and imported trials. It is not a measure of historical accuracy. No demonstration results ship with this repository.

## Storage and images

Journal memory is temporary. Download a JSON Archive before leaving. Use **Merge** for distinct entries or **Replace** to restore an entire snapshot. Markdown is a reading copy. Import limits are 8 MB for journal files and 16 MB for evidence, with up to 1,000 entries per category or 1,000 runs. Backups can contain personal notes and prompts. Keep them private.

Comparison accepts PNG, JPEG and WebP uploads up to 10 MB and 16 megapixels. The Streamlit server processes them in memory. On a hosted deployment the server receives the image. Only upload material you have permission to share.

The nine images and linked object records come from [The Met Open Access](https://www.metmuseum.org/hubs/open-access). Each entry in `core/data/archive.json` records the institution, accession, public-domain status, credit and object URL. To restore a missing plate, verify the matching object and rights first, compress its reproduction to WebP (target 250–350 KB or less), then place it in `assets/artworks/` under the exact case-sensitive `image_file` name. Retain the full composition and update alt text and credits if necessary. Missing images use labelled fallback plates. Never substitute an unrelated work under an existing accession.

## Verification and authorship

```shell
python -m pytest -q
```

The tests cover the local transport with mocked responses, rate limits, caching, prompt assembly, citations, image tools, journal round trips, navigation, blind scoring, evidence formats and accessibility settings. Test fixtures are isolated from assessment records. A successful test suite does not certify live model quality.

Aaryan Odedra · IBCP Year 1 · CRS Artificial Intelligence. Software developed with AI coding assistance. The evaluator is responsible for independent research, actual trials, review notes and any required academic disclosure. The supplied design and deployment briefs describe project targets. This README documents the implemented edition.

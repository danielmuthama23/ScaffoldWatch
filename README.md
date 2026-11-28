<div align="center">

# ScaffoldWatch

### Decision-support software for the triage of tandem mass spectra

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Analyst-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://pytest.org/)
[![License](https://img.shields.io/badge/License-Research%20prototype-lightgrey)](#license-and-citation)

**ScaffoldWatch is a research prototype that transforms high-resolution tandem mass spectrometry (MS/MS) peak lists into transparent, safety-focused triage information.**

The project examines a precursor mass and its fragment ions, compares the resulting spectrum with reference signatures and known compounds, and reports whether evidence supports possible fentanyl-, nitazene-, or orphine-class exposure. It is designed to make expert review faster and more structured—not to replace laboratory confirmation.

ScaffoldWatch separates deterministic screening from optional AI-assisted explanation. Its core rule and similarity calculations determine the analytical result, while the analyst interface provides searchable documentation, tables, charts, and plain-language follow-up. It can be used through a browser, a Python command-line interface, a Streamlit application, or compatible MCP clients.

[Live analyst walkthrough](#-live-streamlit-analyst) · [Offline browser demo](#-offline-browser-demo) · [Python quick start](#-python-quick-start) · [AI analyst](#-ai-analyst) · [Benchmark results](#-benchmark-results) · [MCP integration](#-mcp-integration)

</div>

> [!WARNING]
> ScaffoldWatch is **not a certified diagnostic, forensic, or clinical decision system**. A positive result is a lead that requires confirmation by an accredited laboratory. No signal is **never** evidence that a sample is safe.

## Project overview

ScaffoldWatch combines complementary screening signals:

- **Diagnostic-ion rules** identify characteristic product-ion and neutral-loss patterns.
- **Spectral similarity** compares the unknown peak list with reference MS/MS spectra.
- **Class interpretation** provides supporting context for known fentanyl, nitazene, and orphine structures.
- **US scheduling lookup** offers a limited, dated reference for contextual information only.
- **An optional AI analyst** generates grounded summaries, tables, charts, and follow-up explanations.
- **A browser-only offline demo** demonstrates the workflow without Python or external AI services.

The screening engine remains the source of the analytical verdict. The AI interface cannot change, approve, or override the result. Every result should be reviewed alongside chain-of-custody documentation, instrument quality controls, matrix context, and an accredited laboratory confirmation method.

## Key features

- Peak-list and precursor-mass analysis.
- Hold-out compound testing to reduce direct reference leakage.
- Multiple example spectra, including positive, weak, and false-positive cases.
- Human-readable and machine-readable (`JSON`) output.
- Browser demo with interactive spectra and benchmark visualisations.
- Streamlit analyst with offline and optional OpenAI modes.
- Grounded retrieval-augmented analysis over project documentation.
- Deterministically generated tables and charts.
- Safety guardrails for harmful or drug-manufacturing questions.
- MCP tools for integration with compatible AI clients.
- Reproducible benchmark and figure-generation scripts.
- 3D-printable holder resources for authorised drug-checking workflows.

## Screens and visualisation

### Spectral evidence for the fentanyl class

<p align="center">
  <img src="results/figures/fentanyl.png" alt="Fentanyl class spectral evidence" width="90%">
</p>

### Spectral evidence for the nitazene class

<p align="center">
  <img src="results/figures/nitazene.png" alt="Nitazene class spectral evidence" width="90%">
</p>

### Spectral evidence for the orphine class

<p align="center">
  <img src="results/figures/orphine.png" alt="Orphine class spectral evidence" width="90%">
</p>

### Shared class-structure overview

<p align="center">
  <img src="results/figures/class_cores.png" alt="Chemical class core structures" width="90%">
</p>

The SVG equivalents are also available in [`results/figures/`](results/figures/) for presentation or publication use.

## Requirements

- Python **3.10 or newer** recommended.
- Internet access only when installing dependencies or, optionally, using the OpenAI-backed analyst.
- Node.js is required only for the parity check.
- ffmpeg and Chromium are required only for the presentation-video workflow.
- A modern web browser is sufficient for the offline demo.

## 🚀 Python quick start

Clone the repository and move into the project directory:

```bash
git clone https://github.com/danielmuthama23/ScaffoldWatch.git
cd ScaffoldWatch
python -m pip install -r requirements.txt
python -m pytest -q
```

`pip` may require `python3` or `python3 -m pip` depending on the operating system.

### Analyse a spectrum

Carfentanil example:

```bash
python -m scaffoldwatch analyze examples/carfentanil.txt \
  --precursor 395.2329 \
  --hold-out Carfentanil
```

Output includes:

- The overall verdict.
- The precursor mass and number of peaks used.
- Supporting class evidence.
- Reference-neighbour matches, similarity scores, and matched peaks.
- A safety-oriented alert and disclaimer.

For JSON output:

```bash
python -m scaffoldwatch analyze examples/carfentanil.txt \
  --precursor 395.2329 \
  --hold-out Carfentanil \
  --json
```

The JSON option is suitable for automation and integration with reporting workflows.

### Check US scheduling status

```bash
python -m scaffoldwatch status cychlorphine
```

For example data in the repository:

```bash
python -m scaffoldwatch status carfentanil
python -m scaffoldwatch status fentanyl
```

### Classify a known structure

```bash
python -m scaffoldwatch structure "CC1=CC=C(C=C1)C(=O)N"
```

The scheduling and structure lookups are supporting aids only, not legal or clinical determinations.

## 📸 Live Streamlit analyst

The live interface combines the deterministic screening result with interactive charts and downloadable evidence tables. The same measured Carfentanil example can be selected from the sidebar, reviewed in the **Screening result** tab, and then explored with follow-up questions.

### 1. Screen the sample

Select **Carfentanil (measured)** from the example menu, confirm its precursor mass, and press **Screen spectrum**. The interface reports the overall class signal, precursor mass, peak count, and the number of classes flagged.

<p align="center">
  <img src="docs/screenshots/analyst-screening.png" alt="ScaffoldWatch Streamlit screening result for a measured Carfentanil spectrum" width="96%">
</p>

The primary result identifies agreement between the diagnostic-ion rule and spectral similarity. The table then separates the result by class, so each drug-family conclusion is visible rather than hidden inside a single label.

### 2. Compare reference similarity

Open **Further analysis** or ask **Chart how close it is to each reference**. ScaffoldWatch ranks reference compounds and renders an interactive horizontal bar chart with similarity scores.

<p align="center">
  <img src="docs/screenshots/analyst-similarity.png" alt="ScaffoldWatch reference similarity chart and ranked compounds" width="96%">
</p>

The chart is useful for explaining why a result is strong or uncertain. It also exposes competing reference matches, rather than presenting only the highest-scoring compound.

### 3. Review detailed evidence tables

The analyst expands the result into traceable tables for signature checks, reference similarity, and the strongest peaks used. Each table can be downloaded as CSV from the interface.

<p align="center">
  <img src="docs/screenshots/analyst-detailed-tables.png" alt="ScaffoldWatch detailed signature and peak tables" width="96%">
</p>

Important values include the measured m/z, relative intensity, neutral-loss or fragment assignment, similarity threshold, matched peak count, and reference accession. These details support expert review but do not constitute compound confirmation.

### 4. Ask grounded follow-up questions

The interface also provides prompt shortcuts such as:

- **Why was this sample flagged or not?**
- **Chart how close it is to each reference.**
- **How reliable is this result? Show a table.**
- **What should I do next?**

When AI mode is unavailable or disabled, the same questions receive an offline answer generated from the recorded result and project documentation. The interface clearly labels the response mode and never presents offline text as live AI analysis.

## 🌐 Offline browser demo

The browser demo needs no Python installation and makes no AI API request:

1. Open [`demo/scaffoldwatch.html`](demo/scaffoldwatch.html) directly in a modern browser.
2. Select an example spectrum or enter peak data.
3. Run the screening workflow.
4. Review the verdict, evidence, charts, and class information.

You can also start a local static server:

```bash
python -m http.server 8080
```

Then visit:

- `http://localhost:8080/demo/scaffoldwatch.html`
- `http://localhost:8080/demo/artifact.html`

When the browser demo is published as a supported Claude artifact, its optional AI controls remain off until explicitly enabled. The offline page itself does not connect to OpenAI; use the Python analyst for OpenAI integration.

## 🤖 AI analyst

### Install the analyst dependencies

```bash
python -m pip install -r requirements.txt -r requirements-analyst.txt
```

### Launch the Streamlit interface

```bash
python -m scaffoldwatch.analyst app
```

The interface is available at:

```text
http://localhost:8501
```

It is intentionally configured to accept local connections only.

### Analyst workflow

1. Choose or upload a spectrum.
2. Press **Screen spectrum**.
3. Open **Further analysis** for a complete offline or AI-assisted report.
4. Use **Ask questions** for grounded follow-up queries.
5. Download generated tables and charts where available.

Included example states cover:

- Confirmed carfentanil-like evidence.
- Alfentanil, which can be missed.
- Prallethrin, a false-positive example.
- An illustrative isotonitazene spectrum that is not represented as measured data.

### OpenAI setup

Create a local environment file:

```bash
cp .env.example .env
```

Set the API key:

```dotenv
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-6.2-sol
```

You can also set `OPENAI_API_KEY` in the process environment or enter a key in the app's session-only key field.

The environment variable takes priority over the `.env` file. A key entered in the app is kept in memory only. **Never commit `.env` or share an API key.**

Without a key, the analyst uses deterministic offline analysis: tables, charts, keyword retrieval, and fixed-form reporting. No AI model is used and no sample data is sent externally.

### Command-line analyst

Generate a report:

```bash
python -m scaffoldwatch.analyst report examples/carfentanil.txt \
  --hold-out Carfentanil \
  --out analyst_output
```

Ask a single question:

```bash
python -m scaffoldwatch.analyst ask "Why was this spectrum flagged?" \
  --peaks examples/carfentanil.txt
```

Start an interactive chat:

```bash
python -m scaffoldwatch.analyst chat --peaks examples/carfentanil.txt
```

Force offline operation:

```bash
python -m scaffoldwatch.analyst ask "What should I do next?" \
  --peaks examples/carfentanil.txt \
  --offline
```

Generated reports and exports are written to `analyst_output/` by default.

## How the analyst is grounded

1. **The engine decides.** The screening verdict is produced from peak data and reference evidence before AI analysis begins.
2. **Project knowledge is retrieved.** Local documents are divided into passages and searched using keywords or embeddings.
3. **Tools perform computation.** The model can request retrieval, table generation, and chart generation, but values are produced by code.
4. **Responses are checked.** Numeric values in written answers are compared with data used for the response; unmatched values receive a warning.
5. **Requests are guarded.** Dangerous molecule-making, detection-avoidance, dosage, and related requests are filtered before OpenAI is contacted.

Guardrails reduce risk but do not guarantee that every harmful or incorrect response will be prevented.

### Privacy

In AI mode, the question, sample name, spectrum-derived values, generated tables, and selected passages may be sent to OpenAI. Requests include instructions not to store the response, but OpenAI's own data policy and service terms still apply.

Do **not** enter personal, confidential, or unrelated sensitive data. The OpenAI connection has been validated against a local stand-in server; it has not been run against the live OpenAI service.

## 📊 Benchmark results

The benchmark uses a test half from the MassBank-derived reference data.

| Method | Fentanyl-class spectra found | Of 136 test spectra | Other spectra flagged | False-positive rate |
|---|---:|---:|---:|---:|
| Diagnostic ions | 59 | 43.38% | 57 / 33,062 | 0.17% |
| Spectral similarity | 91 | 66.91% | 297 / 33,062 | 0.90% |
| Either method | 96 | 70.59% | 354 / 33,062 | 1.07% |
| Both methods agree | 54 | 39.71% | 0 / 33,062 | 0.00% |

Complete values and confidence intervals are stored in [`results/evaluation.json`](results/evaluation.json).

### Additional benchmark observations

- Only eight fentanyl-class compounds appear in the test half; spectra from the same compound are correlated.
- The nitazene table consistency check matched 20 of 25 entries, but this is not an independent validation set.
- The nitazene rule flagged 177 of 33,062 unrelated spectra (0.54%).
- The orphine rule did not flag any of 33,062 unrelated spectra in this evaluation.
- The measured weak set includes missed Alfentanil and alpha-methylfentanyl cases.
- Rules and thresholds were selected using the development half and therefore have potential selection bias.
- No independent nitazene or orphine library spectra are included for sensitivity estimation.

### Interpretation

The results demonstrate that complementary rule and similarity methods can improve recall, but also that no single screening method is sufficiently reliable for confirmation. Results should be interpreted as triage signals for trained personnel rather than definitive identities.

## Reproduce the benchmark

The benchmark uses pinned MassBank data for reproducibility:

```bash
git clone https://github.com/MassBank/MassBank-data.git
git -C MassBank-data checkout a35b0885ace0b48a497650695c31893d10a3b032

python scripts/extract_massbank.py MassBank-data mb.jsonl
python scripts/build_reference.py mb.jsonl a35b0885ace0b48a497650695c31893d10a3b032
python scripts/evaluate.py mb.jsonl
python scripts/figures.py
python scripts/build_demo.py

python scripts/check_parity.py mb.jsonl  # Node.js required
```

Additional dependencies used by figures and model-building tools:

```bash
python -m pip install pillow numpy trimesh manifold3d networkx matplotlib
```

## MCP integration

ScaffoldWatch provides MCP tools for compatible clients.

Add the following configuration, replacing `/full/path/to/ScaffoldWatch` with the absolute repository path:

```json
{
  "mcpServers": {
    "scaffoldwatch": {
      "command": "python",
      "args": ["-m", "scaffoldwatch.mcp_server"],
      "cwd": "/full/path/to/ScaffoldWatch"
    }
  }
}
```

If the client ignores `cwd`, add:

```json
"env": {
  "PYTHONPATH": "/full/path/to/ScaffoldWatch"
}
```

Available tools:

- `triage_spectrum`
- `scheduling_status`
- `structure_class`
- `safety_message`

## 3D kit resources

Generate the preview and STL models:

```bash
python kit_model/make_kit.py
```

Generated resources:

- [`kit_model/base.stl`](kit_model/base.stl)
- [`kit_model/lid.stl`](kit_model/lid.stl)
- [`kit_model/kit_preview.png`](kit_model/kit_preview.png)

<p align="center">
  <img src="kit_model/kit_preview.png" alt="ScaffoldWatch 3D sample-holder preview" width="90%">
</p>

The holder is a protective outer structure for an authorised workflow. It is **not certified packaging**, does not make transport or possession lawful, and does not make sample handling safe. Samples must only be handled under the applicable legal authority and laboratory procedures.

## Presentation video

Instructions for rendering the narrated project video are in [`video/README.md`](video/README.md).

The workflow uses:

```bash
python -m pip install kokoro-onnx soundfile playwright numpy
python -m pip install -r requirements.txt -r requirements-analyst.txt
playwright install chromium
```

From the `video/` directory:

```bash
python voice.py <model-dir> <work-dir>
python shots.py <work-dir>
python render.py <work-dir> ScaffoldWatch_video_v2.mp4
```

## Tests and validation

Run the Python test suite:

```bash
python -m pytest -q
```

The repository also includes parity and demonstration checks:

```bash
python scripts/check_parity.py mb.jsonl
node tests/parity.js
node tests/analyst_parity.js
```

## Project structure

```text
scaffoldwatch/       Core engine, rules, similarity, guidance, MCP and analyst
scaffoldwatch/analyst/  Streamlit app, retrieval, tables and chart generation
scripts/             Reference extraction, benchmark, parity and figure generation
tests/               Python and JavaScript tests
demo/                Offline browser application and templates
examples/            Positive, missed and false-positive peak lists
kit_model/           3D sample-holder generator and output models
video/               Presentation-video generation scripts
results/             Evaluation data and publication-ready figures
data/                Reference spectra, ions and supporting knowledge
```

## Input format

Peak-list files contain paired mass-to-charge values and intensities. For example:

```text
395.2329 100
105.0699 45
188.1434 38
```

The precursor `[M+H]+` mass is supplied with `--precursor` unless another source in the application provides it.

ScaffoldWatch needs high-resolution MS/MS data and has an analytical tolerance of approximately 0.005 Da.

## Known limitations

- The reference data and test split are limited.
- No independent nitazene or orphine spectra are available for sensitivity validation.
- The fentanyl benchmark is correlated by compound, instrument, and accession structure.
- Alfentanil and alpha-methylfentanyl show weak recovery in the available evaluation.
- Diagnostic-ion and similarity results can disagree.
- The US scheduling table is small and dated and must not be used as legal advice.
- The system does not propose, modify, optimise, dose, or manufacture molecules.
- Performance depends on precursor accuracy, peak quality, calibration, and matrix effects.

## Safety scope

ScaffoldWatch recognises patterns associated with known compound families. It does not:

- Confirm a compound identity.
- Certify sample safety.
- Replace chain-of-custody procedures.
- Replace laboratory confirmation.
- Provide legal, medical, toxicology, or emergency advice.
- Produce molecules or synthesis procedures.

## Data and licences

Reference spectra and example spectra are derived from [MassBank](https://github.com/MassBank/MassBank-data), primarily under CC BY or CC BY-SA terms. Record-level authors and licence metadata are retained in the project data where supplied.

Signature sources are recorded in [`scaffoldwatch/signatures.py`](scaffoldwatch/signatures.py).

## License and citation

This repository is a research and educational prototype. Add a formal licence before redistribution or deployment if one is required by the project owner.

Suggested citation format:

```text
ScaffoldWatch: Decision-support software for the triage of tandem mass spectra.
GitHub repository: https://github.com/danielmuthama23/ScaffoldWatch
```

## Contributing

Contributions are welcome when they:

- Preserve safety disclaimers and clinician/lab review requirements.
- Include reproducible tests and measured or appropriately labelled data.
- Avoid unverified identity claims or production-safety claims.
- Document data provenance and licence terms.
- Keep AI features separate from the deterministic screening engine.

Before submitting changes, run:

```bash
python -m pytest -q
```

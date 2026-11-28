# ScaffoldWatch

Triage of tandem mass spectra (MS/MS) for three synthetic-opioid families: fentanyl,
nitazene and orphine. **Research prototype.** A flag is a lead for an accredited lab.
"No signal" never means a sample is safe.

## Try it without installing
Open `demo/scaffoldwatch.html` in a web browser. It works offline. Besides screening, it has an
analyst with tables, charts, further analysis and questions, built in the browser without any AI
model. When the same page is published as a Claude artifact it also offers answers from Claude,
off until the viewer switches it on. The page cannot connect to OpenAI; for that, use the Python
app below.

## Run the code (Python 3.10+)
    pip install -r requirements.txt
    python -m pytest -q
    python -m scaffoldwatch analyze examples/carfentanil.txt --precursor 395.2329 --hold-out Carfentanil
    python -m scaffoldwatch status cychlorphine

## AI analyst: ask questions, get tables, charts and analysis
    pip install -r requirements.txt -r requirements-analyst.txt
    python -m scaffoldwatch.analyst app

The app opens at http://localhost:8501 and accepts connections from this computer only.
Pick or upload a spectrum, press **Screen spectrum**, then open **Further analysis** or
**Ask questions**.

### Connect your OpenAI key
Copy `.env.example` to `.env` and put your key after `OPENAI_API_KEY=`. The environment
variable of the same name also works, and takes priority. The app also has a key box that
keeps the key in memory only. Never share or commit `.env`. API use is billed to your OpenAI
account. The default model is `gpt-6.2-sol`; change it with `OPENAI_MODEL`.

Without a key the analyst runs offline: the same tables and charts, keyword search, and a
fixed-form analysis. No AI model is used and nothing leaves the computer.

### Command line
    python -m scaffoldwatch.analyst report examples/carfentanil.txt --hold-out Carfentanil
    python -m scaffoldwatch.analyst ask "Why was it flagged?" --peaks examples/carfentanil.txt
    python -m scaffoldwatch.analyst chat --peaks examples/carfentanil.txt
Add `--offline` to make sure nothing is sent. Results are saved in `analyst_output/`.

### How it works
1. The screening engine produces the verdict. The AI cannot change it.
2. Retrieval (RAG): project documents are cut into passages and searched by keywords and
   OpenAI embeddings. Only passage embeddings are cached, in `.cache/`.
3. The model calls three tools: search the passages, build a table, draw a chart. Code
   computes every table and chart value.
4. Numbers in the written answer are compared with the data the model read, and unmatched
   ones are listed as a warning. This does not prove a matched number is used correctly.
5. Questions about making or changing drugs, avoiding detection, or doses are refused before
   anything is sent. This is a keyword filter backed by model instructions, not a guarantee.

**Privacy:** with a key, questions, sample names, passages and tables built from your sample
(including peak values) are sent to OpenAI. Requests ask OpenAI not to store the response;
OpenAI's own data policy still applies. Do not include personal data.

**Test status:** the OpenAI connection is tested with the official Python library against a
local stand-in server. It has not been run against the live OpenAI service.

## Use it from Claude or another MCP client
Add to the client's MCP configuration, with the full path to this folder:

    {"mcpServers": {"scaffoldwatch": {"command": "python",
      "args": ["-m", "scaffoldwatch.mcp_server"], "cwd": "/full/path/to/scaffoldwatch"}}}

If your client ignores `cwd`, set `"env": {"PYTHONPATH": "/full/path/to/scaffoldwatch"}`.
Tools: `triage_spectrum`, `scheduling_status`, `structure_class`, `safety_message`.

## Rebuild the 3D kit
    python kit_model/make_kit.py      # writes base.stl, lid.stl, kit_preview.png
The holder is not certified packaging. Handle samples only with legal authority.

## Reproduce the benchmark
    git clone https://github.com/MassBank/MassBank-data.git
    git -C MassBank-data checkout a35b0885ace0b48a497650695c31893d10a3b032
    python scripts/extract_massbank.py MassBank-data mb.jsonl
    python scripts/build_reference.py mb.jsonl a35b0885ace0b48a497650695c31893d10a3b032
    python scripts/evaluate.py mb.jsonl
    python scripts/figures.py && python scripts/build_demo.py
    python scripts/check_parity.py mb.jsonl      # needs Node.js

## Results (test half; see results/evaluation.json)
| Method | Fentanyl-class spectra found (of 136) | Other spectra flagged (of 33,062) |
|---|---|---|
| Diagnostic ions | 59 (43%) | 57 (0.17%) |
| Spectral similarity | 91 (67%) | 297 (0.90%) |
| Either | 96 (71%) | 354 (1.07%) |
| Both agree | 54 (40%) | 0 |

## Limits
- Only 8 fentanyl-class compounds in the test half; spectra of one compound are correlated.
- Rule form and thresholds were chosen on the development half.
- No nitazene or orphine spectra in the library: sensitivity for them is **untested**. The
  nitazene rule matches 20 of 25 entries of the table it was written from (not validation).
- The nitazene rule falsely flagged 177 of 33,062 other spectra (0.54%).
- Weak on alfentanil (3 of 21) and alpha-methylfentanyl (6 of 16).
- Needs high-resolution data (rule tolerance 0.005 Da) and a [M+H]+ precursor.
- The US schedule table is small and dated; it is not legal advice.

## Safety scope
The tool recognises known families. It does not propose, modify or optimise molecules.

## Layout
`scaffoldwatch/` engine, rules, similarity, MCP server. `scaffoldwatch/analyst/` AI analyst and web app. `scripts/` data and benchmark.
`tests/` tests. `demo/` browser page. `kit_model/` 3D-printable sample holder.
`data/` reference spectra. `results/` benchmark and figures.

## Data and licences
Reference and example spectra come from MassBank (https://github.com/MassBank/MassBank-data),
CC BY or CC BY-SA; authors and licence are stored per record. Signature sources are listed
in `scaffoldwatch/signatures.py`.
# ScaffoldWatch

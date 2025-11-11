# OWL → Python Code Generator

Generate deterministic Python modules that expose OWL ontology IRIs as `rdflib.URIRef` symbols, with rich Manchester-style axiomatization and annotations embedded as comments. Includes a QC report, coverage diagnostics, and a persistent symbol map to keep names stable across runs.

## Goals
- Turn OWL entities (classes, properties, individuals) into Python-accessible symbols (`URIRef`).
- Prefer human-friendly identifiers based on labels, with deterministic sorting and collision handling.
- Embed annotation text and Manchester OWL axioms as readable comments per entity.
- Maintain stable identifiers across versions via a persisted symbol map JSON file.
Note that reasoning is assumed to have already been performed.

## Installation
Requirements:
- Python 3.11+
- Dependencies (installed automatically if using a package manager):
  - `rdflib`
  - `pyoxigraph` (optional fast backend)
  - `oxigraph` (Python bindings dependency for some environments)

If using a local checkout:
```bash
# Optionally create/activate a virtual environment first
python -m venv .venv && source .venv/bin/activate

# Install dependencies
python -m pip install -U pip
python -m pip install -r <(python - <<'PY'
import tomllib,sys
with open('pyproject.toml','rb') as f:
    print('\n'.join(tomllib.load(f)['project']['dependencies']))
PY
)
```

## Command-line interface
Run the generator as a module:
```bash
python -m owl_to_python.cli \
  --ont PATH/TO/ontology.ttl \
  --namespace http://example.org/ontology/ \
  [options]
```

Options:
- `--ont PATH` (required): Path to the ontology file (any RDF format supported by rdflib).
- `--namespace IRI` (required): Base IRI to include (single namespace).
- `--lang CODE` (repeatable; default: `en`): Preferred label languages in priority order; can be repeated.
- `--emit-style {class|module}` (default: `class`): Emit a class wrapper or module-level constants.
- `--class-name NAME` (optional): Wrapper class name when `--emit-style=class` (e.g., `BFO`). If not set, defaults are applied.
- `--symbol-style {snake|camel}` (default: `camel`): Python identifier style.
- `--out-dir PATH` (default: `out`): Output directory for generated files and QC artifacts.
- `--out-file NAME.py` (optional): Explicit output file name (e.g., `bfo.py`). If not set and `--class-name` is given, the file name defaults to the lowercase class name (e.g., `bfo.py`).
- `--qc-report {stdout|md|json|all}` (default: `stdout`): QC output modes. `all` writes both `qc.md` and `qc.json` in `out/` and prints a console summary.
- `--manchester-comments {true|false}` (default: `true`): Include Manchester axioms in comment blocks.
- `--max-axioms-per-entity N` (default: `0` → unlimited): Limit number of Manchester lines per entity; `0` means no limit.
- `--unsupported-axiom-policy {warn|omit|raw}` (default: `warn`): How to handle unsupported OWL patterns in Manchester rendering.
- `--emit-annotation-properties {true|false}` (default: `false`): Also generate annotation properties as symbols.
- `--name-map PATH` (default: `symbol_map.json`): Path to persistent symbol-map JSON.
  - When `--emit-style class` and `--class-name` are provided and `--name-map` is not explicitly set (or left at the default), the actual filename defaults to `symbol_map_<class>.json` using the lowercase class name, e.g., `symbol_map_bfo.json`.
- `--dry-run` (flag): Generate QC and a preview JSON to stdout without writing files.
- `--backend {rdflib|oxigraph}` (default: `oxigraph`): SPARQL backend. `oxigraph` uses the `pyoxigraph` package when available; otherwise it falls back to `rdflib`.
- `--log-level {DEBUG|INFO|WARNING|ERROR|CRITICAL}` (default: `INFO`): Controls verbosity of progress logging to stderr.

Notes:
- Progress logs are written to stderr; `--dry-run` preview JSON prints to stdout.
- The generator does not follow `owl:imports`; provide a fully materialized ontology if needed.

## Outputs
Unless `--dry-run` is set, a typical run produces:
- Generated Python module in `out/`:
  - When `--emit-style class` and `--class-name BFO`: `out/bfo.py` (class `BFO`), or if `--out-file` is set, that file name.
  - When `--emit-style module`: `out/generated.py` (or `--out-file`), with module-level constants.
- Symbol map JSON (persistent naming):
  - Default: `symbol_map.json` in project root.
  - With `--emit-style class` and `--class-name BFO` and no explicit `--name-map`: `symbol_map_bfo.json`.
- QC artifacts in `out/` (depending on `--qc-report`):
  - Console summary (stdout) always when `stdout` or `all`.
  - `out/qc.md` when `md` or `all`.
  - `out/qc.json` when `json` or `all`.
  - `out/missed_iris.txt`: complete list of namespace IRIs not covered by generation.

### Generated code structure
- Top-of-file reproducibility header with source path, ontology IRI, version IRI, triple count, and graph hash.
- `from rdflib import URIRef` import.
- Either:
  - A class wrapper exposing one attribute per entity: `MyOntology.myClass = URIRef("…")`, or
  - Module-level constants.
- For each symbol, a comment block including:
  - Separator line for readability.
  - Annotations: `label`, optional `alt` labels, `dc11:identifier`, definition/comment/examples/scope notes (full text, no truncation, including language tags).
  - A blank `#` line separator.
  - Manchester axioms (e.g., `SubClassOf`, `EquivalentTo`, domains/ranges, property characteristics), unlimited by default.

## Quality Control (QC)
The QC summary includes:
- Discovered vs. generated counts per kind.
- Total generated symbols and deprecation count.
- Naming stability stats (persisted names) and collision summaries.
- Namespace coverage vs. distinct IRIs within the provided namespace.
- Missed IRIs: per-kind (discovered but not generated) and per-namespace distinct lists, with the full list written to `out/missed_iris.txt`.

## Examples
Generate a BFO wrapper class with full comments and QC to stdout:
```bash
python -m owl_to_python.cli \
  --ont tests/resources/ttl/bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --emit-style class --class-name BFO \
  --qc-report stdout \
  --log-level INFO
```

Use the Oxigraph backend (requires `pyoxigraph`):
```bash
python -m owl_to_python.cli \
  --ont tests/resources/ttl/cco_merged.ttl \
  --namespace http://www.ontologyrepository.com/CommonCoreOntologies/ \
  --backend oxigraph \
  --log-level INFO
```

Dry-run to preview without writing files:
```bash
python -m owl_to_python.cli \
  --ont tests/resources/ttl/bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --dry-run --qc-report stdout
```

## Dependencies
From `pyproject.toml`:
- Python `>=3.11`
- `rdflib>=7.4.0` — RDF graph handling and SPARQL query engine
- `pyoxigraph>=0.5.2` — optional high-performance SPARQL backend
- `oxigraph>=0.5.2` — Oxigraph bindings/runtime (environment dependent)

Optional dev/test tools are not listed here; see `pyproject.toml`/`uv.lock` for details.

## Notes and assumptions
- The generator operates on a single provided graph and does not follow `owl:imports`.
- All annotation texts and axioms printed in comments are complete (no truncation by default). You can limit axioms via `--max-axioms-per-entity`.
- Alt labels are currently capped in comments for brevity (up to two). This can be adjusted if desired.

## Local checkout and uv
If you want to run from a local clone and prefer uv tooling, here are a few options.

### Clone the repository
```bash
git clone https://github.com/your-org/OWLToPythonCodeGenerator.git
cd OWLToPythonCodeGenerator
```

### Option A: One‑off execution with uv (no manual venv)
uv can resolve and install project dependencies on‑the‑fly for a single command. Nothing is written globally; uv uses a cache.
```bash
# Run the CLI directly using uv
uv run -m owl_to_python.cli \
  --ont tests/resources/ttl/bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --emit-style class --class-name BFO \
  --qc-report stdout --log-level INFO
```

- To use the Oxigraph backend (requires `pyoxigraph` to be available), run:
```bash
uv run -m owl_to_python.cli \
  --ont tests/resources/ttl/cco_merged.ttl \
  --namespace "http://www.ontologyrepository.com/CommonCoreOntologies/" \
  --backend oxigraph
```
If `pyoxigraph` isn’t in the cache yet, uv will fetch and build/install it into the run environment automatically.

### Option B: Create a local venv managed by uv
This keeps a `.venv/` in the project so you can iterate repeatedly.
```bash
# Create a local virtual environment
uv venv
source .venv/bin/activate  # on Windows: .venv\\Scripts\\activate

# Install the project and its dependencies in editable mode
uv pip install -e .

# Optional: pin an extra backend
uv pip install pyoxigraph

# Now run the tool
python -m owl_to_python.cli \
  --ont tests/resources/ttl/bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --emit-style class --class-name BFO
```

### Option C: Sync into a managed venv (single command)
If you prefer a single command that ensures `.venv/` matches `pyproject.toml`:
```bash
uv sync
source .venv/bin/activate
```
Then run the CLI as shown above.

### Installing uv
If uv isn’t installed yet, see https://docs.astral.sh/uv/ for platform‑specific instructions. Typical install commands:
- macOS/Linux:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- Windows (PowerShell):
  ```powershell
  iwr https://astral.sh/uv/install.ps1 -UseBasicParsing | iex
  ```

### Notes
- uv respects the dependencies declared in `pyproject.toml`. No separate requirements.txt is necessary.
- Logs are emitted to stderr; when using `--dry-run`, the JSON preview is printed to stdout.
- The generated files are written under `out/` unless `--dry-run` is used.
- When using `--emit-style class` with `--class-name`, the symbol map filename defaults to `symbol_map_<class>.json` (lowercase), unless you pass `--name-map` explicitly.

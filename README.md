# OWL IRI → Python Code Generator

Generate deterministic Python modules that expose OWL ontology IRIs as `rdflib.URIRef` symbols, with rich Manchester-style axiomatization and annotations embedded as comments. This way it is easy to refer to ontology terms in Python code without having to worry about mapping IRIs.

Additionally, the generator generates all annotations and axioms as comments, making it easy to inspect the ontology in Python code.

The tool includes a QC report, coverage diagnostics, and a persistent symbol map to keep names stable across runs if needed. The symbol map can also be used to finetune the generated code for labels like "GMT-8", or label collisions.

Symbol map format:
- New default: a flat JSON object mapping IRI strings to identifiers (no per-kind sections), e.g.:
  ```json
  {
    "http://example.org/onto#MyClass": "MyClass",
    "http://example.org/onto#hasPart": "hasPart_op"
  }
  ```
- Backward compatibility: legacy files that separate entries by kind (e.g., `{"classes": {...}, "object_properties": {...}}`) are still accepted on input. They will be merged and saved back in the new flat form under `out/` by default.

```python
class BFO:
    """Namespace wrapper

    Provides URIRef attributes for ontology entities.
    """

    # === Classes ===
    ####################################################################################
    # kind: Class
    # label: continuant
    # dc11:identifier: 008-BFO
    # skos:definition: (Elucidation) A continuant is an entity that persists, endures,
    #   or continues to exist through time while maintaining its identity (@en)
    # skos:example: A human being; a tennis ball; a cave; a region of space; someone's
    #   temperature (@en)
    #
    # SubClassOf: 'continuant part of' only 'continuant'
    # SubClassOf: 'entity'
    # DisjointWith: 'occurrent'
    continuant = URIRef("http://purl.obolibrary.org/obo/BFO_0000002")

```
## Goals
- Turn OWL entities (classes, properties, individuals) into Python-accessible symbols (`URIRef`).
- Prefer human-friendly identifiers based on labels, with deterministic sorting and collision handling.
- Embed annotation text and Manchester OWL axioms as readable comments per entity.
- Maintain stable identifiers across versions via a persisted symbol map JSON file.
Note that reasoning is assumed to have already been performed.

## TL;DR
Optionally look at the "Installing uv" in the next section, and then install the tool:
```bash
uv tool install --index https://test.pypi.org/simple/ --index-strategy unsafe-best-match owl-iri-code-generator
```
You can now run the tool:
```bash
# Run the CLI directly using uv
owl-iri-code-generator \
--ont bfo-core.ttl \
--namespace http://purl.obolibrary.org/obo/ \
--emit-style class --class-name BFO \
--qc-report stdout \
--log-level INFO
```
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
  
## Command-line interface
Run the generator:
```bash
owl-iri-code-generator \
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
- `--symbol-style {snake|camel|custom}` (default: `custom`): Python identifier style.
  - `custom` is based on camelCase, but with two tweaks:
    - Class symbols start with a capital letter (UpperCamelCase).
    - Individual symbols are ensured to end with a trailing underscore (an underscore is appended if not present).
- `--out-dir PATH` (default: `out`): Output directory for generated files and QC artifacts.
- `--out-file NAME.py` (optional): Explicit output file name (e.g., `bfo.py`). If not set and `--class-name` is given, the file name defaults to the lowercase class name (e.g., `bfo.py`).
- `--qc-report {stdout|md|json|all}` (default: `stdout`): QC output modes. `all` writes both `qc.md` and `qc.json` in `out/` and prints a console summary.
- `--manchester-comments {true|false}` (default: `true`): Include Manchester axioms in comment blocks.
- `--max-axioms-per-entity N` (default: `0` → unlimited): Limit number of Manchester lines per entity; `0` means no limit.
- `--unsupported-axiom-policy {warn|omit|raw}` (default: `warn`): How to handle unsupported OWL patterns in Manchester rendering.
- `--emit-annotation-properties {true|false}` (default: `false`): Also generate annotation properties as symbols.
- `--symbol-map PATH` (default: `symbol_map.json`): Path to persistent symbol-map JSON.
  - By default the symbol map is written under `out/` as `symbol_map.json`.
  - When `--emit-style class` and `--class-name` are provided and `--name-map` is left at the default, the symbol map filename becomes `out/symbol_map_<class>.json` (lowercase class name), e.g., `out/symbol_map_bfo.json`.
- `--dry-run` (flag): Generate QC and a preview JSON to stdout without writing files.
- `--backend {rdflib|oxigraph}` (default: `oxigraph`): SPARQL backend. `oxigraph` uses the `pyoxigraph` package when available; otherwise it falls back to `rdflib`.
- `--log-level {DEBUG|INFO|WARNING|ERROR|CRITICAL}` (default: `INFO`): Controls verbosity of progress logging to stderr.

Notes:
- The generator does not follow `owl:imports`; provide a fully materialized ontology if needed.
- Progress logs are written to stderr; `--dry-run` preview JSON prints to stdout.
- The generated files are written under `out/` unless `--dry-run` is used.
- When using `--emit-style class` with `--class-name` and leaving `--name-map` at its default, the symbol map filename becomes `out/symbol_map_<class>.json` (lowercase). Use `--name-map` to override.

### Generated code structure
- Top-of-file reproducibility header with source path, ontology IRI, version IRI, triple count, and graph hash.
- Either:
  - A class wrapper exposing one attribute per entity: `CLassName.myTerm = URIRef("…")`, or
  - Module-level constants.
- For each symbol, a comment block including:
  - Separator line for readability.
  - Annotations: `label`, optional `alt` labels, `dc11:identifier`, definition/comment/examples/scope notes (full text, no truncation, including language tags).
  - A blank `#` line separator.
  - Manchester axioms (e.g., `SubClassOf`, `EquivalentTo`, domains/ranges, property characteristics), unlimited by default.

## Quality Control (QC) output
The QC summary includes:
- Discovered vs. generated counts per kind.
- Total generated symbols and deprecation count.
- Naming stability stats (persisted names) and collision summaries.
- Namespace coverage vs. distinct IRIs within the provided namespace.
- Missed IRIs: per-kind (discovered but not generated) and per-namespace distinct lists, with the full list written to `out/missed_iris.txt`.

A typical run produces QC artifacts in `out/` (depending on `--qc-report`):
- Console summary (stdout) always when `stdout` or `all`.
- `out/qc.md` when `md` or `all`.
- `out/qc.json` when `json` or `all`.
- `out/missed_iris.txt`: complete list of namespace IRIs not covered by generation.

## Examples
Generate a BFO wrapper class with full comments and QC to stdout:
```bash
owl-iri-code-generator \
  --ont bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --emit-style class --class-name BFO \
  --qc-report stdout \
  --log-level INFO
```

Dry-run to preview without writing files:
```bash
owl-iri-code-generator \
  --ont bfo-core.ttl \
  --namespace http://purl.obolibrary.org/obo/ \
  --dry-run --qc-report stdout
```
## Notes and assumptions
- The generator operates on a single provided graph and does not follow `owl:imports`.
- All annotation texts and axioms printed in comments are complete (no truncation by default). You can limit axioms via `--max-axioms-per-entity`.
- Alt labels are currently capped in comments for brevity (up to two). This can be adjusted if desired.

## One‑off execution with uv
uv can resolve and install project dependencies on‑the‑fly for a single command. Nothing is written globally; uv uses a cache.
```bash
# Run the CLI directly using uv without installation
uv tool run \
--index https://test.pypi.org/simple/ \
--index-strategy unsafe-best-match \
owl-iri-code-generator \
--ont bfo-core.ttl \
--namespace http://purl.obolibrary.org/obo/ \
--emit-style class --class-name BFO \
--qc-report stdout --log-level INFO
```
## Upgrading the tool with uv
If you installed the tool with `uv tool install`, you can upgrade it with:
or, if you want to upgrade:
```bash
uv tool upgrade --index https://test.pypi.org/simple/ --index-strategy unsafe-best-match owl-iri-code-generator
````
## Dependencies
From `pyproject.toml`:
- Python `>=3.11`
- `rdflib>=7.4.0` — RDF graph handling and SPARQL query engine
- `pyoxigraph>=0.5.2` — optional high-performance SPARQL backend
- `oxigraph>=0.5.2` — Oxigraph bindings/runtime (environment dependent)

Optional dev/test tools are not listed here; see `pyproject.toml`/`uv.lock` for details.

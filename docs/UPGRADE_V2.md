# BoundaryForge v2 — real-repository upgrade

## Scope and design

The existing catalog grammar remains operational (`demo`, `generate`, `replay`). The new `real` command implements a second capability family for deterministic, lazy iterator APIs. The same factory and oracle infrastructure process Toolz and NetworkX. The real-repository path is not an LLM wrapper and requires no API key. The adapter declares supported public semantics and evidence; AST discovery checks that the named public signature is present, compatible and does not already contain the proposed keyword. It is deliberately not universal semantic inference for arbitrary repositories.

```mermaid
flowchart TD
 A[Versioned release or supplied clean Git checkout] --> B[Adapter and AST discovery]
 B --> C[Native regression baseline and import path check]
 C --> D[Typed behavioral rules]
 D --> E[Requirements and independent executable oracle]
 E --> F[Change preservation interaction cases]
 F --> G[Freeze oracle and test artifacts]
 G --> H[Generate reference alternative and defect patches]
 H --> I[Native tests and isolated oracle comparisons]
 I --> J[Quality gate and patch replay]
 J --> K[Task package and reproducible evidence]
```

The grammar's stride rule is shared across Toolz `sliding_window` and NetworkX `pairwise`. Different capability profiles define legal inputs and interactions (window size versus cyclic closing pairs); the core oracle is the same baseline-output subsampling operation. Additional rules cover complete batches, synchronized interleaving, sparse record extraction and bounded uniqueness. The adapter identifies candidate operations, not prewritten task patches. The compiler adds optional parameters and executable rule bodies. For Toolz interleave it also updates the existing curried namespace to meet its native API consistency rules. Original tests remain unchanged.

## Provenance

The container could not reach GitHub, so both included release snapshots were recovered from preinstalled Python distributions rather than cloned upstream repositories. Every copied file was SHA-256 checked against the corresponding installed distribution's RECORD. Both original BSD licenses are retained. `real_sources/*_provenance.json` records the version, upstream repository URL, file hashes and explicit lack of an upstream commit ID. Each execution creates a local Git snapshot (or pins a user-supplied clean checkout) and bundles it with its exact commit. The local commit identifies the exact tested tree; it is **not** an upstream Git commit. Fresh local snapshot commits can differ in timestamp, even for identical source content.

Native Toolz tests: `python -m pytest -q toolz/tests toolz/sandbox/tests --disable-warnings -p no:cacheprovider`. Native NetworkX tests are a scoped suite: utility misc, traversal and simple paths; not the entire NetworkX project. NetworkX's test configuration warns about a missing optional loopback backend in this environment; baseline and patch runs use the same configuration. Source import paths are checked in the isolated checkout before tests.

## Oracle independence and validation

Enabled behavior is calculated on the untouched baseline: stride subsamples baseline iterator outputs, complete batches filters baseline tuple sizes, synchronized rounds truncate known finite fixture sequences then invoke the original interleave, missing-field skipping uses the original pluck with a unique sentinel, occurrence caps use prefix counting instead of the candidate's streaming count table. Default behavior is recorded by direct baseline execution. Expected values preserve tuple/list distinctions and iterator shape; invalid option behavior is explicit. The count-guard fixture raises after 4096 elements to detect eager materialization without running indefinitely or exhausting memory. This is a bounded test of laziness, not a proof for all infinite streams.

Before generation, expected results are frozen and hashed. The selected witness suite uses semantic categories and prioritizes invalid inputs and guarded-laziness probes. Both comparison suites have the same case count per task: feature-focused and mixed random sampling. All three include the same native tests for the combined detection metric. Disjoint held-out input fixtures are generated with a different seed and checked; reserved operator variants are not used to select tests. These variants are authored by the same project and are not independently human-certified. They are not equivalent to a blind external study. A candidate label is bounded by the frozen oracle and native tests. Infrastructure failures are not counted as successful mutation kills.

## Reuse and constraints

`python -m boundaryforge real --repo PATH --adapter PATH --trust-repo --out runs/custom` accepts a clean local Git checkout with an adapter compatible with the supported iterator semantics, Python import layout and native test command. Use the existing `generate` command for the separate ordered-record/search adapter. New semantics or repository-specific architecture require new adapter/grammar bindings. No universal language support, upstream approval, actual model benchmark, official task schema or research superiority is claimed.

The `replay` command verifies artifact hashes and the pinned bundle, checks the permitted source paths, applies the supplied patch and runs the native suite and standalone feature tests. Local Git copies/subprocesses are not a security sandbox. Use trusted source and patches only; isolate untrusted code in a restricted container or VM.

## Optional live model evaluation

The included `model-eval` command can submit only the public requirement and permitted baseline source files to an OpenAI-compatible model endpoint, save the candidate patch and execute the real task's hidden tests locally. API keys are read from environment variables, not from source or task artifacts. This command requires explicit source-disclosure and trusted-code flags. Live provider execution was not tested because no model API credentials were provided; do not treat it as measured frontier-model performance.

```powershell
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:BOUNDARYFORGE_MODEL = "YOUR_AVAILABLE_MODEL"
python -m boundaryforge model-eval real_output/sliding_window__step --out runs/model_attempt --trust-repo --allow-source-disclosure
```

For a candidate patch generated in Antigravity or any other coding system, use `replay` directly. Never use unknown model-generated code without an appropriately restricted execution environment.

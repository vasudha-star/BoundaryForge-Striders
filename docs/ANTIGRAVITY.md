# Antigravity — v2 update

Use [START_HERE.md](../START_HERE.md) for the latest real-repository commands. The original demo guidance below is retained for compatibility.

---

# Working in Antigravity

This folder is a normal preloaded source workspace, not an installer or a remote deployment. Open the extracted folder in the IDE. The implementation is already written; the agent should inspect and run it rather than replace it with a scaffold. Use your IDE's available agent/chat panel and terminal. Exact product menus and agent configuration can vary; the project does not depend on Antigravity-specific APIs.

## Paste this instruction into the IDE agent

> You are maintaining BoundaryForge, a Track 1 Coding Task Factory. Read README.md, docs/ARCHITECTURE.md, pyproject.toml, and the existing source. Do not replace the architecture or fabricate experiments. Run `python -m unittest discover -s tests -v`; inspect example_output/summary.json and replay the accepted reference patches. Then run a new demo using a new runs/ output path. Explain any real failures with logs. Keep executable oracle semantics independent of reference code. Do not modify frozen tests merely to make a candidate pass. Do not execute untrusted code or disclose secrets. The organizer's repository and task interface have not been supplied yet; do not assume the example adapter is official. Once I provide them, inspect their actual language, build/test commands, public interfaces, dependencies and output schema. Implement only the required adapter and packaging changes, preserve the core grammar and independent validation, and record all decisions. Before running an external model API, confirm source disclosure and budget with me.

## Competition integration checklist

- [ ] Organizer repo received; record exact Git commit and clean status.
- [ ] Official task interface and test execution policy received.
- [ ] Install and verify native dependencies inside an approved isolated execution environment.
- [ ] Identify a documented deterministic public capability and confirm input/output semantics.
- [ ] Confirm original results can be fully retrieved before transformation; verify pagination and ordering.
- [ ] Adapt the fixture generator to realistic repository-specific valid records where needed.
- [ ] Confirm new options are genuinely absent and features are useful, not just technically possible.
- [ ] Validate trusted transformation semantics separately and freeze requirements and oracle.
- [ ] Generate a reference and alternative implementation; execute native tests and feature tests.
- [ ] Execute faulty variants; review counterexamples and rejection reasons.
- [ ] Map package files to official schema; validate with organizer's own runner.
- [ ] Establish independently labeled held-out patches and strong comparison baseline if time permits.
- [ ] Keep public task inputs separate from evaluator-only artifacts.

## Rules for agent edits

- Never edit expected outputs just to pass tests. A semantic correction requires a new task revision and recomputation of hashes/evidence.
- Do not claim arbitrary repository support. The adapter defines the supported interface and all assumptions.
- Do not silently turn existing buggy behavior into a required invariant; preserve documented semantics only.
- Do not report placeholder performance numbers as real data.
- Keep source files and generated output separate. Generated outputs are immutable evidence of a run.

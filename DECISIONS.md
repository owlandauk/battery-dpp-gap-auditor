# Design decisions

- Use RDFLib, PROV-O and SPARQL to trace claims to documents and inspect shared dependencies. Keep the candidate graph separate from the JSON-LD draft.
- Use deterministic unit conversion and SHACL checks. The model may suggest a mapping with a quote. Reserve dispute resolution for reviewers.
- Version the EV screening profile. Distinguish legal references, local checks and conditions requiring human verification. Track official vocabulary coverage separately.
- Retain the offline CLI. Plan a React and TypeScript interface backed by local FastAPI for private data and a static demo with synthetic fixtures for public exploration.
- Use an English UI with German document support. Prioritize readable evidence comparisons and clear actions. Defer localization and multi-agent orchestration.
- Keep supplier data local by default. Require explicit opt-in for remote extraction. Prioritize offline, hosted model and local model adapters in that order.
- Reserve at least one fifth of engineering time for evaluation. Compare rules, model and hybrid extraction on identical inputs. Include errors and abstentions in the results.

# Current state

v0.2 passed the offline fixtures and browser filter smoke test. v0.3 development now includes claim-level provenance, local regulation metadata, document impact and a read-only API. Run the commands in the README to reproduce them.

The NC-72 fixture contains 28 claims across three files. At 2027-02-18, 18 of 28 required fields have accepted evidence. Withdrawing Engineering.pdf removes support for 11 fields. The German CSV and scanned PDF agree on 400 V.

Next steps in order of dependency

1. Verify the current official data-point source, license and version. Publish a crosswalk with explicit unmapped and conditional fields. Current references use the original 2023 regulation.
2. Build a public document inventory with rights metadata. Separate cell and pack evidence before extending scope.
3. Add a persisted review event and re-audit test before building the React workflow.

Known limits include synthetic-only tests, unverified live model extraction and no persistent reviewer decisions. The local API serves one snapshot at startup. Restart it after rerunning the audit.

---
name: assaygate
description: Render a single-token assay report from a selected local JSON file with source pointers and visible gaps.
license: Apache-2.0
compatibility: "Python 3.8+ and access to the user-selected local evidence file"
metadata:
  version: "0.1.0"
---

# AssayGate

AssayGate is a research aid that reads selected local JSON evidence files, one token at a time. It never executes trades or holds keys or seeds. It offers no investment advice and makes no profit claims. Demo data is synthetic.

Use this skill when explicitly requested. For the sample, use `demo` and the bundled SYNTHETIC evidence.

Stay in the user's project directory and give the full path of `scripts/assaygate.py`, so that relative paths point at the user's files. For example, if this file is `/opt/skills/assaygate/SKILL.md`, render `evidence/token.json` with:

```sh
python3 -I /opt/skills/assaygate/scripts/assaygate.py render --format markdown -- evidence/token.json
```

Use the real location of this file instead of `/opt/skills`. On Windows, replace `python3 -I` with `py -3 -I` and keep the rest.

1. Ask the user to select one relative JSON path if they have not given one. Do not open, inspect, upload, or quote the evidence yourself.
2. Replace `evidence/token.json` with the selected path. Pass the selected path as one literal argument through the host's argument mechanism. If the host cannot pass it literally, stop and give the user the local command form. Use `--format json` for the ledger.
3. Use the CLI output as your source. Show the supplied source pointers, UNPROVEN rows and limits. For exit 2, relay the fixed diagnostic without including user data.

Use [the evidence format](references/evidence-format.md) for schema questions and [the limits](references/limits.md) for interpretation. Do not request credentials, visit citations, synthesize missing evidence, advise on investments, or infer an overall asset verdict.

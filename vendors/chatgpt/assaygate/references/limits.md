# Limits

AssayGate is a research aid that reads selected local JSON evidence files, one token at a time. It never executes trades or holds keys or seeds. It offers no investment advice and makes no profit claims. Demo data is synthetic.

This is not investment advice. AssayGate records supplied observations for one asset. Source authenticity, completeness, accuracy, economic significance and risk signal accuracy are UNPROVEN. SOURCED means the typed observation matched the supported form on the cited lines under the rubric's date rules. A gap remains visible even when all other rows have evidence.

The Python CLI uses local files and has no network client, live feed, telemetry, wallet, trade or signing operation. Never submit keys, recovery phrases, credentials or account exports. The secret filter is heuristic. Host installation, sandbox behavior, data access and handling are UNPROVEN. The CLI renders to stdout, so any redirection and persistence belong to the caller.

## AttestWright handoff

Native AssayGate ledger signing and verification are unsupported. AttestWright's release flow collects JUnit summary evidence and binds the digest of an arbitrary artifact into its statement, with external Ed25519 signing. A ledger file could be supplied as opaque artifact bytes in that separate flow with its required release inputs. Its verification applies to the release statement and artifact digest. It provides no validation of the assay report's claims or sources. An end-to-end handoff is UNPROVEN.

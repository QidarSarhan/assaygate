# Evidence format v1

AssayGate is a research aid that reads selected local JSON evidence files, one token at a time. It never executes trades or holds keys or seeds. It offers no investment advice and makes no profit claims. Demo data is synthetic.

Select one relative path to a regular UTF-8 JSON file beneath the working directory. The input limit is 128 KiB, with eight levels below the root, 512 characters per string, 64 sources, 128 excerpt lines per source and 256 observations. Strings use printable ASCII. Duplicate keys, source IDs and identical observations are invalid. The parser rejects recognizable credential patterns and may also reject innocuous text.

The envelope requires integer `schema_version` (1), boolean `synthetic`, `asset`, `as_of`, `sources` and `observations`. The asset requires `chain` (up to 32 characters) and `identifier` (up to 63). IDs begin with a letter or digit and otherwise use letters, digits, hyphens and underscores. The CLI reserves terms that could read as asset verdicts or trading advice. Timestamps use valid UTC calendar times in `YYYY-MM-DDTHH:MM:SSZ` form.

Sources require `id` (up to 32 characters), `observed_at` and `lines` (ordered strings numbered from 1 within that source). An optional printable ASCII HTTPS `citation` is inert and omitted from the report. Observations require `check_id`, `value`, `source_id`, `start_line`, and `end_line`. Line ranges use one-based inclusive integers. Additional fields are invalid.

Prepare each excerpt from evidence you have the right to use. A supported line follows the exact form `CHAIN ASSET CHECK_ID=VALUE`, using the chain and asset of the assay report, the typed value in canonical decimal or lowercase boolean form, or the literal enum. Excerpt ranges may span several lines. A matched line records what the submitted evidence reports. Keep original provenance outside the tool if the normalized line was transcribed from another format.

| Check ID | Value | Reported risk signal rule |
|---|---|---|
| mint_authority | Boolean | true |
| freeze_authority | Boolean | true |
| holder_concentration | Integer 0–10000 basis points of supply held by the top 10 holders | At least 4000 |
| liquidity_restrictions | Enum `none_reported` or `restricted` | restricted |
| deployer_history | Integer 0–10000 reported prior failed launches | Above zero |
| reported_flows | Signed integer from −10^18 to 10^18, 24-hour net token base units | Below zero |
| paid_visibility | Boolean | true |

The cutoffs and freshness rule are v1 conventions. Each source must be no more than 30 days old relative to `as_of` and cannot be dated after it. With no observation, unknown source, out-of-bounds range, stale or future source, unsupported or mismatched line, or conflicting values, the row is UNPROVEN. Multiple different lines for the same identity and check within a cited range are ambiguous. Supplied pointers, source dates when available, submitted values and reason codes stay visible. A row with any unresolved pointer or conflict stays UNPROVEN and has a null normalized value.

The JSON ledger includes the rubric, Red-Flag Ledger, derived Honesty Ledger counts, and scope limits. Markdown renders the same rows and the reported risk signals. Run the demo to see how the synthetic fixture is interpreted.

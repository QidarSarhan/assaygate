# Security policy

If available, use [GitHub private vulnerability reporting](https://github.com/QidarSarhan/assaygate/security/advisories/new). Keep sensitive details out of public issues. Include your OS, Python version and a minimal synthetic example. Keep keys, seeds, private evidence and account details out of reports and public issues.

AssayGate is a research aid that reads selected local JSON evidence files, one token at a time. It never executes trades or holds keys or seeds. It offers no investment advice and makes no profit claims. Demo data is synthetic.

The offline CLI reads a relative path beneath the working directory, rejects links and limits input to 128 KiB. It treats citations as data. Its credential filter is heuristic and can miss secrets or reject ordinary prose. Remove sensitive material before use. Reports on stdout include identifiers, source pointers, dates and submitted values. Review them before sharing. Host tools and shell redirection may retain output.

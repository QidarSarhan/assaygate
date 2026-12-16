# Security policy

If available, use [GitHub private vulnerability reporting](https://github.com/@@REPO@@/security/advisories/new). Keep sensitive details out of public issues. Include your OS, Python version and a minimal synthetic example. Keep keys, seeds, private evidence and account details out of reports and public issues.

@@SCOPE@@

The offline CLI reads a relative path beneath the working directory, rejects links and limits input to 128 KiB. It treats citations as data. Its credential filter is heuristic and can miss secrets or reject ordinary prose. Remove sensitive material before use. Reports on stdout include identifiers, source pointers, dates and submitted values. Review them before sharing. Host tools and shell redirection may retain output.

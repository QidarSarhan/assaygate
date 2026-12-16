#!/usr/bin/env python3
"""Render an assay report from explicitly selected local evidence."""
import argparse
from contextlib import ExitStack
from datetime import datetime
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlsplit

MAX_BYTES = 128 * 1024
LIMITS = ("Research record limited to supplied excerpts. Source authenticity, accuracy "
          "and completeness are unproven. This is not investment advice.")
CHECKS = {
    "mint_authority": ("Mint authority", (False, True), lambda value: value),
    "freeze_authority": ("Freeze authority", (False, True), lambda value: value),
    "holder_concentration": ("Top 10 holder concentration (bps)", (0, 10000), lambda value: value >= 4000),
    "liquidity_restrictions": ("Liquidity restrictions", ("none_reported", "restricted"), lambda value: value == "restricted"),
    "deployer_history": ("Reported prior failed launches", (0, 10000), lambda value: value > 0),
    "reported_flows": ("Reported 24h net flow (token base units)", (-10**18, 10**18), lambda value: value < 0),
    "paid_visibility": ("Paid visibility", (False, True), lambda value: value),
}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
SECRET = re.compile(
    r"private[\s_-]*key|(?:seed|recovery|mnemonic)[\s_-]*(?:phrase|words)|"
    r"\bmnemonic\b|BEGIN.{0,30}PRIVATE KEY|(?<![0-9a-f])(?:0x)?[0-9a-f]{64}(?![0-9a-f])|"
    r"\b(?:xprv|tprv|yprv|zprv)[1-9A-HJ-NP-Za-km-z]{50,110}\b|"
    r"\[(?:\s*[0-9]{1,3}\s*,){31,63}\s*[0-9]{1,3}\s*\]|"
    r"(?<![1-9A-HJ-NP-Za-km-z])[5KL][1-9A-HJ-NP-Za-km-z]{50,51}(?![1-9A-HJ-NP-Za-km-z])|"
    r"(?<![1-9A-HJ-NP-Za-km-z])[1-9A-HJ-NP-Za-km-z]{80,88}(?![1-9A-HJ-NP-Za-km-z])|"
    r"(?<![a-z])(?:(?!(?:the|and|that|with|from|this|have|for|was|are|has|not|which|lets|can|its)\b)"
    r"[a-z]{3,8}[\s,]+){11,23}(?!(?:the|and|that|with|from|this|have|for|was|are|has|not|which|lets|can|its)\b)"
    r"[a-z]{3,8}(?![a-z])",
    re.IGNORECASE,
)
RESTRICTED_WORDS = re.compile(
    r"(?:^|[-_])(?:buy|sell|safe|scam|guaranteed|certified|compliant)(?:$|[-_])",
    re.IGNORECASE,
)
DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]|CONIN\$|CONOUT\$)(?:\.|$)", re.I)


class InputError(ValueError):
    """An error whose message is independent of the supplied data."""


def require(condition, code):
    if not condition:
        raise InputError(code)


def path_parts(name):
    parts = re.split(r"[/\\]", name)
    require(all(part and part not in (".", "..") and not part.endswith((".", " "))
                and not DEVICE.match(part) and not re.search(r'[:<>"|?*\x00-\x1f]', part)
                for part in parts), "UNSAFE_PATH")
    return parts


def check_regular(info):
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "UNSAFE_PATH")


def read_evidence(stream):
    # The extra byte distinguishes a full file from a truncated prefix, even
    # when the file grows between the metadata check and the read.
    raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "INPUT_SIZE")
    return raw


def read_posix(root, parts):
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        parent = os.open(str(root), directory_flags)
        stack.callback(os.close, parent)
        for part in parts[:-1]:
            parent = os.open(part, directory_flags, dir_fd=parent)
            stack.callback(os.close, parent)
        handle = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(handle, "rb") as stream:
            check_regular(os.fstat(stream.fileno()))
            # Confirm the current visible name still identifies the opened file.
            visible = os.stat(str(root.joinpath(*parts)), follow_symlinks=False)
            require(os.path.realpath(str(root.joinpath(*parts))) == str(root.joinpath(*parts))
                    and os.path.samestat(visible, os.fstat(stream.fileno())), "UNSAFE_PATH")
            return read_evidence(stream)


def read_windows(root, parts):
    import ctypes
    from ctypes import wintypes
    import msvcrt

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = api.CreateFileW
    open_file.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                          wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    open_file.restype = wintypes.HANDLE
    final_path = api.GetFinalPathNameByHandleW
    final_path.argtypes = (wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD)
    final_path.restype = wintypes.DWORD
    close = api.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL
    file_type = api.GetFileType
    file_type.argtypes = (wintypes.HANDLE,)
    file_type.restype = wintypes.DWORD

    def pinned_handle(stack, path, directory):
        info = path.lstat()
        require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "UNSAFE_PATH")
        if directory:
            require(stat.S_ISDIR(info.st_mode), "UNSAFE_PATH")
        else:
            check_regular(info)
        # Pin each component without following reparse points. The sharing mode
        # prevents another handle from replacing it or changing its attributes.
        flags = 0x00200000 | (0x02000000 if directory else 0)
        handle = open_file(str(path), 0x80000000, 1, None, 3, flags, None)
        require(handle not in (None, ctypes.c_void_p(-1).value), "INPUT_IO")
        stack.callback(close, handle)
        buffer = ctypes.create_unicode_buffer(32768)
        size = final_path(handle, buffer, len(buffer), 0)
        require(file_type(handle) == 1 and 0 < size < len(buffer)
                and buffer.value == "\\\\?\\" + str(path)
                and not path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "UNSAFE_PATH")
        return handle

    with ExitStack() as directories:
        parent = root
        pinned_handle(directories, parent, directory=True)
        for part in parts[:-1]:
            parent = parent / part
            pinned_handle(directories, parent, directory=True)
        with ExitStack() as file_handle:
            handle = pinned_handle(file_handle, parent / parts[-1], directory=False)
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
            file_handle.pop_all()  # Ownership transferred to the CRT descriptor.
        with os.fdopen(fd, "rb") as stream:
            check_regular(os.fstat(stream.fileno()))
            return read_evidence(stream)


def bounded_read(root, name):
    parts = path_parts(name)
    if os.name == "nt":
        require(re.fullmatch(r"[A-Za-z]:", root.drive), "UNSAFE_PATH")
    root = root.resolve(strict=True)
    if os.name == "nt":
        require(re.fullmatch(r"[A-Za-z]:", root.drive), "UNSAFE_PATH")
        return read_windows(root, parts)
    require(os.name == "posix" and os.open in os.supports_dir_fd
            and hasattr(os, "O_NOFOLLOW"), "UNSUPPORTED_FILESYSTEM")
    return read_posix(root, parts)


def object_pairs(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "DUPLICATE_KEY")
    return result


def invalid_number(_):
    raise InputError("INVALID_NUMBER")


def integer(text):
    require(len(text.lstrip("-")) <= 19, "INVALID_NUMBER")
    return int(text)


def inspect_data(value, depth=0):
    require(depth <= 8, "NESTING_LIMIT")
    if isinstance(value, str):
        require(len(value) <= 512, "STRING_LIMIT")
        require(not SECRET.search(value), "SECRET_INPUT")
        # The format is ASCII, including the optional inert citation.
        require(all(" " <= char <= "~" for char in value), "INVALID_TEXT")
    elif isinstance(value, dict):
        for key, item in value.items():
            inspect_data(key, depth + 1)
            inspect_data(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            inspect_data(item, depth + 1)


def fields(value, required, optional=()):
    require(isinstance(value, dict) and set(required) <= value.keys()
            and value.keys() <= set(required) | set(optional), "INVALID_FIELDS")


def identifier(value, limit):
    require(isinstance(value, str) and len(value) <= limit and TOKEN.fullmatch(value)
            and not RESTRICTED_WORDS.search(value) and "will-go-up" not in value.lower().replace("_", "-"),
            "INVALID_IDENTIFIER")


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "INVALID_TIMESTAMP")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise InputError("INVALID_TIMESTAMP") from None


def typed(check, value):
    domain = CHECKS[check][1]
    if type(domain[0]) is int:
        return type(value) is int and domain[0] <= value <= domain[1]
    return type(value) is type(domain[0]) and value in domain


def decode(raw):
    require(0 < len(raw) <= MAX_BYTES, "INPUT_SIZE")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs,
                          parse_int=integer, parse_float=invalid_number, parse_constant=invalid_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise InputError("INVALID_JSON") from None
    inspect_data(data)
    fields(data, ("schema_version", "synthetic", "asset", "as_of", "sources", "observations"))
    require(type(data["schema_version"]) is int and data["schema_version"] == 1, "SCHEMA_VERSION")
    require(type(data["synthetic"]) is bool, "INVALID_SYNTHETIC")
    asset = data["asset"]
    fields(asset, ("chain", "identifier"))
    identifier(asset["chain"], 32)
    identifier(asset["identifier"], 63)
    timestamp(data["as_of"])

    sources = {}
    require(isinstance(data["sources"], list) and len(data["sources"]) <= 64, "SOURCE_LIMIT")
    for source in data["sources"]:
        fields(source, ("id", "observed_at", "lines"), ("citation",))
        source_id = source["id"]
        identifier(source_id, 32)
        require(source_id not in sources, "DUPLICATE_SOURCE")
        timestamp(source["observed_at"])
        lines = source["lines"]
        require(isinstance(lines, list) and len(lines) <= 128
                and all(isinstance(line, str) for line in lines), "INVALID_LINES")
        # Catch word sequences split across adjacent excerpt lines.
        require(not SECRET.search(" ".join(lines)), "SECRET_INPUT")
        if "citation" in source:
            citation = source["citation"]
            require(isinstance(citation, str) and re.fullmatch(r"https://[A-Za-z0-9.-]+(?:[/?#][!-~]*)?", citation)
                    and urlsplit(citation).hostname, "INVALID_CITATION")
        sources[source_id] = source

    require(isinstance(data["observations"], list) and len(data["observations"]) <= 256, "OBSERVATION_LIMIT")
    seen = set()
    for observation in data["observations"]:
        fields(observation, ("check_id", "value", "source_id", "start_line", "end_line"))
        check = observation["check_id"]
        require(isinstance(check, str) and check in CHECKS and typed(check, observation["value"]), "INVALID_VALUE")
        identifier(observation["source_id"], 32)
        start, end = observation["start_line"], observation["end_line"]
        require(type(start) is int and type(end) is int and 1 <= start <= end <= 128, "INVALID_RANGE")
        pointer = check, observation["source_id"], start, end, observation["value"]
        require(pointer not in seen, "DUPLICATE_OBSERVATION")
        seen.add(pointer)
    return data


def value_text(value):
    return str(value) if isinstance(value, str) else json.dumps(value)


def observation_reasons(asset, as_of, observation, source):
    if source is None:
        return {"UNKNOWN_SOURCE"}
    start, end = observation["start_line"], observation["end_line"]
    if end > len(source["lines"]):
        return {"RANGE_OUTSIDE_EXCERPT"}
    check = observation["check_id"]
    prefix = "%s %s %s=" % (asset["chain"], asset["identifier"], check)
    expected = prefix + value_text(observation["value"])
    excerpt = source["lines"][start - 1:end]
    matched = {line for line in excerpt if line.startswith(prefix)}
    reasons = set()
    if expected not in matched:
        reasons.add("VALUE_MISMATCH" if matched else "UNSUPPORTED_EXCERPT")
    if len(matched) > 1:
        reasons.add("AMBIGUOUS_EXCERPT")
    age = as_of - timestamp(source["observed_at"])
    if age.days < 0:
        reasons.add("FUTURE_SOURCE")
    elif age.total_seconds() > 30 * 86400:
        reasons.add("STALE_SOURCE")
    return reasons


def ledger(data):
    sources = {source["id"]: source for source in data["sources"]}
    as_of = timestamp(data["as_of"])
    rows = []
    flags = []
    for check, (label, _, is_signal) in CHECKS.items():
        observations = sorted((obs for obs in data["observations"] if obs["check_id"] == check),
                              key=lambda obs: (obs["source_id"], obs["start_line"], obs["end_line"], obs["value"]))
        reasons = set() if observations else {"MISSING_OBSERVATION"}
        values = {obs["value"] for obs in observations}
        if len(values) > 1:
            reasons.add("CONFLICTING_OBSERVATIONS")
        references = []
        for obs in observations:
            source = sources.get(obs["source_id"])
            problems = observation_reasons(data["asset"], as_of, obs, source)
            reasons.update(problems)
            references.append({"source_id": obs["source_id"], "start_line": obs["start_line"],
                               "end_line": obs["end_line"], "observed_at": source["observed_at"] if source else None,
                               "submitted_value": obs["value"], "reason_codes": sorted(problems)})
        value = None if reasons else observations[0]["value"]
        row = {"check_id": check, "label": label, "value": value, "status": "UNPROVEN" if reasons else "SOURCED",
               "references": references, "reason_codes": sorted(reasons)}
        rows.append(row)
        if value is not None and is_signal(value):
            flags.append(dict(row, description="Reported risk signal"))
    return {"schema_version": 1, "asset": {key: data["asset"][key] for key in ("chain", "identifier")},
            "as_of": data["as_of"], "synthetic": data["synthetic"],
            "data_label": "SYNTHETIC" if data["synthetic"] else "USER-SUPPLIED",
            "rubric": rows, "red_flag_ledger": flags,
            "honesty_ledger": {"sourced": sum(row["status"] == "SOURCED" for row in rows),
                              "unproven": sum(row["status"] == "UNPROVEN" for row in rows),
                              "reported_risk_signals": len(flags)},
            "limits": LIMITS}


def row_lines(row, flag=False):
    value = "" if row["value"] is None else " (%s)" % markdown_text(value_text(row["value"]))
    status = row["description"] if flag else row["status"]
    reasons = " [%s]" % ", ".join(row["reason_codes"]) if row["reason_codes"] else ""
    lines = ["- %s: %s%s%s" % (row["label"], status, value, reasons)]
    for ref in row["references"]:
        issues = " [%s]" % ", ".join(ref["reason_codes"]) if ref["reason_codes"] else ""
        lines.append("  - %s lines %d-%d, observed %s, supplied value %s%s" %
                     (markdown_text(ref["source_id"]), ref["start_line"], ref["end_line"],
                      ref["observed_at"] or "unknown", markdown_text(value_text(ref["submitted_value"])), issues))
    return lines


def markdown_text(text):
    # Other Markdown punctuation is excluded by the field-specific validators.
    return text.replace("_", "\\_")


def markdown(report):
    asset = report["asset"]
    counts = report["honesty_ledger"]
    lines = ["# Assay Report", "", "**%s**" % report["data_label"], "",
             "Asset: %s / %s" % (markdown_text(asset["chain"]), markdown_text(asset["identifier"])),
             "As of: %s" % report["as_of"], "", "## Rubric", ""]
    for row in report["rubric"]:
        lines.extend(row_lines(row))
    lines += ["", "## Red-Flag Ledger", ""]
    for row in report["red_flag_ledger"]:
        lines.extend(row_lines(row, flag=True))
    if not report["red_flag_ledger"]:
        lines.append("No reported risk signals in the sourced rows.")
    lines += ["", "## Honesty Ledger", "",
              "%d SOURCED / %d UNPROVEN / %d reported risk signals" %
              (counts["sourced"], counts["unproven"], counts["reported_risk_signals"]),
              "", report["limits"], ""]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, _):
        self.exit(2, "assaygate: USAGE\n")


def demo_location():
    skill_root = Path(__file__).resolve().parents[1]
    bundled = skill_root / "docs" / "demo" / "evidence.json"
    if bundled.is_file():
        return skill_root
    return skill_root.parent.parent


def main(argv=None):
    parser = Parser(prog="assaygate", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("demo", "render", "validate"):
        sub = commands.add_parser(command)
        if command != "demo":
            sub.add_argument("input", metavar="INPUT")
        if command == "validate":
            sub.add_argument("--fail-on-unproven", action="store_true")
        else:
            sub.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            raw = bounded_read(demo_location(), "docs/demo/evidence.json")
        else:
            raw = bounded_read(Path.cwd(), args.input)
        report = ledger(decode(raw))
        code = 0
        if args.command == "validate":
            counts = report["honesty_ledger"]
            payload = {"schema_version": 1, "status": "UNPROVEN" if counts["unproven"] else "SOURCED",
                       "data_label": report["data_label"], "synthetic": report["synthetic"],
                       "honesty_ledger": counts}
            output = json.dumps(payload, indent=2) + "\n"
            code = int(args.fail_on_unproven and counts["unproven"] > 0)
        elif args.format == "json":
            output = json.dumps(report, indent=2) + "\n"
        else:
            output = markdown(report)
        # Write a complete rendered report with LF on every platform. No runtime output files.
        sys.stdout.buffer.write(output.encode("ascii"))
        sys.stdout.buffer.flush()
        return code
    except InputError as exc:
        message = str(exc)
        if message == "INPUT_SIZE":
            message += " (expected 1 to %d bytes)" % MAX_BYTES
        print("assaygate: " + message, file=sys.stderr)
    except (OSError, ValueError):
        print("assaygate: INPUT_OR_OUTPUT_ERROR", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

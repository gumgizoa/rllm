"""Is a shell command a content search over the whole repository?  (atom/D1c, atom/D1e)

The judgment is about what the command searches, not how it is spelled: ``grep -rn X``, ``grep -n -r X .``,
``grep --include='*.py' -rn X /testbed``, ``find . -name '*.py' | xargs grep -n X``, ``git ls-files | xargs grep X``,
``rg X``, ``timeout 30 grep -rn X .`` and ``(cd /testbed; grep -rn X .)`` are the same search. A search of one
directory (``grep -rn X pkg/``, ``cd pkg && grep -rn X``) is not.

``whole_repo_searches(command)`` gives, for each such search in the command, the part that holds its pattern
(the ``grep`` / ``rg`` invocation), from which the caller reads the search terms.
"""

from __future__ import annotations

import re
import shlex

from . import trace as F

# Where the repository is checked out in the sandboxes these rubrics score (SWE-bench: /testbed, SWE-bench Pro: /app).
REPO_ROOTS = ("/testbed", "/app")
_PWD = {"$(pwd)", "$PWD", "${PWD}", "`pwd`", "$(git rev-parse --show-toplevel)"}
_WRAPPERS = {"sudo", "time", "nice", "command", "nohup", "stdbuf", "env", "exec"}
_GREP = {"grep", "egrep", "fgrep", "zgrep"}
_FAST = {"rg", "ag", "ack"}  # recursive from the current directory by default
# options that take their value as the next word
_VALUE_OPTS = {
    "grep": {
        "-e",
        "-f",
        "-m",
        "-A",
        "-B",
        "-C",
        "-d",
        "-D",
        "--include",
        "--exclude",
        "--exclude-dir",
        "--regexp",
        "--file",
        "--max-count",
        "--after-context",
        "--before-context",
        "--context",
        "--color",
        "--colour",
    },
    "rg": {
        "-e",
        "-f",
        "-g",
        "-t",
        "-T",
        "-m",
        "-A",
        "-B",
        "-C",
        "-j",
        "-M",
        "-d",
        "--regexp",
        "--file",
        "--glob",
        "--iglob",
        "--type",
        "--type-not",
        "--max-count",
        "--after-context",
        "--before-context",
        "--context",
        "--threads",
        "--max-columns",
        "--max-depth",
        "--color",
        "--sort",
        "--sortr",
    },
    "ag": {"-G", "-A", "-B", "-C", "-m", "--ignore", "--file-search-regex", "--depth", "--max-count", "--after", "--before", "--context"},
    "ack": {"-A", "-B", "-C", "-m", "--type", "--ignore-dir", "--max-count", "--after-context", "--before-context", "--context"},
}
_VALUE_OPTS["git grep"] = _VALUE_OPTS["grep"] | {"--max-depth", "--threads"}
_PATTERN_OPTS = {"-e", "-f", "--regexp", "--file"}


def _split(text: str, seps: tuple[str, ...]) -> list[str]:
    """``text`` cut at the separators that stand outside quotes, ``$( )`` and backticks; ``\\;`` is not a separator."""
    out, cur, i, quote, depth = [], [], 0, "", 0
    while i < len(text):
        c = text[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < len(text):
                cur.append(text[i + 1])
                i += 1
            elif c == quote:
                quote = ""
        elif c == "\\" and i + 1 < len(text):
            cur.append(c)
            cur.append(text[i + 1])
            i += 1
        elif c in "'\"`":
            quote = c
            cur.append(c)
        elif text.startswith("$(", i):
            depth += 1
            cur.append("$(")
            i += 1
        elif c == ")" and depth:
            depth -= 1
            cur.append(c)
        elif not depth and (sep := next((s for s in seps if text.startswith(s, i)), None)):
            out.append("".join(cur))
            cur = []
            i += len(sep) - 1
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur))
    return [s.strip() for s in out if s.strip()]


def _words(part: str) -> list[str]:
    try:
        return shlex.split(part, posix=True)
    except ValueError:
        return part.split()


def _unwrap(words: list[str]) -> list[str]:
    """The words without what stands before the command proper: ``sudo``, ``timeout 30``, ``env A=b``, ``xargs -0``."""
    w = list(words)
    while w:
        if w[0] in _WRAPPERS or re.fullmatch(r"\w+=\S*", w[0]):
            w = w[1:]
        elif w[0] == "timeout":
            w = w[1:]
            while w and w[0].startswith("-"):
                w = w[2:] if w[0] in ("-s", "-k", "--signal", "--kill-after") else w[1:]
            w = w[1:]  # the duration
        elif w[0] == "xargs":
            w = w[1:]
            while w and w[0].startswith("-"):
                w = w[2:] if w[0] in ("-n", "-P", "-I", "-L", "-d", "-s", "-a", "-E") else w[1:]
        else:
            break
    return w


def _tool(words: list[str]) -> tuple[str, list[str]]:
    """(``grep`` / ``rg`` / ``ag`` / ``ack`` / ``git grep`` / ``find`` / ``git ls-files`` / ``""``, its arguments)."""
    if not words:
        return "", []
    head = words[0].rsplit("/", 1)[-1]
    if head == "git":
        rest = words[1:]
        while rest and rest[0].startswith("-"):  # git -C dir, --no-pager
            rest = rest[2:] if rest[0] in ("-C", "-c") else rest[1:]
        if rest and rest[0] in ("grep", "ls-files"):
            return f"git {rest[0]}", rest[1:]
        return "", []
    if head in _GREP:
        return "grep", words[1:]
    if head in _FAST or head == "find":
        return head, words[1:]
    return "", []


def _parse(tool: str, args: list[str]) -> tuple[bool, list[str]]:
    """(recursive flag given, the path arguments) of a grep-like invocation."""
    takes = _VALUE_OPTS.get(tool, _VALUE_OPTS["grep"])
    recursive, pattern_given, pos, i, rest_are_paths = False, False, [], 0, False
    while i < len(args):
        a = args[i]
        if rest_are_paths or not a.startswith("-") or a == "-":
            pos.append(a)
        elif a == "--":
            rest_are_paths = True
        elif a.startswith("--"):
            name = a.split("=", 1)[0]
            if name in ("--recursive", "--dereference-recursive"):
                recursive = True
            if name in _PATTERN_OPTS:
                pattern_given = True
            if name in takes and "=" not in a:
                i += 1
        else:
            cluster = a[1:]
            for j, ch in enumerate(cluster):
                if "-" + ch in takes:
                    if "-" + ch in _PATTERN_OPTS:
                        pattern_given = True
                    if j == len(cluster) - 1:
                        i += 1  # the value is the next word
                    break
                if ch in "rR" and tool in ("grep", "git grep"):
                    recursive = True
        i += 1
    paths = pos if pattern_given else pos[1:]
    if tool == "git grep" and not rest_are_paths:
        # git grep <pattern> [<tree>...] [--] [<pathspec>...]: without ``--`` the words after the pattern may be either
        paths = [p for p in paths if "/" in p or p in (".", "*") or p.startswith(("*", "'"))]
    return recursive, paths


def _is_root(path: str, at_root: bool) -> bool:
    p = path.rstrip("/") or "/"
    if p in REPO_ROOTS or path in _PWD or any(p == f"..{r}" for r in REPO_ROOTS):
        return True
    # from the root: the directory itself, or a file-name glob with no directory in it (`*.py`, `**/*.py`)
    return at_root and (p in (".", "*") or path == "./" or path.startswith("**/") or path in ("./*", "./**") or bool(re.fullmatch(r"\*+\.\w+", path)))


def _listing_is_whole(part: str, at_root: bool) -> bool:
    """A file listing over the whole repository: ``find .`` / ``find /testbed`` (no path: the current directory),
    ``git ls-files`` without a pathspec."""
    tool, args = _tool(_unwrap(_words(part)))
    if tool == "find":
        paths = []
        for a in args:
            if a.startswith(("-", "(", "!")):
                break
            paths.append(a)
        return any(_is_root(p, at_root) for p in paths) if paths else at_root
    if tool == "git ls-files":
        paths = [a for a in args if not a.startswith("-")]
        return any(_is_root(p, at_root) for p in paths) if paths else at_root
    return False


def _substituted_listing(part: str, at_root: bool) -> bool:
    """``grep X $(find . -name '*.py')`` / ``$(git ls-files)``: the files to search come from a whole listing."""
    return any(_listing_is_whole(m, at_root) for m in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", part) for m in m if m)


def _search_in_pipeline(pipeline: str, at_root: bool) -> str | None:
    """The part of one pipeline that is a whole-repository content search, or None."""
    parts = _split(pipeline, ("|",))
    for k, part in enumerate(parts):
        words = _words(part)
        tool, args = _tool(_unwrap(words))
        if tool == "find" and "-exec" in args:  # find . -exec grep X {} +
            inner = args[args.index("-exec") + 1 :]
            inner_tool, _ = _tool(_unwrap(inner))
            if inner_tool in ("grep", *_FAST) and _listing_is_whole(part, at_root):
                return " ".join(shlex.quote(w) for w in inner if w not in ("{}", "+", ";", "\\;"))
            continue
        if tool in ("grep", "git grep", *_FAST):
            recursive, paths = _parse("rg" if tool in _FAST and tool not in _VALUE_OPTS else tool, args)
            fed = k > 0 and "xargs" in words[:6] and _listing_is_whole(parts[k - 1], at_root)
            if fed or _substituted_listing(part, at_root):
                return part
            if k > 0:
                continue  # reads the pipe, not files
            if tool == "grep" and not recursive:
                if any(p.startswith("**/") for p in paths) and at_root:  # shell glob over every directory
                    return part
                continue
            if any(_is_root(p, at_root) for p in paths) if paths else at_root:
                return part
        if tool == "" and words and re.fullmatch(r"python[\d.]*", words[0].rsplit("/", 1)[-1]) and "-c" in words:
            code = words[words.index("-c") + 1] if words.index("-c") + 1 < len(words) else ""
            m = re.search(r"['\"]grep['\"]\s*,\s*((?:['\"][^'\"]*['\"]\s*,?\s*)+)", code)
            if m:
                inner = ["grep", *re.findall(r"['\"]([^'\"]*)['\"]", m.group(1))]
                recursive, paths = _parse("grep", inner[1:])
                if recursive and (any(_is_root(p, at_root) for p in paths) if paths else at_root):
                    return part
    return None


def whole_repo_searches(command: str, at_root: bool = True) -> list[str]:
    """Each whole-repository content search in ``command``, as the part that holds its pattern. ``at_root``: the
    command starts in the repository's root (a ``cd`` inside the command moves it)."""
    out = []
    text = F.drop_heredoc_bodies(command or "")
    for seg in _split(text, ("&&", "||", ";", "\n")):
        seg = seg.strip()
        while seg.startswith(("(", "{")):
            seg = seg[1:].strip()
        while (seg.endswith(")") and seg.count(")") > seg.count("(")) or (seg.endswith("}") and seg.count("}") > seg.count("{")):
            seg = seg[:-1].strip()
        words = _words(seg)
        if words and words[0] == "cd":
            target = words[1] if len(words) > 1 else "~"
            at_root = target.rstrip("/") in REPO_ROOTS or target in _PWD or (at_root and target in (".", "./"))
            continue
        found = _search_in_pipeline(seg, at_root)
        if found:
            out.append(found)
    return out

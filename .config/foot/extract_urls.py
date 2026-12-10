#!/usr/bin/env python3
import re
import sys

# ASCII-only RFC 3986 URL characters (excludes whitespace, backslashes, quotes,
# angle brackets, pipes, braces, and non-ASCII characters like box-drawing │).
URL_CHARS = r"A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%"

SCHEME_RE = (
    r"(?:(?:https?|ftp|ftps|sftp|ssh|git|git\+ssh|git\+https?|ws|wss|"
    r"file|magnet|ipfs|ipns|gemini|gopher|news)://|mailto:|tel:)"
)

# Match URLs with an explicit scheme, or www.<domain> URLs.
URL_RE = re.compile(
    rf"(?:{SCHEME_RE}[{URL_CHARS}]+|www\.[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::\d+)?(?:/[{URL_CHARS}]*)?)"
)

# Matches a URL (or scheme prefix ending in ://) at the end of a line.
TRAILING_URL_RE = re.compile(
    rf"(?:{SCHEME_RE}[{URL_CHARS}]*|www\.[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::\d+)?(?:/[{URL_CHARS}]*)?)$"
)

STARTS_WITH_SCHEME_RE = re.compile(rf"^{SCHEME_RE}")
LIST_MARKER_RE = re.compile(r"^(?:[-*+>]|\d+[.)])\s")
PROSE_SENTENCE_START_RE = re.compile(r"^[A-Z][a-z]+\s+[a-z]")

LEFT_BORDER_RE = re.compile(r"^(\s*(?:[│┃║]\s*)?)")
RIGHT_BORDER_RE = re.compile(r"(\s*[│┃║]\s*)$")

TRAILING_STRIP_CHARS = ".,;:!?'`"


def parse_line(raw_line: str) -> dict:
    has_right_border = False
    right_tight = False

    m_right = RIGHT_BORDER_RE.search(raw_line)
    if m_right:
        has_right_border = True
        right_tight = m_right.group(1).startswith(("│", "┃", "║"))
        without_right = raw_line[: m_right.start()]
    else:
        without_right = raw_line.rstrip(" \t")

    m_left = LEFT_BORDER_RE.match(without_right)
    prefix = m_left.group(1) if m_left else ""
    has_left_border = any(ch in prefix for ch in ("│", "┃", "║"))
    content = without_right[len(prefix) :]

    return {
        "prefix": prefix,
        "has_left_border": has_left_border,
        "has_right_border": has_right_border,
        "right_tight": right_tight,
        "content": content,
        "stripped_len": len(without_right),
    }


def can_join_continuation(prev: dict, curr: dict, prev_text: str) -> bool:
    curr_content = curr["content"]
    if not curr_content:
        return False

    # Must start with valid URL characters (not whitespace, quotes, brackets, etc.).
    first_ch = curr_content[0]
    if not re.match(rf"[{URL_CHARS}]", first_ch):
        return False

    # Never join list items/blockquotes (e.g. "- item", "> quote", "1. item").
    if LIST_MARKER_RE.match(curr_content):
        return False

    # Match container margins/borders: if either uses a box border, both must,
    # and if neither uses a border, indentation should match (or be close).
    if prev["has_left_border"] != curr["has_left_border"]:
        return False
    if not prev["has_left_border"] and prev["prefix"] != curr["prefix"]:
        return False

    # Check if prev_text ends with a URL or scheme prefix.
    m = TRAILING_URL_RE.search(prev_text)
    if not m:
        return False

    url_tail = m.group(0)

    # If the next line starts with a new URL scheme, only join if the previous
    # line ended right after '=' / '?' / '&' (e.g. redirect_uri=\nhttps://...).
    if STARTS_WITH_SCHEME_RE.match(curr_content) and not url_tail.endswith(("=", "?", "&")):
        return False

    # Strong wrap signals:
    # 1. Previous line hit a right box border without trailing padding.
    if prev["right_tight"]:
        return True

    # 2. Previous line ended mid-scheme/query delimiter.
    if url_tail.endswith(("://", "=", "&", "?", "%")):
        return True

    # 3. Continuation starts with unmistakable URL continuation punctuation
    #    (not followed by a space, e.g. "=consent...", ".com/...", "&state=...").
    if first_ch in "=&?/%+#_~:" and not (len(curr_content) > 1 and curr_content[1] == " "):
        return True

    # 4. Previous line was long enough to be terminal/TUI wrapped.
    if prev["stripped_len"] >= 50:
        # If the continuation has no spaces, it's a pure token continuation.
        if " " not in curr_content:
            return True
        # Otherwise, avoid merging if next line looks like a new capitalized sentence.
        if not PROSE_SENTENCE_START_RE.match(curr_content):
            return True

    return False


def unwrap_lines(text: str) -> list[str]:
    parsed = [parse_line(line) for line in text.splitlines()]
    if not parsed:
        return []

    merged: list[str] = []
    i = 0
    n = len(parsed)
    while i < n:
        acc = parsed[i]["content"]
        prev_info = parsed[i]
        j = i + 1
        while j < n and can_join_continuation(prev_info, parsed[j], acc):
            acc += parsed[j]["content"]
            prev_info = parsed[j]
            j += 1
        merged.append(acc)
        i = j
    return merged


def clean_url(url: str) -> str:
    while url:
        if url[-1] in TRAILING_STRIP_CHARS:
            url = url[:-1]
        elif url[-1] == ")" and url.count(")") > url.count("("):
            url = url[:-1]
        elif url[-1] == "]" and url.count("]") > url.count("["):
            url = url[:-1]
        else:
            break
    return url


def extract_urls(text: str) -> list[str]:
    seen = set()
    urls = []
    for line in unwrap_lines(text):
        for match in URL_RE.finditer(line):
            url = clean_url(match.group(0))
            if url and url not in seen:
                seen.add(url)
                urls.append(url)
    return urls


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    input_text = sys.stdin.read()
    if not input_text:
        return
    urls = extract_urls(input_text)
    if urls:
        print("\n".join(urls))


if __name__ == "__main__":
    main()

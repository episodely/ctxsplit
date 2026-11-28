"""Split long text into overlapping chunks that respect headings, paragraphs and sentences."""
import re, sys, argparse, json

def _units(text):
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        if len(para) > 0:
            out.append(para)
    return out

def _sentences(p):
    return [s for s in re.split(r"(?<=[.!?؟])\s+", p) if s]

def split(text: str, max_chars: int = 2000, overlap: int = 200):
    """Return a list of chunks of at most max_chars (except a single unbreakable word)."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if max_chars < 1 or overlap < 0:
        raise ValueError("max_chars must be at least 1 and overlap cannot be negative")
    if max_chars <= overlap:
        raise ValueError("max_chars must be larger than overlap")
    pieces = []
    for para in _units(text):
        if len(para) <= max_chars:
            pieces.append(para)
            continue
        for s in _sentences(para):
            while len(s) > max_chars:
                cut = s.rfind(" ", 0, max_chars)
                cut = cut if cut > 0 else max_chars
                pieces.append(s[:cut]); s = s[cut:].lstrip()
            pieces.append(s)
    chunks, cur = [], ""
    for p in pieces:
        sep = "\n\n" if cur else ""
        if len(cur) + len(sep) + len(p) <= max_chars:
            cur += sep + p
        else:
            if cur:
                chunks.append(cur)
            tail = cur[-overlap:] if overlap and cur else ""
            if tail:
                sp = tail.find(" ")
                tail = tail[sp + 1:] if sp != -1 else tail
            cur = (tail + " " + p).strip() if tail and len(tail) + 1 + len(p) <= max_chars else p
    if cur:
        chunks.append(cur)
    return chunks

def main(argv=None):
    ap = argparse.ArgumentParser(prog="ctxsplit")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--max-chars", type=int, default=2000)
    ap.add_argument("--overlap", type=int, default=200)
    a = ap.parse_args(argv)
    try:
        text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
        chunks = split(text, a.max_chars, a.overlap)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(chunks, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())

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

def split(text: str, max_chars: int = 2000, overlap: int = None):
    """Return a list of chunks of at most max_chars; an unbreakable word is hard-cut.

    overlap defaults to a quarter of max_chars, capped at 200, so small chunk
    sizes work without also passing an overlap.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if max_chars < 1:
        raise ValueError("max_chars must be at least 1")
    if overlap is None:
        overlap = min(200, max_chars // 4)
    if overlap < 0:
        raise ValueError("overlap cannot be negative")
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

def _decode(data, source):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{source} is not valid UTF-8 (byte {exc.start}); convert it to UTF-8 first")

def read_input(path):
    """Read the input as text, or raise ValueError with a message safe to print."""
    if path is None:
        stream = getattr(sys.stdin, "buffer", None)
        if stream is None:          # already a text stream (tests, some runners)
            return sys.stdin.read()
        return _decode(stream.read(), "stdin")
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except FileNotFoundError:
        raise ValueError(f"no such file: {path}")
    except IsADirectoryError:
        raise ValueError(f"is a directory: {path}")
    except PermissionError:
        raise ValueError(f"permission denied: {path}")
    except OSError as exc:
        raise ValueError(f"could not read {path}: {exc.strerror or exc}")
    return _decode(data, path)

def main(argv=None):
    ap = argparse.ArgumentParser(prog="ctxsplit")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--max-chars", type=int, default=2000)
    ap.add_argument("--overlap", type=int, default=None,
                    help="characters carried into the next chunk (default: a quarter of --max-chars, at most 200)")
    a = ap.parse_args(argv)
    try:
        text = read_input(a.file)
        chunks = split(text, a.max_chars, a.overlap)
    except ValueError as exc:
        print(f"ctxsplit: {exc}", file=sys.stderr)
        return 2
    try:
        print(json.dumps(chunks, ensure_ascii=False, indent=2))
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except BrokenPipeError:
            pass
    return 0

if __name__ == "__main__":
    sys.exit(main())

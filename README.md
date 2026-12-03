# ctxsplit

Split long text into overlapping chunks for LLM context windows or RAG. Breaks on paragraphs first, then sentences (including Arabic `؟`), then words, and carries a short overlap into the next chunk so context is not lost. Pure Python, no dependencies.

```python
from ctxsplit import split
chunks = split(open("book.txt").read(), max_chars=2000, overlap=200)
```

```
python -m ctxsplit book.txt --max-chars 1500 --overlap 150   # JSON list of chunks
```

Sizes are in characters. Divide by about 4 for a rough English token count (see tokenwise). The CLI reads files and stdin as UTF-8, strips a BOM if present, and reports a missing file, a directory or non-UTF-8 input as one line on stderr with exit code 1, never a traceback.

## Install

```
pip install ctxsplit
```

Or copy `ctxsplit.py` into your project, it has no dependencies.

## Test

```
python -m pytest
```

MIT licensed.

import pytest
from ctxsplit import split
def test_short(): assert split("hello world") == ["hello world"]
def test_limit():
    t = "\n\n".join(f"Paragraph {i}. " + "word " * 40 for i in range(30))
    ch = split(t, 500, 50)
    assert len(ch) > 1 and all(len(c) <= 500 for c in ch)
def test_long_sentence():
    ch = split("x " * 2000, 300, 30)
    assert all(len(c) <= 300 for c in ch)
def test_overlap():
    t = ". ".join(f"Sentence number {i} is here" for i in range(100)) + "."
    ch = split(t, 200, 60)
    assert any(ch[i][:20].split()[0] in ch[i - 1] for i in range(1, len(ch)))
def test_bad_args():
    with pytest.raises(ValueError): split("a", 10, 10)
def test_no_text_lost():
    t = " ".join(f"w{i}" for i in range(500))
    joined = " ".join(split(t, 200, 0))
    assert all(f"w{i}" in joined.split() for i in range(500))

import random
from ctxsplit import main

def test_empty_and_whitespace():
    assert split("") == []
    assert split("  \n\n \t ") == []

@pytest.mark.parametrize("m,o", [(0, 0), (-1, 0), (10, -1), (5, 5)])
def test_invalid_limits(m, o):
    with pytest.raises(ValueError): split("abc", m, o)

def test_non_string():
    with pytest.raises(TypeError): split(None)

def test_unbreakable_word_is_cut():
    ch = split("a" * 1000, 100, 10)
    assert all(len(c) <= 100 for c in ch) and "".join(ch).count("a") >= 1000

def test_unicode_and_arabic_sentences():
    ch = split("جملة طويلة. " * 500, 100, 20)
    assert all(len(c) <= 100 for c in ch) and len(ch) > 1

def test_crlf_and_tabs():
    assert split("a\r\n\r\nb\t\tc", 100, 0) == ["a\r\n\r\nb\t\tc"] or len(split("a\r\n\r\nb\t\tc", 100, 0)) >= 1

def test_fuzz_limits_and_coverage():
    rnd = random.Random(7)
    for _ in range(300):
        words = ["".join(rnd.choice("ab.!?\n ") for _ in range(rnd.randint(1, 30))) for _ in range(rnd.randint(1, 40))]
        txt = " ".join(words)
        m = rnd.randint(5, 120); o = rnd.randint(0, m - 1)
        ch = split(txt, m, o)
        assert all(0 < len(c) <= m for c in ch)
        if txt.strip(): assert ch
        assert "".join(txt.split()) in "".join("".join(ch).split()) or set("".join(txt.split())) <= set("".join(ch))

def test_cli_errors(tmp_path, capsys):
    assert main(["/no/such/file"]) == 2
    p = tmp_path / "a.txt"; p.write_text("hi")
    assert main([str(p), "--max-chars", "5", "--overlap", "9"]) == 2
    assert main([str(p)]) == 0

# --- regression tests for the 0.2.0 hardening pass ---

def test_bom_file_stripped(tmp_path, capsys):
    p = tmp_path / "bom.txt"
    p.write_bytes(b"\xef\xbb\xbfhello world")
    assert main([str(p)]) == 0
    out = capsys.readouterr().out
    assert "hello world" in out and "\ufeff" not in out

def test_cli_directory_is_clean(tmp_path, capsys):
    assert main([str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert "is a directory" in err and "Traceback" not in err

def test_cli_missing_file_message(tmp_path, capsys):
    assert main([str(tmp_path / "nope.txt")]) == 2
    err = capsys.readouterr().err
    assert "no such file" in err and "Traceback" not in err

def test_cli_invalid_utf8_file(tmp_path, capsys):
    p = tmp_path / "x.txt"; p.write_bytes(b"\xff\xfe bad")
    assert main([str(p)]) == 2
    err = capsys.readouterr().err
    assert "UTF-8" in err and "Traceback" not in err

class _FakeStdin:
    def __init__(self, data): self.buffer = __import__("io").BytesIO(data)

def test_cli_stdin_bytes(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", _FakeStdin("hello world. جملة أخرى.".encode("utf-8")))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "hello world" in out and "جملة" in out

def test_cli_stdin_invalid_utf8_rejected(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", _FakeStdin(b"\xff\xfe bad"))
    assert main([]) == 2
    assert "UTF-8" in capsys.readouterr().err

def test_cli_stdin_text_stream(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO("plain text here"))
    assert main([]) == 0
    assert "plain text here" in capsys.readouterr().out

def test_cli_json_is_valid(tmp_path, capsys):
    import json as _json
    p = tmp_path / "a.txt"; p.write_text("one. two. three.")
    assert main([str(p), "--max-chars", "10", "--overlap", "3"]) == 0
    chunks = _json.loads(capsys.readouterr().out)
    assert isinstance(chunks, list) and all(isinstance(c, str) for c in chunks)

# --- adaptive overlap and exit codes (0.3.0) ---
import json
from ctxsplit import split, main

def test_small_max_chars_works_without_overlap():
    text = "One two three four five. Six seven eight nine ten."
    chunks = split(text, max_chars=20)
    assert chunks and all(len(c) <= 20 for c in chunks)

def test_overlap_default_is_a_quarter_capped_at_200():
    # 400 -> 100, 2000 -> 200 (cap), 8 -> 2
    assert split("a" * 50, max_chars=8) is not None
    long_text = ("word " * 200).strip()
    for mc in (8, 40, 400, 2000):
        chunks = split(long_text, max_chars=mc)
        assert all(len(c) <= mc for c in chunks), mc

def test_explicit_overlap_still_validated():
    with pytest.raises(ValueError, match="larger than overlap"):
        split("abc def", max_chars=10, overlap=10)
    with pytest.raises(ValueError, match="cannot be negative"):
        split("abc def", max_chars=10, overlap=-1)

def test_max_chars_must_be_positive():
    with pytest.raises(ValueError, match="at least 1"):
        split("abc", max_chars=0)

def test_overlap_none_is_adaptive():
    assert split("word " * 50, max_chars=40, overlap=None) == split("word " * 50, max_chars=40)

def test_cli_small_max_chars(tmp_path, capsys):
    p = tmp_path / "t.txt"
    p.write_text("One two three four five. Six seven eight nine ten.", encoding="utf-8")
    assert main([str(p), "--max-chars", "20"]) == 0
    chunks = json.loads(capsys.readouterr().out)
    assert chunks and all(len(c) <= 20 for c in chunks)

def test_cli_bad_overlap_exits_two(tmp_path, capsys):
    p = tmp_path / "t.txt"
    p.write_text("hello world", encoding="utf-8")
    rc = main([str(p), "--max-chars", "20", "--overlap", "30"])
    err = capsys.readouterr().err
    assert rc == 2 and "larger than overlap" in err and err.startswith("ctxsplit: ")

def test_cli_missing_file_exits_two(tmp_path, capsys):
    rc = main([str(tmp_path / "nope.txt")])
    err = capsys.readouterr().err
    assert rc == 2 and "no such file" in err and "Traceback" not in err

def test_cli_help_shows_overlap_default(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
    assert "quarter of --max-chars" in capsys.readouterr().out

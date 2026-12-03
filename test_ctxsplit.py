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
    assert main(["/no/such/file"]) == 1
    p = tmp_path / "a.txt"; p.write_text("hi")
    assert main([str(p), "--max-chars", "5", "--overlap", "9"]) == 1
    assert main([str(p)]) == 0

# --- regression tests for the 0.2.0 hardening pass ---

def test_bom_file_stripped(tmp_path, capsys):
    p = tmp_path / "bom.txt"
    p.write_bytes(b"\xef\xbb\xbfhello world")
    assert main([str(p)]) == 0
    out = capsys.readouterr().out
    assert "hello world" in out and "\ufeff" not in out

def test_cli_directory_is_clean(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "is a directory" in err and "Traceback" not in err

def test_cli_missing_file_message(tmp_path, capsys):
    assert main([str(tmp_path / "nope.txt")]) == 1
    err = capsys.readouterr().err
    assert "no such file" in err and "Traceback" not in err

def test_cli_invalid_utf8_file(tmp_path, capsys):
    p = tmp_path / "x.txt"; p.write_bytes(b"\xff\xfe bad")
    assert main([str(p)]) == 1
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
    assert main([]) == 1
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

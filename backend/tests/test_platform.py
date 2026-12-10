import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import local_url, local_model, ChatRequest
from services.knowledge import chunks, extract

@pytest.mark.parametrize("url", ["https://example.com", "http://127.0.0.1@evil.com", "http://localhost/path"])
def test_nonlocal_url(url):
    with pytest.raises(ValueError):
        local_url(url)

def test_local_origin():
    assert local_url("http://127.0.0.1:11434/") == "http://127.0.0.1:11434"

def test_cloud_model():
    assert not local_model("example:cloud")

def test_chunking():
    assert chunks("abcdefghij", 5, 1) == ["abcde", "efghi", "ij"]
    with pytest.raises(ValueError):
        chunks("hello", 5, 5)

def test_text():
    assert extract("a.txt", b"hello") == "hello"
    with pytest.raises(ValueError):
        extract("a.exe", b"hello")

def test_request_validation():
    with pytest.raises(ValueError):
        ChatRequest(message="", num_documents=99)

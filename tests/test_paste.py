import pytest
from src.models import ActorInput


def test_override_links():
    parsed = ActorInput.model_validate({
        "targetUrl": "https://mine.example/",
        "competitorUrls": ["https://sample.example"],
        "pastedLinks": "Title https://one.example/a#top\nhttps://one.example/a\nhttps://mine.example\n[Title](https://two.example/b)"
    })
    assert parsed.competitor_urls == ["https://one.example/a", "https://two.example/b"]


def test_paste_only_and_blank():
    assert ActorInput.model_validate({"pastedLinks":"https://one.example"}).competitor_urls == ["https://one.example"]
    assert ActorInput.model_validate({"pastedLinks":" ", "competitorUrls":["test.example"]}).competitor_urls == ["https://test.example"]


@pytest.mark.parametrize("text", ["no link", "https://secret@one.example", "\n".join(f"https://a.example/{i}" for i in range(26))])
def test_bad_paste(text):
    with pytest.raises(ValueError):
        ActorInput.model_validate({"pastedLinks":text,"competitorUrls":["https://sample.example"]})

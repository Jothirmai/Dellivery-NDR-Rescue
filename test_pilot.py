import intelligence as ai
import pytest
from impact import economics


def test_private_route(tmp_path, monkeypatch):
    key = tmp_path / "key"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_KEY_FILE", str(key))
    assert not ai.credential()
    key.write_text("fake-key")
    monkeypatch.setattr(ai, "calls", [])
    answers = iter(["late", "refund"])

    class Reply:
        status_code = 200

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": next(answers)}]}}]}

    def post(url, **kwargs):
        assert kwargs["headers"]["x-goog-api-key"] == "fake-key"
        prompt = kwargs["json"]["contents"][0]["parts"][0]["text"]
        assert prompt.endswith("TRAVEL")
        assert all(
            x not in prompt for x in ("Riya", "9845678123", "560038", "fake-key")
        )
        return Reply()

    monkeypatch.setattr(ai.requests, "post", post)
    assert ai.route("Riya 9845678123 560038 away") == "late"
    assert ai.route("away") is None


def test_policy_and_cost():
    assert "payment-mode" not in ai.policy("Example Limited")["actions"]
    assert economics("300", 4)["unit"] == 75
    assert economics(300, 0)["unit"] is None
    for x in ("NaN", -1, "Infinity"):
        with pytest.raises(ValueError):
            economics(x, 4)


def test_independent_public_desks(monkeypatch, tmp_path):
    import app, tms, sqlite3

    with tms.connect() as db, sqlite3.connect(tmp_path / "isolated.db") as target:
        db.backup(target)
    monkeypatch.setattr(tms, "DB", str(tmp_path / "isolated.db"))
    monkeypatch.setattr(app, "public_demo", True)
    monkeypatch.setattr(app, "live", None)
    monkeypatch.delenv("GEMINI_KEY_FILE", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    first, second = app.app.test_client(), app.app.test_client()
    cid = first.post("/api/demo", json={"journey": "late"}).json["id"]
    assert first.get("/api/cases/" + cid).status_code == 200
    assert second.get("/api/cases/" + cid).status_code == 404
    assert len(second.get("/api/cases").json["rows"]) == 12
    assert len(first.get("/api/cases").json["rows"]) == 13

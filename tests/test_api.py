import time

import pytest
from fastapi.testclient import TestClient

from videoiq import api, store


@pytest.fixture
def client(tmp_path, monkeypatch):
    root = tmp_path / "store"
    monkeypatch.setattr(store, "ROOT", root)
    monkeypatch.setattr(api, "ROOT", root)
    monkeypatch.setenv("VIDEOIQ_DATA", str(root))
    with TestClient(api.app, base_url="http://127.0.0.1") as client:
        yield client


def test_upload_processing_and_delete(client, sample):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").status_code == 200
    assert client.get("/videos/nonexistent").status_code == 404
    assert client.post("/videos", content=b"bad").status_code == 422
    assert (
        client.post("/videos", content=b"bad", headers={"origin": "https://external.invalid"}).status_code
        == 403
    )
    assert client.post("/videos", content=b"bad", headers={"host": "external.invalid"}).status_code == 400
    subtitles = b"1\n00:00:00,000 --> 00:00:01,500\nHinges allow rotation.\n"
    payload = subtitles + sample.read_bytes()
    headers = {"X-Video-Name": "<private>.mp4", "X-Subtitle-Bytes": str(len(subtitles))}
    video = client.post("/videos", content=payload, headers=headers)
    assert video.status_code == 202, video.text
    uid = video.json()["id"]
    assert client.post("/videos", content=payload, headers=headers).json()["id"] == uid
    route = f"/videos/{uid}"
    for _ in range(150):
        result = client.get(route).json()
        if result["status"] not in {"processing", "queued"}:
            break
        time.sleep(0.05)
    assert result["status"] == "ready", result
    assert client.get(route + "/media", headers={"Range": "bytes=0-15"}).status_code == 206
    report = client.get(route + "/report").json()
    frame = next(item for item in report["evidence"] if item["modality"] == "frame")
    assert client.get(route + "/frames/" + frame["id"]).status_code == 200
    assert client.get(route + "/frames/not-a-frame").status_code == 404
    assert client.get(route + "/export").headers["content-type"] == "application/json"
    answer = client.post(route + "/answer", json={"question": "What do hinges do?"}).json()
    assert answer["citations"][0]["video_id"] == uid
    assert client.delete(route).status_code == 204
    assert client.get(route).status_code == 404
    assert not (store.ROOT / uid).exists()
    with store.database() as conn:
        assert conn.execute("SELECT count(*) FROM answers").fetchone()[0] == 0


def test_budget_and_recovery(client, sample, monkeypatch):
    monkeypatch.setattr(api, "MAX_DISK", api.ARTIFACT_RESERVE)
    assert client.post("/videos", content=sample.read_bytes()).status_code == 507


def test_restart_recovery(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    store.initialize()
    with store.database() as conn:
        for status in ("processing", "cancelling"):
            conn.execute("INSERT INTO videos (id,status) VALUES (?,?)", (status, status))
    store.initialize()
    assert store.load_row("processing")["status"] == "queued"
    assert store.load_row("cancelling")["status"] == "cancelled"


def test_queued_cancellation_and_retry(client, sample, monkeypatch):
    monkeypatch.setattr(api, "ARTIFACT_RESERVE", 1)
    client_root = store.ROOT
    with store.database() as conn:
        conn.execute(
            "INSERT INTO videos VALUES (?,?,?,?,?,'cancelled',?,NULL,NULL)",
            (
                "fake",
                "hash",
                "recovery fixture",
                api.probe(sample).model_dump_json(),
                "",
                time.time(),
            ),
        )
    folder = client_root / "fake"
    folder.mkdir()
    (folder / "video").write_bytes(sample.read_bytes())
    retried = client.post("/videos/fake/retry")
    assert retried.status_code == 200
    cancelled = client.post("/videos/fake/cancel")
    assert cancelled.status_code == 200
    for _ in range(100):
        state = client.get("/videos/fake").json()["status"]
        if state == "cancelled":
            break
        time.sleep(0.05)
    assert state == "cancelled"
    assert client.delete("/videos/fake").status_code == 204


def test_interrupted_delete_reconciles_files(tmp_path, monkeypatch):
    from videoiq import store

    monkeypatch.setattr(store, "ROOT", tmp_path)
    store.initialize()
    live_id = "a" * 64
    deleted_id = "b" * 64
    with store.database() as conn:
        conn.execute("INSERT INTO videos (id, status) VALUES (?, 'ready')", (live_id,))
    for video_id in (live_id, deleted_id):
        staged = tmp_path / f"trash-{video_id}"
        staged.mkdir()
        (staged / "video").write_bytes(b"fixture")
    store.initialize()
    assert (tmp_path / live_id / "video").read_bytes() == b"fixture"
    assert not (tmp_path / f"trash-{deleted_id}").exists()

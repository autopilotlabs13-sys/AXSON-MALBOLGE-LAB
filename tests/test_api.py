"""HTTP API: routes, validation, benchmark export and error handling."""

import pytest
from fastapi.testclient import TestClient

from malbolge_lab.api import create_app
from malbolge_lab.library import ProgramLibrary


@pytest.fixture()
def client(tmp_path, library: ProgramLibrary):  # type: ignore[no-untyped-def]
    with TestClient(create_app(library, tmp_path / "api.sqlite3"), base_url="http://127.0.0.1") as c:
        yield c


def test_health_and_programs(client: TestClient) -> None:
    assert client.get("/api/health").json()["status"] == "ok"
    ids = [p["id"] for p in client.get("/api/programs").json()]
    assert ids == ["answer_42", "bottles_99", "cat", "copy_scheffer", "hello_cooke"]


def test_program_detail_includes_source(client: TestClient) -> None:
    body = client.get("/api/programs/hello_cooke").json()
    assert body["source"].startswith("(=<`#9]")


def test_unknown_program_is_404(client: TestClient) -> None:
    assert client.get("/api/programs/nope").status_code == 404


def test_run_library_program(client: TestClient) -> None:
    body = client.post("/api/run", json={"program_id": "hello_cooke"}).json()
    assert body["status"] == "halted" and body["output_text"] == "Hello, world."


def test_run_requires_exactly_one_source(client: TestClient) -> None:
    assert client.post("/api/run", json={}).status_code == 422
    assert client.post("/api/run", json={"source": "(=", "program_id": "cat"}).status_code == 422


def test_run_custom_malformed_source_reports_syntax_error(client: TestClient) -> None:
    body = client.post("/api/run", json={"source": "x="}).json()
    assert body["status"] == "syntax_error"


def test_timeout_above_limit_is_rejected(client: TestClient) -> None:
    assert client.post("/api/run", json={"source": "(=", "timeout_s": 999}).status_code == 422


def test_validate_program(client: TestClient) -> None:
    body = client.post("/api/programs/cat/validate", json={}).json()
    assert body["passed"] is True and len(body["reports"]) == 1


def test_benchmark_create_list_export(client: TestClient) -> None:
    created = client.post("/api/benchmarks", json={"program_id": "hello_cooke", "case_name": "no_input",
                                                   "repeats": 2, "warmup": 0})
    assert created.status_code == 201
    bid = created.json()["id"]
    assert client.get("/api/benchmarks").json()[0]["id"] == bid
    assert client.get(f"/api/benchmarks/{bid}").json()["id"] == bid
    csv_resp = client.get(f"/api/benchmarks/{bid}/export", params={"fmt": "csv"})
    assert csv_resp.headers["content-type"].startswith("text/csv")
    assert len(csv_resp.text.strip().splitlines()) == 3  # header + 2 samples
    json_resp = client.get(f"/api/benchmarks/{bid}/export")
    assert json_resp.json()["id"] == bid


def test_unknown_benchmark_is_404(client: TestClient) -> None:
    assert client.get("/api/benchmarks/does-not-exist").status_code == 404


def test_experiment_with_unknown_benchmark_is_rejected(client: TestClient) -> None:
    resp = client.post("/api/experiments", json={"title": "x", "program_id": "cat", "benchmark_id": "nope"})
    assert resp.status_code == 422


def test_experiment_create_and_list(client: TestClient) -> None:
    resp = client.post("/api/experiments", json={"title": "Run", "program_id": "cat"})
    assert resp.status_code == 201
    assert client.get("/api/experiments").json()[0]["title"] == "Run"


def test_unknown_api_route_is_json_404(client: TestClient) -> None:
    resp = client.get("/api/does-not-exist")
    assert resp.status_code == 404 and resp.json()["detail"]


def test_rebinding_host_header_is_rejected(client: TestClient) -> None:
    # DNS rebinding: a page on evil.example resolving to 127.0.0.1 must not reach the API.
    resp = client.get("/api/health", headers={"host": "evil.example"})
    assert resp.status_code == 400


def test_loopback_host_header_is_accepted(client: TestClient) -> None:
    assert client.get("/api/health", headers={"host": "localhost:8000"}).status_code == 200


def test_post_without_json_content_type_is_refused(client: TestClient) -> None:
    resp = client.post("/api/run", content='{"program_id":"hello_cooke"}',
                       headers={"content-type": "text/plain"})
    assert resp.status_code == 415


def test_delete_method_requires_json_too(client: TestClient) -> None:
    assert client.request("DELETE", "/api/programs/cat", content=b"", headers={"content-type": "text/plain"}).status_code == 415

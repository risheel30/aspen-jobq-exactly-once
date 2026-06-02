def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_get_job(client):
    client.post("/jobs", json={"id": "j1", "payload": "x", "max_retries": 1})
    r = client.get("/jobs/j1")
    assert r.status_code == 200
    assert r.json()["status"] == "pending"


def test_claim_then_complete(client):
    client.post("/jobs", json={"id": "j1", "payload": "x"})
    c = client.post("/claim", params={"worker": "w1"})
    assert c.json()["claimed"]["id"] == "j1"
    client.post("/jobs/j1/complete", params={"worker": "w1"})
    assert client.get("/jobs/j1").json()["status"] == "done"
    assert client.get("/jobs/j1/executions").json()["count"] == 1


def test_claim_returns_nothing_when_empty(client):
    assert client.post("/claim", params={"worker": "w1"}).json()["claimed"] is None


def test_fail_requeues_job(client):
    client.post("/jobs", json={"id": "j1", "payload": "x", "max_retries": 1})
    client.post("/claim", params={"worker": "w1"})
    client.post("/jobs/j1/fail", params={"worker": "w1"})
    assert client.get("/jobs/j1").json()["status"] == "pending"


def test_heartbeat_extends_lease(client):
    client.post("/jobs", json={"id": "j1", "payload": "x"})
    client.post("/claim", params={"worker": "w1"})
    before = client.get("/jobs/j1").json()["lease_expires_at"]
    client.post("/tick", params={"seconds": 10})
    client.post("/jobs/j1/heartbeat", params={"worker": "w1"})
    after = client.get("/jobs/j1").json()["lease_expires_at"]
    assert after > before


def test_cron_job_reschedules_after_complete(client):
    client.post("/jobs", json={"id": "c1", "payload": "x", "kind": "cron", "interval": 60})
    client.post("/claim", params={"worker": "w1"})
    client.post("/jobs/c1/complete", params={"worker": "w1"})
    j = client.get("/jobs/c1").json()
    assert j["status"] == "pending"
    assert j["next_run"] == 60

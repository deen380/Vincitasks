from pathlib import Path


def test_search_sql_injection(client):
    client.post("/tasks", json={"title": "Tâche A"})
    client.post("/tasks", json={"title": "Tâche B"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_import_yaml_refuse_python_object(client):
    payload = "!!python/object/apply:os.system ['true']"
    resp = client.post("/tasks/import", data=payload)
    assert resp.status_code == 400


def test_dev_server_not_exposed():
    source = Path(__file__).parent.parent.joinpath("wsgi.py").read_text()
    assert "debug=True" not in source
    assert "0.0.0.0" not in source

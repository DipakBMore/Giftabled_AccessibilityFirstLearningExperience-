import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

from backend.tests.conftest import auth, register
from services.preferences import DEFAULTS

HTML_PAGE = """<html><head><title>Solar Energy</title><style>body{}</style></head>
<body><nav>Menu</nav><h1>Chapter 1: Sunlight</h1>
<p>Sunlight is a renewable source of energy. For example, solar panels turn sunlight into electricity.</p>
<h2>Chapter 2: Solar Panels</h2>
<p>Solar panels contain photovoltaic cells that convert light directly into power.</p>
</body></html>"""


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def _local_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}/solar"


def test_01_register_and_02_login(client):
    token, email = register(client)
    assert client.get("/api/v1/auth/me", headers=auth(token)).json()["email"] == email
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200 and r.json()["token"]
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrongpass"}).status_code == 401
    assert client.get("/api/v1/notebooks").status_code == 401


def test_03_features_and_04_preferences(client):
    token, _ = register(client)
    features = client.get("/api/v1/accessibility/features").json()
    assert {f["feature_name"] for f in features} == set(DEFAULTS)
    prefs = client.get("/api/v1/accessibility/preferences", headers=auth(token)).json()
    assert prefs == DEFAULTS
    r = client.put("/api/v1/accessibility/preferences/highlight", json={"value": True}, headers=auth(token))
    assert r.status_code == 200 and r.json()["is_enabled"] is True
    r = client.put("/api/v1/accessibility/preferences/speed", json={"value": "Slow"}, headers=auth(token))
    assert r.status_code == 200 and r.json()["configuration"]["value"] == "Slow"
    assert client.get("/api/v1/accessibility/preferences", headers=auth(token)).json()["speed"] == "Slow"
    assert client.put("/api/v1/accessibility/preferences/highlight", json={"value": False}, headers=auth(token)).json()["is_enabled"] is False
    assert client.put("/api/v1/accessibility/preferences/speed", json={"value": "Fast"}, headers=auth(token)).status_code == 422
    bulk = client.put("/api/v1/accessibility/preferences", json={"highlight": True, "motion": True}, headers=auth(token))
    assert bulk.status_code == 200 and bulk.json()["motion"] is True


def test_05_notebooks_and_visibility(client):
    t1, _ = register(client)
    t2, _ = register(client)
    nb = client.post("/api/v1/notebooks", json={"notebook_title": "Water Cycle"}, headers=auth(t1)).json()
    assert nb["visibility"] == "private" and nb["status"] == "draft"
    assert client.get(f"/api/v1/notebooks/{nb['notebook_id']}", headers=auth(t2)).status_code == 404
    assert client.put(f"/api/v1/notebooks/{nb['notebook_id']}", json={"notebook_title": "Changed"}, headers=auth(t2)).status_code == 404
    updated = client.put(f"/api/v1/notebooks/{nb['notebook_id']}",
                         json={"notebook_title": "Water Cycle Updated", "visibility": "public"}, headers=auth(t1))
    assert updated.status_code == 200 and updated.json()["notebook_title"] == "Water Cycle Updated"
    assert client.get(f"/api/v1/notebooks/{nb['notebook_id']}", headers=auth(t2)).status_code == 200
    assert client.delete(f"/api/v1/notebooks/{nb['notebook_id']}", headers=auth(t2)).status_code == 404
    assert client.delete(f"/api/v1/notebooks/{nb['notebook_id']}", headers=auth(t1)).status_code == 204


def test_06_07_08_09_sources_and_chromadb(client):
    t1, _ = register(client)
    nb = client.post("/api/v1/notebooks", json={"notebook_title": "Science"}, headers=auth(t1)).json()
    nb_id = nb["notebook_id"]

    text = ("Chapter 1: Evaporation\nThe sun heats water in rivers and seas. The water turns into vapour and rises. "
            "For example, puddles disappear on a warm afternoon.\n\n"
            "Chapter 2: Condensation\nHigh in the sky the vapour cools and forms clouds. droplets gather together.")
    r = client.post("/api/v1/sources/text", json={"notebook_id": nb_id, "source_title": "Notes",
                                                  "source_text": text}, headers=auth(t1))
    assert r.status_code == 201, r.text
    assert r.json()["processing_status"] == "completed"
    assert r.json()["jobs"][0]["chunk_count"] >= 1
    assert r.json()["jobs"][0]["vector_database"] == "chromadb"

    server, url = _local_url()
    try:
        r = client.post("/api/v1/sources/url", json={"notebook_id": nb_id, "source_url": url}, headers=auth(t1))
        assert r.status_code == 201, r.text
        assert r.json()["processing_status"] == "completed"
    finally:
        server.shutdown()

    content = b"Chapter 3: Rain\nClouds release water as rain, hail or snow. Rainwater fills rivers again."
    r = client.post("/api/v1/sources/upload", data={"notebook_id": nb_id},
                    files={"file": ("rain.txt", io.BytesIO(content), "text/plain")}, headers=auth(t1))
    assert r.status_code == 201, r.text
    assert r.json()["source_type"] == "document" and r.json()["processing_status"] == "completed"

    sources = client.get(f"/api/v1/sources/notebook/{nb_id}", headers=auth(t1)).json()
    assert len(sources) == 3
    assert all(s["processing_status"] == "completed" for s in sources)
    reprocessed = client.post(f"/api/v1/sources/{sources[0]['source_id']}/reprocess", headers=auth(t1))
    assert reprocessed.status_code == 200 and reprocessed.json()["source_version"] == 2
    assert client.post("/api/v1/sources/upload", data={"notebook_id": nb_id},
                       files={"file": ("virus.exe", io.BytesIO(b"x"), "application/octet-stream")},
                       headers=auth(t1)).status_code == 422
    assert client.delete(f"/api/v1/sources/{sources[2]['source_id']}", headers=auth(t1)).status_code == 204


def test_10_11_conversations_and_chapter_teaching(client):
    t1, _ = register(client)
    nb = client.post("/api/v1/notebooks", json={"notebook_title": "Water Cycle"}, headers=auth(t1)).json()
    nb_id = nb["notebook_id"]
    client.post("/api/v1/sources/text", json={"notebook_id": nb_id, "source_text": (
        "Chapter 1: Evaporation\nThe sun heats water in rivers and seas. The water turns into vapour and rises. "
        "For example, wet clothes dry in sunlight.\n\n"
        "Chapter 2: Condensation\nHigh in the sky the vapour cools and forms clouds.\n\n"
        "Chapter 3: Precipitation\nClouds release rain back to the ground."
    )}, headers=auth(t1))
    conv = client.post("/api/v1/conversations", json={"notebook_id": nb_id}, headers=auth(t1)).json()
    conv_id = conv["conversation_id"]

    m1 = client.post(f"/api/v1/conversations/{conv_id}/messages",
                     json={"content": "Teach chapter 1", "intent": "chapter"}, headers=auth(t1)).json()
    assert m1["message_type"] == "chapter"
    assert m1["message_metadata"]["chapter_title"] == "Chapter 1: Evaporation"
    assert m1["message_metadata"]["total_chapters"] == 3
    assert len(m1["sources"]) >= 1

    m2 = client.post(f"/api/v1/conversations/{conv_id}/messages",
                     json={"content": "Next chapter", "intent": "next"}, headers=auth(t1)).json()
    assert m2["message_metadata"]["chapter_title"] == "Chapter 2: Condensation"

    summary = client.post(f"/api/v1/conversations/{conv_id}/messages",
                          json={"content": "Summarize", "intent": "summary"}, headers=auth(t1)).json()
    assert summary["message_type"] == "summary"
    questions = client.post(f"/api/v1/conversations/{conv_id}/messages",
                            json={"content": "Give practice questions", "intent": "question"}, headers=auth(t1)).json()
    assert questions["message_type"] == "question"

    history = client.get(f"/api/v1/conversations/{conv_id}", headers=auth(t1)).json()["messages"]
    assert len(history) == 8
    refs = client.get(f"/api/v1/conversations/{conv_id}/messages/{m1['message_id']}/sources", headers=auth(t1)).json()
    assert len(refs) >= 1


def test_12_to_18_activities_submissions_and_evaluation(client):
    teacher, _ = register(client)
    student, _ = register(client)
    nb = client.post("/api/v1/notebooks", json={"notebook_title": "Private Science"}, headers=auth(teacher)).json()
    client.post("/api/v1/sources/text", json={"notebook_id": nb["notebook_id"],
                                              "source_text": "Water boils at 100 degrees Celsius."}, headers=auth(teacher))

    assignment = client.post("/api/v1/activities", json={"activity_title": "Homework",
                                                         "activity_type": "assignment"}, headers=auth(teacher)).json()
    assert assignment["visibility"] == "private"
    assessment = client.post("/api/v1/activities", json={
        "activity_title": "Water Cycle Assessment", "activity_type": "assessment",
        "visibility": "public", "status": "published", "notebook_id": nb["notebook_id"],
    }, headers=auth(teacher)).json()
    act_id = assessment["activity_id"]

    assert client.put(f"/api/v1/activities/{act_id}", json={"activity_title": "Hacked"}, headers=auth(student)).status_code == 404
    assert client.get(f"/api/v1/activities/{assignment['activity_id']}", headers=auth(student)).status_code == 404

    q1 = client.post(f"/api/v1/activities/{act_id}/questions", json={
        "question_text": "What boils at 100 degrees Celsius?", "question_type": "mcq", "marks": 2,
        "explanation": "Water boils at 100 degrees Celsius.",
    }, headers=auth(teacher)).json()
    assert client.post(f"/api/v1/questions/{q1['question_id']}/options",
                       json={"option_text": "Sand"}, headers=auth(student)).status_code == 404
    wrong = client.post(f"/api/v1/questions/{q1['question_id']}/options",
                        json={"option_text": "Sand"}, headers=auth(teacher)).json()
    right = client.post(f"/api/v1/questions/{q1['question_id']}/options",
                        json={"option_text": "Water", "is_correct": True}, headers=auth(teacher)).json()
    assert wrong["is_correct"] is False and right["is_correct"] is True

    q2 = client.post(f"/api/v1/activities/{act_id}/questions", json={
        "question_text": "Explain evaporation.", "question_type": "descriptive", "marks": 3,
        "expected_answer": "The sun heats water and turns it into vapour.",
    }, headers=auth(teacher)).json()
    assert client.post(f"/api/v1/questions/{q2['question_id']}/options",
                       json={"option_text": "Invalid"}, headers=auth(teacher)).status_code == 422

    student_view = client.get(f"/api/v1/activities/{act_id}", headers=auth(student)).json()
    assert student_view["notebook_id"] is None
    assert all("is_correct" not in opt for q in student_view["questions"] for opt in q["options"])
    assert all("expected_answer" not in q for q in student_view["questions"])

    attempt = client.post(f"/api/v1/activities/{act_id}/attempts", headers=auth(student)).json()
    att_id = attempt["attempt_id"]
    assert client.post(f"/api/v1/attempts/{att_id}/responses", json={
        "question_id": q1["question_id"], "selected_option_ids": [str(uuid4())],
    }, headers=auth(student)).status_code == 422

    result = client.post(f"/api/v1/attempts/{att_id}/submit", json={"responses": [
        {"question_id": q1["question_id"], "selected_option_ids": [right["option_id"]]},
        {"question_id": q2["question_id"], "answer_text": "The sun heats water and turns it into vapour."},
    ]}, headers=auth(student)).json()
    assert result["attempt_status"] == "evaluated"
    assert float(result["obtained_marks"]) == 2.0
    mcq_resp = next(r for r in result["responses"] if r["question_id"] == q1["question_id"])
    assert mcq_resp["feedback"] == "Correct."
    assert client.get(f"/api/v1/attempts/{att_id}/result", headers=auth(student)).json()["obtained_marks"] == result["obtained_marks"]
    assert client.get(f"/api/v1/attempts/{att_id}", headers=auth(teacher)).status_code == 404

    second = client.post(f"/api/v1/activities/{act_id}/attempts", headers=auth(student)).json()
    assert second["attempt_number"] == 2
    result2 = client.post(f"/api/v1/attempts/{second['attempt_id']}/submit", json={"responses": [
        {"question_id": q1["question_id"], "selected_option_ids": [wrong["option_id"]]},
    ]}, headers=auth(student)).json()
    assert float(result2["obtained_marks"]) == 0.0
    assert len(client.get(f"/api/v1/activities/{act_id}/attempts", headers=auth(student)).json()) == 2


def test_19_private_access_restrictions(client):
    owner, _ = register(client)
    other, _ = register(client)
    nb = client.post("/api/v1/notebooks", json={"notebook_title": "Secret"}, headers=auth(owner)).json()
    client.post("/api/v1/sources/text", json={"notebook_id": nb["notebook_id"],
                                              "source_text": "Confidential research notes about alpha particles."},
                headers=auth(owner))
    conv = client.post("/api/v1/conversations", json={"notebook_id": nb["notebook_id"]}, headers=auth(owner)).json()
    client.post(f"/api/v1/conversations/{conv['conversation_id']}/messages",
                json={"content": "Teach chapter", "intent": "chapter"}, headers=auth(owner))

    assert client.get(f"/api/v1/sources/notebook/{nb['notebook_id']}", headers=auth(other)).status_code == 404
    assert client.post("/api/v1/sources/text", json={"notebook_id": nb["notebook_id"], "source_text": "Intrusion"},
                       headers=auth(other)).status_code == 404
    assert client.get(f"/api/v1/conversations/{conv['conversation_id']}", headers=auth(other)).status_code == 404
    assert client.post(f"/api/v1/conversations/{conv['conversation_id']}/messages",
                       json={"content": "leak"}, headers=auth(other)).status_code == 404

    public_act = client.post("/api/v1/activities", json={
        "activity_title": "Public quiz for private notebook", "visibility": "public",
        "status": "published", "notebook_id": nb["notebook_id"],
    }, headers=auth(owner)).json()
    view = client.get(f"/api/v1/activities/{public_act['activity_id']}", headers=auth(other)).json()
    assert view["notebook_id"] is None
    assert "Confidential" not in str(view)

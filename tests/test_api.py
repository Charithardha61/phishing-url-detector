import os, pytest
from fastapi.testclient import TestClient
from api import app, MODEL_PATH

pytestmark = pytest.mark.skipif(not os.path.exists(MODEL_PATH), reason="run python src/train.py first")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    j = client.get("/health").json()
    assert j["status"] == "ok" and j["n_features"] in (18, 36, 37)


def test_features_endpoint(client):
    assert len(client.get("/features").json()) in (18, 36, 37)


def test_legit_scored_lower_than_phishing(client):
    legit = client.post("/predict", json={"url": "https://www.amazon.com/dp/B08N5WRWNW"}).json()
    phish = client.post("/predict", json={"url": "http://secure-login-verify.tk/update"}).json()
    assert legit["category"] != "Phishing"
    assert legit["phishing_probability"] < phish["phishing_probability"]


def test_phishing_detected_with_reasons(client):
    j = client.post("/predict", json={"url": "http://secure-login-verify.tk/update"}).json()
    assert j["category"] == "Phishing" and len(j["shap_explanation"]) > 0
    assert any(r["direction"] == "phishing" for r in j["shap_explanation"])


def test_latency_under_100ms(client):
    client.post("/predict", json={"url": "http://a-b.tk/login"})   # warm-up
    assert client.post("/predict", json={"url": "http://a-b.tk/login"}).json()["latency_ms"] < 100


@pytest.mark.parametrize("bad", ["", "   ", "not a url", "ftp://x.com"])
def test_invalid_input_422(client, bad):
    assert client.post("/predict", json={"url": bad}).status_code == 422


def test_batch_mixed(client):
    j = client.post("/batch", json={"urls": ["https://www.google.com", "bad url", "http://x-login.tk/verify"]}).json()
    assert j["count"] == 3 and "error" in j["results"][1] and j["results"][2]["category"] != "Safe"


def test_batch_limit(client):
    assert client.post("/batch", json={"urls": ["http://a.com"] * 101}).status_code == 422


def test_web_ui_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "Phishing URL Detector" in r.text


def test_report_endpoint(client):
    j = client.get("/report").json()
    assert "model_comparison" in j and "adversarial" in j


def test_reputation_helper():
    import api
    api.STATE["top"] = {"google.com", "bbc.co.uk", "weebly.com"}
    assert api.reputation("https://www.google.com/") == "google.com"
    assert api.reputation("https://news.bbc.co.uk/x") == "bbc.co.uk"
    assert api.reputation("https://abc.weebly.com/") is None       # shared hosting is never trusted
    assert api.reputation("http://www.google.com@evil.tk/") is None  # '@' trick
    assert api.reputation("http://192.168.1.1/") is None
    api.STATE["top"] = set()


def test_features_field_and_security_headers(client):
    r = client.post("/predict", json={"url": "http://secure-login-verify.tk/update"})
    assert len(r.json()["features"]) in (36, 37)
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" in client.get("/").headers


def test_rate_limit(client):
    import api
    old = api.LIMIT
    api.HITS.clear(); api.LIMIT = 3
    codes = [client.post("/predict", json={"url": "http://a-b.tk/x"}).status_code for _ in range(5)]
    api.LIMIT = old; api.HITS.clear()
    assert codes[:3] == [200, 200, 200] and codes[-1] == 429

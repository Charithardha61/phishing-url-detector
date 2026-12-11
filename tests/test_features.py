import pytest
from features import (FEATURE_NAMES, FEATURE_NAMES_V2, extract_features, feature_vector, feature_vector_all,
                      normalize_url, canonicalize_url)


def test_18_features_in_fixed_order():
    assert len(FEATURE_NAMES) == 18
    assert len(feature_vector("https://www.google.com")) == 18


def test_simple_https_url():
    f = extract_features("https://www.google.com")
    assert f["has_https"] == 1 and f["has_ip_address"] == 0 and f["subdomain_count"] == 0
    assert f["domain_length"] == 14 and f["suspicious_word_count"] == 0


def test_ip_host():
    f = extract_features("http://192.168.1.10/login.php")
    assert f["has_ip_address"] == 1 and f["has_https"] == 0 and f["suspicious_word_count"] == 1


def test_suspicious_tld_and_words():
    f = extract_features("http://secure-login-verify.tk/update")
    assert f["has_suspicious_tld"] == 1 and f["hyphen_count"] == 2
    assert f["suspicious_word_count"] == 4        # secure, login, verify, update


def test_at_symbol_and_query():
    f = extract_features("http://www.paypal.com@evil.tk/a?x=1&y=2")
    assert f["at_symbol_count"] == 1 and f["question_count"] == 1 and f["equals_count"] == 2


def test_subdomain_depth_and_cc_tld():
    assert extract_features("http://a.b.example.com")["subdomain_count"] == 2
    assert extract_features("http://shop.example.co.uk")["subdomain_count"] == 1


def test_normalize_adds_scheme():
    assert normalize_url("example.com/x") == "http://example.com/x"


@pytest.mark.parametrize("bad", ["", "   ", "not a url", "ftp://x.com", "http://", "javascript:alert(1)", "http://localhost", "a" * 3000])
def test_invalid_rejected(bad):
    with pytest.raises(ValueError):
        normalize_url(bad)


def test_extended_features():
    assert len(FEATURE_NAMES_V2) == 36 and len(set(FEATURE_NAMES_V2)) == 36
    v = feature_vector_all("http://abc-123.tk/Login?x=1&y=2")
    assert len(v) == 36 and all(isinstance(x, float) for x in v)


def test_canonicalize():
    assert canonicalize_url("HTTPS://Www.Foo.com/") == "http://foo.com"
    assert canonicalize_url("http://foo.com/P?Q=1") == "http://foo.com/p?q=1"

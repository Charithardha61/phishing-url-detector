import random
from augment import augment_url
from features import normalize_url
from model_io import frame
from features import FEATURE_NAMES_V2


def test_augment_changes_and_stays_valid():
    rng = random.Random(1)
    for u in ["http://secure-login-verify.tk/update", "http://abc.com", "http://x.com/a?b=1", "http://192.168.1.1/paypal/login.php"]:
        for _ in range(20):
            v = augment_url(u, rng)
            assert v != u and normalize_url(v) == v


def test_frame_columns():
    df = frame(["http://a-b.tk/login", "http://example.com/a/b"], FEATURE_NAMES_V2)
    assert df.shape == (2, 36) and list(df.columns) == FEATURE_NAMES_V2

from app.utils.normalization import normalize_email, normalize_handle


def test_normalize_email():
    assert normalize_email(" TEST@EXAMPLE.COM ") == "test@example.com"


def test_normalize_handle():
    assert normalize_handle(" @User ") == "@user"
    assert normalize_handle("Bob") == "bob"

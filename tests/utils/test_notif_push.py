import sys
from types import ModuleType, SimpleNamespace


def test_send_push_single_and_multicast(monkeypatch):
    # Inject fake firebase_admin.messaging before importing module
    fake_messaging = SimpleNamespace()

    def fake_send(msg):
        return "msg-id"

    def fake_send_multicast(mm):
        return SimpleNamespace(success_count=2, failure_count=0, responses=["r1", "r2"])

    fake_messaging.send = fake_send
    fake_messaging.send_multicast = fake_send_multicast

    fake_firebase = ModuleType("firebase_admin")
    fake_firebase.messaging = fake_messaging

    monkeypatch.setitem(sys.modules, "firebase_admin", fake_firebase)

    import importlib

    notif = importlib.import_module("app.utils.notif_push")

    single = notif.send(["t1"], "Hi", "Body")
    assert single["success"] == 1

    multi = notif.send(["t1", "t2"], "Hi", "Body")
    assert multi["success"] == 2


def test_send_push_error(monkeypatch):
    fake_messaging = SimpleNamespace()

    def bad_send(msg):
        raise RuntimeError("boom")

    fake_messaging.send = bad_send
    fake_messaging.send_multicast = lambda mm: (_ for _ in ()).throw(RuntimeError("boom"))

    fake_firebase = ModuleType("firebase_admin")
    fake_firebase.messaging = fake_messaging

    monkeypatch.setitem(sys.modules, "firebase_admin", fake_firebase)

    import importlib

    notif = importlib.import_module("app.utils.notif_push")

    res = notif.send(["t1"], "Hi", "Body")
    assert res["success"] == 0
    assert res["failure"] == 1

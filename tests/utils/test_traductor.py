import sys
import asyncio
from types import ModuleType, SimpleNamespace


def test_translate_and_gather(monkeypatch):
    # Inject a fake googletrans module before importing the translator module
    mod = ModuleType("googletrans")

    def Translator(**kwargs):
        return SimpleNamespace(translate=lambda text, dest: SimpleNamespace(text=f"{text}-{dest}"))

    mod.Translator = Translator
    monkeypatch.setitem(sys.modules, "googletrans", mod)

    # Import the module after injecting the fake dependency
    import importlib

    traductor = importlib.import_module("app.utils.traductor")

    result = asyncio.run(traductor._translate("hola", "en"))
    assert result == "hola-en"

    # test parallel translation helper
    r_ca, r_en = asyncio.run(traductor._translate_es_to_val_en("hola"))
    assert r_ca == "hola-ca"
    assert r_en == "hola-en"

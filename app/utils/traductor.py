# app/utils/traductor.py
from functools import partial
import asyncio, inspect
from googletrans import Translator        # googletrans==4.0.0-rc1

translator = Translator(service_urls=["translate.googleapis.com"])

async def _translate(text: str, dest: str) -> str:
    """
    Traduce `text` a `dest` (código ISO: 'ca', 'en', …).
    Funciona tanto si `translator.translate` es síncrono como asíncrono.
    """
    result = translator.translate(text, dest=dest)

    # Si es una coroutine, espera su resultado
    if inspect.isawaitable(result):
        result = await result
    # Si es una llamada bloqueante, la ejecutamos en un hilo aparte
    elif isinstance(result, Exception):  # improbable, safety-net
        raise result
    elif not hasattr(result, "text"):
        # Posible “versión estrictamente síncrona”: muévelo a otro hilo
        result = await asyncio.to_thread(partial(translator.translate, text, dest=dest))

    return result.text

async def _translate_es_to_val_en(text_es: str) -> tuple[str, str]:
    """Devuelve (valenciano, inglés)."""
    return await asyncio.gather(
        _translate(text_es, "ca"),
        _translate(text_es, "en"),
    )

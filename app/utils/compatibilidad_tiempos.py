from datetime import datetime, date
import pytz

try:
    from dateutil.parser import isoparse
    _HAS_DATEUTIL = True
except ImportError:  # pragma: no cover
    _HAS_DATEUTIL = False

def _parse_iso_date(value: str) -> date:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    if _HAS_DATEUTIL:
        try:
            return isoparse(value).date()
        except (ValueError, TypeError):
            pass
    raise ValueError(f"Formato fecha inválido: {value!r}")

def now_spain():
    tz = pytz.timezone("Europe/Madrid")
    return datetime.now(tz).replace(tzinfo=None)  # DATETIME en MySQL no almacena TZ

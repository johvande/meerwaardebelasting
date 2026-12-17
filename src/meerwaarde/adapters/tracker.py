"""Export van een eigen portefeuilletracker: één json-bestand met alle rekeningen en hun volledige historiek.

Het formaat volgt `Account` rechtstreeks, met een kop errond:

    {"format": "meerwaarde-accounts", "version": 1, "source": "portfolio tracker", "created": "2026-12-17",
     "accounts": [{"id": ..., "platform": ..., "label": ..., "instruments": {...}, "trades": [...], "holdings": {...},
                   "splits": {...}, "reference_prices": {...}, "historical_prices": {...}, "realised": [...]}]}

- Prijzen in euro, zonder kosten en taksen, tegen de wisselkoers van de dag van de verrichting (rn. 129).
- `trades` mag de hele historiek bevatten; enkel de verrichtingen vanaf 2026 tellen voor de berekening.
- `holdings` is het huidige aantal volgens de bron. Dan hoeft de gebruiker niets in te vullen.
- `splits` geeft splits met hun verhouding; de verrichtingen staan in de stuks van hun eigen datum.
- `reference_prices` en `historical_prices` zijn per huidig stuk, dus na splits van 2026.
- `realised` zijn resultaten die de bron zelf berekende voor wat deze toepassing niet afspeelt, zoals opties.
"""
import json

from ..models import Account
from .base import Upload

FORMAT = "meerwaarde-accounts"
VERSIONS = {1}


def matches(upload: Upload) -> bool:
    head = upload.text.lstrip()[:400]
    return head.startswith("{") and f'"{FORMAT}"' in head


def read(upload: Upload) -> list[Account]:
    data = json.loads(upload.content.decode("utf-8-sig"))
    if data.get("format") != FORMAT or data.get("version") not in VERSIONS:
        raise ValueError(f"{upload.name}: onbekende versie van het formaat {FORMAT}.")
    source = data.get("source") or upload.name
    accounts = []
    for raw in data.get("accounts", []):
        account = Account.model_validate({"holdings_known": True, "price_source": source, **raw})
        accounts.append(account)
    return accounts

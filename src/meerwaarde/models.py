"""Gemeenschappelijke taal tussen de adapters, de belastingregels en de solver.

Alle prijzen staan in euro, omgerekend tegen de koers van de dag van de verrichting
(circulaire 2026/C/74, rn. 129).
"""
from datetime import date, time
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class Ownership(StrEnum):
    COMMON = "gemeenschappelijk"
    PARTNER_A = "partner_a"
    PARTNER_B = "partner_b"


class Instrument(BaseModel):
    key: str
    name: str
    isin: str | None = None
    currency: str = "EUR"
    symbol: str | None = None  # beurscode zoals het platform die toont, bv. "VWCE:xetr"
    tob: Decimal | None = None  # beurstaks per verrichting, als het platform die toont


class Trade(BaseModel):
    instrument: str
    date: date
    quantity: Decimal  # positief = aankoop, negatief = verkoop
    price: Decimal  # euro per stuk, zonder kosten en taksen
    at: time | None = None  # uur, als het platform dat toont
    note: str = ""


class Split(BaseModel):
    date: date
    ratio: Decimal  # 25 betekent: 1 oud stuk werd 25 nieuwe


class Realised(BaseModel):
    """Een resultaat dat de bron van de export zelf al berekende, voor verrichtingen die deze toepassing niet afspeelt
    (bv. opties). Het telt mee in de winst of het verlies van het jaar, maar is geen positie die je nog kunt verkopen."""

    name: str
    date: date
    quantity: Decimal
    gain: Decimal  # euro, positief = meerwaarde
    isin: str | None = None
    note: str = ""


class Account(BaseModel):
    """Eén effectenrekening. FIFO loopt per rekening (rn. 144)."""

    id: str
    platform: str
    label: str
    instruments: dict[str, Instrument] = Field(default_factory=dict)
    trades: list[Trade] = Field(default_factory=list)
    holdings: dict[str, Decimal] = Field(default_factory=dict)  # huidig aantal stuks
    holdings_known: bool = False  # False: de gebruiker moet de aantallen nog invullen
    last_prices: dict[str, Decimal] = Field(default_factory=dict)  # euro, volgens het rapport zelf
    split_dates: dict[str, date] = Field(default_factory=dict)  # split gezien, verhouding onbekend
    splits: dict[str, list[Split]] = Field(default_factory=dict)  # split met verhouding, volgens de export zelf
    reference_prices: dict[str, Decimal] = Field(default_factory=dict)  # slotkoers 31/12/2025, euro per huidig stuk
    historical_prices: dict[str, Decimal] = Field(default_factory=dict)  # aankoopprijs vóór 2026, euro per huidig stuk
    price_source: str | None = None  # waar reference_prices en historical_prices vandaan komen
    realised: list[Realised] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

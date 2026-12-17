"""Export van een eigen tracker (meerwaarde-accounts). Alle gegevens zijn verzonnen."""
import json
from datetime import date
from decimal import Decimal as D

import pytest

from meerwaarde.adapters import read_file
from meerwaarde.advice import Request, advise

KEY, OPTION = "IE00TEST0001", "XX OPT 2026"


def export(**account):
    base = {"id": "Broker EUR", "platform": "Broker", "label": "Broker EUR",
            "instruments": {KEY: {"key": KEY, "isin": KEY, "name": "Testfonds", "tob": "0.0012"}},
            "trades": [
                {"instrument": KEY, "date": "2024-03-01", "quantity": "50", "price": "40"},  # vóór 2026: telt niet
                {"instrument": KEY, "date": "2026-02-02", "quantity": "-20", "price": "60"}],
            "holdings": {KEY: "30"}, "reference_prices": {KEY: "50"}, "historical_prices": {KEY: "40"}}
    base.update(account)
    return json.dumps({"format": "meerwaarde-accounts", "version": 1, "source": "mijn tracker",
                       "created": "2026-12-17", "accounts": [base]}).encode()


def test_export_is_recognised_with_holdings_and_prices():
    [account] = read_file("tracker.json", export())
    assert account.holdings_known is True
    assert account.holdings == {KEY: D(30)}
    assert account.reference_prices == {KEY: D(50)}
    assert account.price_source == "mijn tracker"
    assert len(account.trades) == 2


def test_unknown_version_is_refused():
    raw = json.loads(export())
    raw["version"] = 99
    with pytest.raises(ValueError, match="versie"):
        read_file("tracker.json", json.dumps(raw).encode())  # read_file laat de fout door; de webserver toont ze


def calculate(account, **prices):
    data = account.model_dump(mode="json") | {"ownership": "partner_a"}
    price = {"year_end": "50", "now": "70", "historical": "40"} | prices
    return advise(Request(accounts=[data], prices={KEY: price}), today=date(2026, 12, 17))


def test_full_history_only_counts_2026_and_imported_results_are_added():
    [account] = read_file("tracker.json", export(realised=[
        {"name": "XX put 100 18/09/2026", "date": "2026-09-18", "quantity": "1", "gain": "300", "note": "optie verkocht"},
        {"name": "XX put 90 18/09/2025", "date": "2025-09-18", "quantity": "1", "gain": "999", "note": "vorig jaar"}]))
    result = calculate(account)
    assert not result["problems"]
    # 20 x (60 - 50) uit de verrichtingen, 300 overgenomen; het resultaat van 2025 telt niet
    assert float(result["partners"][0]["before"]["net"]) == 500
    assert [(s["name"], s["price"]) for s in result["sales"]] == [("Testfonds", D(60)), ("XX put 100 18/09/2026", None)]
    assert "overgenomen uit mijn tracker: optie verkocht" in result["evidence_csv"]


def test_a_split_from_the_export_wins_over_the_price_source():
    # 1 oud stuk werd 2 nieuwe op 1 juli; de verkoop van februari staat nog in oude stukken
    [account] = read_file("tracker.json", export(
        holdings={KEY: "60"}, reference_prices={KEY: "25"}, splits={KEY: [{"date": "2026-07-01", "ratio": "2"}]}))
    result = calculate(account, year_end="25", historical=None)
    assert not result["problems"]
    assert result["opening"]["Broker EUR"][KEY] == D(100)  # 60 nu + 40 verkocht, in nieuwe stukken
    assert float(result["partners"][0]["before"]["net"]) == 200  # 40 x (30 - 25)

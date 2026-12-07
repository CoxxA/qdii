import json
import pathlib

import scripts.build as build
from scripts.qdii import fetch

FIX = pathlib.Path(__file__).parent / "fixtures"


def load_rate(code):
    with open(FIX / f"rate_{code}.json", encoding="utf-8") as f:
        return json.load(f)["Datas"]


def _stub_fetch(monkeypatch, rate):
    monkeypatch.setattr(fetch, "fetch_rate_info", lambda code: rate)
    monkeypatch.setattr(fetch, "fetch_base_info", lambda code: {"JJGS": "天弘基金"})
    monkeypatch.setattr(fetch, "fetch_alipay_html", lambda code: None)
    monkeypatch.setattr(build.time, "sleep", lambda s: None)


def test_backfill_022525_from_morningstar(monkeypatch):
    """022525 东财 MAXSG 为空 → 走晨星个人代销 100 元，标记 morningstar。"""
    _stub_fetch(monkeypatch, load_rate("022525"))
    calls = []
    monkeypatch.setattr(
        build, "fetch_morningstar_limit",
        lambda code: calls.append(code) or 100.0,
    )
    rec = build.build_record({"code": "022525", "name": "天弘纳斯达克100指数发起(QDII)D", "index": "NDX100", "share_class": "D"})
    assert rec["max_buy"] == 100.0
    assert rec["max_buy_source"] == "morningstar"
    assert calls == ["022525"]


def test_eastmoney_limit_needs_no_morningstar(monkeypatch):
    """东财给了限额就不查晨星，来源记 eastmoney。"""
    rate = dict(load_rate("022525"))
    rate["MAXSG"] = "10"
    _stub_fetch(monkeypatch, rate)
    monkeypatch.setattr(build, "fetch_morningstar_limit",
                        lambda code: (_ for _ in ()).throw(AssertionError("不应调用晨星")))
    rec = build.build_record({"code": "022525", "name": "x", "index": "NDX100", "share_class": "D"})
    assert rec["max_buy"] == 10.0
    assert rec["max_buy_source"] == "eastmoney"


def test_suspended_fund_needs_no_morningstar(monkeypatch):
    """暂停申购不补查：晨星不应被调用，限额仍为 None。"""
    _stub_fetch(monkeypatch, load_rate("050025"))
    monkeypatch.setattr(build, "fetch_morningstar_limit",
                        lambda code: (_ for _ in ()).throw(AssertionError("不应调用晨星")))
    rec = build.build_record({"code": "050025", "name": "x", "index": "NDX100", "share_class": "A"})
    assert rec["status"] == "暂停申购"
    assert rec["max_buy"] is None
    assert rec["max_buy_source"] is None


def test_morningstar_unlimited_keeps_none(monkeypatch):
    """晨星返回无限制（None）时，限额仍为 None，来源仍为 None。"""
    _stub_fetch(monkeypatch, load_rate("022525"))
    monkeypatch.setattr(build, "fetch_morningstar_limit", lambda code: None)
    rec = build.build_record({"code": "022525", "name": "x", "index": "NDX100", "share_class": "D"})
    assert rec["max_buy"] is None
    assert rec["max_buy_source"] is None

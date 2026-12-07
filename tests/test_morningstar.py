import pathlib

from scripts.qdii.morningstar import (
    fetch_morningstar_limit,
    parse_morningstar_agency_limit,
)

FIX = pathlib.Path(__file__).parent / "fixtures"


def page(agency, direct):
    """晨星费用表那行的最小复现：页面顶部也有单日申购限额，别取错。"""
    return f"""
    <html><body>
    <div>单日申购限额 {agency}</div>
    <table><tr><td>单日申购限额</td><td>个人代销</td><td>{agency}</td>
    <td>个人直销</td><td>{direct}</td></tr></table>
    </body></html>
    """


def test_022525_agency_100_direct_unlimited():
    """022525：个人代销 100 元、个人直销无限制，必须取 100，不能取无限制。"""
    with open(FIX / "morningstar_022525.html", encoding="utf-8") as f:
        assert parse_morningstar_agency_limit(f.read()) == 100.0


def test_thousands_separator():
    assert parse_morningstar_agency_limit(page("1,000元", "1,000元")) == 1000.0


def test_200_agency():
    assert parse_morningstar_agency_limit(page("200元", "200元")) == 200.0


def test_unlimited_agency_is_none_not_zero():
    """032025 / 030171：个人代销无限制，保持 None，别当 0，也别当无限大。"""
    assert parse_morningstar_agency_limit(page("无限制", "无限制")) is None


def test_no_fee_table_row_is_none():
    """只有页面顶部的“单日申购限额 100元”，没有费用表个人代销行 → 取不到。"""
    assert parse_morningstar_agency_limit(
        "<html><body><div>单日申购限额 100元</div></body></html>"
    ) is None


def test_empty_page_is_none():
    assert parse_morningstar_agency_limit("") is None
    assert parse_morningstar_agency_limit(None) is None


def test_fetch_returns_none_on_http_failure():
    assert fetch_morningstar_limit("022525", http_get=lambda url: None) is None


def test_fetch_parses_page():
    calls = []

    def fake_get(url):
        calls.append(url)
        return page("100元", "无限制")

    assert fetch_morningstar_limit("022525", http_get=fake_get) == 100.0
    assert calls == ["https://www.morningstar.cn/fund/022525.html"]

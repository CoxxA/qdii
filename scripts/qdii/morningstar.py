"""晨星中国补查：东财 FundRateInfo 不给 D/I/T/F 类份额限额时用。

根因（2026-12-07 实测）：东财接口对天弘纳斯达克 100 D（022525）等
D/I/T/F 类份额返回 MAXSG=""，页面只能显示“未披露”，但基金实际有限额。
晨星基金页是服务端直出的静态 HTML，普通请求 + 浏览器 UA 即可拿到。

关键口径：
- 必须取费用表里“单日申购限额”那行的“个人代销”，那是代销渠道
  （支付宝 / 天天基金等）口径；“个人直销”通常宽松得多甚至无限制，
  取错会把限额读成无限大。022525 就是个人代销 100 元、个人直销无限制。
- 晨星只补数字，不补可买性：支付宝能不能买仍以蚂蚁基金的 alipay
  字段为准（例如 021000 个人代销 200 元，但支付宝不可售）。
- “无限制”返回 None：保持未披露，别当 0，也别当无限大。
- 只在东财 max_buy 为 null 且状态为“限大额”或“开放申购”时调用，
  暂停申购的一律不补。
"""
import html
import re

from . import fetch

# 费用表那行的文本形态（去标签、压空白后）：
#   单日申购限额 个人代销 100元 个人直销 无限制
_AGENCY_RE = re.compile(
    r"单日申购限额\s+个人代销\s+([\d,]+元|无限制)\s+个人直销\s+([\d,]+元|无限制)"
)


def _strip_text(page):
    return " ".join(
        html.unescape(re.sub(r"<[^>]+>", " ", page or "")).split()
    )


def parse_morningstar_agency_limit(page):
    """晨星页面 HTML → 个人代销单日申购限额（元）；无限制 / 取不到返回 None。"""
    m = _AGENCY_RE.search(_strip_text(page))
    if not m or m.group(1) == "无限制":
        return None
    try:
        return float(m.group(1).replace("元", "").replace(",", ""))
    except ValueError:
        return None


def fetch_morningstar_limit(code, http_get=fetch.http_get):
    """拉晨星基金页并取个人代销限额；失败 / 无限制返回 None。"""
    page = http_get(f"https://www.morningstar.cn/fund/{code}.html")
    if not page:
        return None
    return parse_morningstar_agency_limit(page)

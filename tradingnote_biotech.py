"""生技醫療類股：從 concepts.json 單獨挑出這一塊，不跟全市場產業混在一起。

範圍：
- 官方產業「生技醫療業」（整組）
- 櫃買價值鏈主題：製藥、醫療器材、食品生技、再生醫療
  （官方產業不是生技醫療、但價值鏈在這四條裡的，也算進來）

「體驗科技／垂直應用方案／醫療」不納入。那是體驗科技的應用場景，不是生技醫療類股。
同一檔可以同時出現在官方產業和多條價值鏈。
"""

from collections import OrderedDict

from tradingnote_concepts import (
    CLASSIFICATION_INDUSTRY,
    CLASSIFICATION_VALUE_CHAIN_THEME,
    build_classification_catalog,
)

BIOTECH_OFFICIAL_INDUSTRY = "生技醫療業"
BIOTECH_VALUE_CHAINS = ("製藥", "醫療器材", "食品生技", "再生醫療")


def biotech_groups(concepts):
    """回傳 (OrderedDict[分類名, frozenset[ticker]], 去重後的全部代號)。

    分類順序固定：生技醫療業、製藥、醫療器材、食品生技、再生醫療。
    沒有成分股的分類略過。concepts 空或對不上名稱時，兩個都是空的。
    """
    catalog = build_classification_catalog(concepts or [])
    industries = catalog.groups(CLASSIFICATION_INDUSTRY)
    themes = catalog.groups(CLASSIFICATION_VALUE_CHAIN_THEME)
    groups = OrderedDict()
    official = industries.get(BIOTECH_OFFICIAL_INDUSTRY) or frozenset()
    if official:
        groups[BIOTECH_OFFICIAL_INDUSTRY] = frozenset(official)
    for name in BIOTECH_VALUE_CHAINS:
        members = themes.get(name) or frozenset()
        if members:
            groups[name] = frozenset(members)
    universe = frozenset().union(*groups.values()) if groups else frozenset()
    return groups, universe

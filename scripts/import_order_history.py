#!/usr/bin/env python3
"""把券商「成交回報」匯出檔（Big5 編碼的 HTML 表格，副檔名通常是 .xls 但其實不是
真的 Excel 二進位格式）匯入交易日誌（`tradingnote_tradejournal` 的 trades／
trade_executions），取代手動一筆一筆輸入。

    python3 scripts/import_order_history.py data/260101-0630.xls data/260701-1209.xls
    python3 scripts/import_order_history.py --dry-run data/*.xls   # 先看會分成哪幾筆交易，不寫入
    python3 scripts/import_order_history.py --db /path/to/history.db data/*.xls

欄位對應（固定格式，換券商／換版面可能要調整 `_ROW_PATTERN`）：
    成交日期／類別（現股買進＝BUY、現股賣出＝SELL）／股票「名稱(代號)」／股數／單價／
    手續費／代繳交易稅——手續費＋交易稅一起算進 TradeExecution.commission。

分組邏輯：同一代號逐筆模擬多空，空手時遇到 BUY 開一筆新交易（trades 一列），之後同代號
的 BUY 視為加碼、SELL 視為減碼；減到 0 視為平倉，之後若再出現同代號的 BUY 會開全新一筆
交易。這是「一次完整進出場週期＝一筆交易」的分法，不是「每一天」或「每一筆成交」。

**倉位建立在資料範圍之前**（賣出股數找不到對應的買進）無法避免——不會猜測進場價。但不會
整個代號都放棄：只要「目前追蹤到的股數」不夠賣，就只拿追蹤到的那一部分去平倉（手續費／
交易稅按股數比例分攤），剩下賣不掉（沒有成本基礎）的部分當作資料範圍外的舊倉位跳過、
繼續往後處理——同一代號後面若有全新的一輪買賣，一樣能正確抓到。這種「部分回填」的交易
會在 notes 標註，報表／分析時留意金額是估算值。完全沒有已知成本基礎的賣出（空手狀態下
出現的 SELL）會整筆跳過，印在「資料範圍外、略過」清單裡。

**不會自動去重**：同一份檔案跑兩次會建立兩份重複的交易，請不要對同一個日期範圍重複匯入。
"""

import argparse
import re
from pathlib import Path

import _bootstrap  # noqa: F401
import tradingnote_tradejournal as journal
from tradingnote_paths import APP_PATHS

_ROW_PATTERN = re.compile(r'<tr class="(?:tablebgtd|DataGrid2)".*?>(.*?)</tr>', re.S)
_CELL_PATTERN = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
_TAG_PATTERN = re.compile(r"<[^>]+>")
_SYMBOL_PATTERN = re.compile(r"(.+?)\((\w+)\)")


def _to_num(text):
    return float(text.replace(",", ""))


def parse_file(path):
    """解析一份成交回報匯出檔，回傳依日期排序的成交紀錄清單。"""
    data = path.read_bytes().decode("big5", errors="replace")
    records = []
    for row_html in _ROW_PATTERN.findall(data):
        cells = [_TAG_PATTERN.sub("", c).strip() for c in _CELL_PATTERN.findall(row_html)]
        match = _SYMBOL_PATTERN.match(cells[3])
        if not match:
            raise ValueError(f"看不懂股票欄位：{cells[3]!r}（{path}）")
        name, code = match.group(1), match.group(2)
        records.append(
            {
                "date": cells[0].replace("/", "-"),
                "action": "BUY" if "買" in cells[1] else "SELL",
                "code": code,
                "name": name,
                "qty": _to_num(cells[4]),
                "price": _to_num(cells[5]),
                "commission": _to_num(cells[7]),
                "tax": _to_num(cells[8]),
            }
        )
    return records


def load_records(paths):
    records = []
    for path in paths:
        records.extend(parse_file(path))
    records.sort(key=lambda r: (r["code"], r["date"]))
    return records


def group_into_trades(records):
    """依代號逐筆模擬多空，回傳 (trades, skipped)。

    trades：[{code, name, side, executions, open_qty, partial}]。
    skipped：[(code, date, qty, price, reason)]——完全或部分找不到成本基礎、被跳過的
    賣出股數，給 main() 印出來讓使用者知道還缺哪些資料。

    賣出數量大於目前追蹤到的持倉時，只拿追蹤到的那一部分平倉（手續費／交易稅按股數
    比例分攤），超過的部分視為資料範圍之前就有的舊倉位，跳過、不計入任何交易；平倉後
    恢復空手，後面若同代號再出現全新一輪買賣仍會正確分組。完全找不到成本基礎的賣出
    （空手狀態下出現 SELL）整筆跳過。"""
    trades = []
    skipped = []
    open_trade_by_code = {}
    for rec in records:
        code = rec["code"]
        trade = open_trade_by_code.get(code)

        if rec["action"] == "BUY":
            if trade is None:
                trade = {"code": code, "name": rec["name"], "side": "LONG",
                          "open_qty": 0.0, "executions": [], "partial": False}
                open_trade_by_code[code] = trade
                trades.append(trade)
            trade["executions"].append(rec)
            trade["open_qty"] += rec["qty"]
            continue

        # SELL
        available = trade["open_qty"] if trade else 0.0
        if available <= 1e-6:
            skipped.append((code, rec["date"], rec["qty"], rec["price"],
                             "空手狀態下出現賣出，找不到任何對應的買進"))
            continue

        known_qty = min(rec["qty"], available)
        excess_qty = rec["qty"] - known_qty
        if excess_qty > 1e-6:
            fraction = known_qty / rec["qty"]
            trade["executions"].append(
                {**rec, "qty": known_qty, "commission": rec["commission"] * fraction,
                 "tax": rec["tax"] * fraction}
            )
            trade["partial"] = True
            skipped.append((code, rec["date"], excess_qty, rec["price"],
                             "賣出數量超過目前追蹤到的持倉，差額視為資料範圍外的舊倉位"))
        else:
            trade["executions"].append(rec)
        trade["open_qty"] -= known_qty
        if abs(trade["open_qty"]) < 1e-6:
            del open_trade_by_code[code]  # 平倉；下一筆同代號 BUY 會開新交易
    return trades, skipped


def import_trades(db_path, trades):
    """寫進交易日誌，回傳每筆交易對應的 trade_id。"""
    trade_ids = []
    for trade in trades:
        executions = trade["executions"]
        notes = f"歷史下單回填（{trade['name']}），無原始停損規劃，initial_stop_loss 為佔位值。"
        if trade["partial"]:
            notes += (" 注意：其中至少一筆賣出的數量超過這批資料查到的買進，"
                      "已經只取查得到成本基礎的部分平倉、差額略過，金額為估算值。")
        trade_id = journal.open_trade(
            db_path,
            symbol=trade["code"],
            side=trade["side"],
            initial_entry_price=executions[0]["price"],
            # 歷史回填：這些交易在匯入時早就執行完畢，沒有「原始停損計畫」這種東西；
            # 用進場價當佔位值只是為了滿足 initial_stop_loss 的 NOT NULL 限制，
            # 不代表真的有設過停損。
            initial_stop_loss=executions[0]["price"],
            opened_at=executions[0]["date"],
            notes=notes,
        )
        for rec in executions:
            journal.record_execution(
                db_path,
                trade_id,
                action=rec["action"],
                price=rec["price"],
                qty=rec["qty"],
                commission=rec["commission"] + rec["tax"],
                executed_at=rec["date"],
            )
        if abs(trade["open_qty"]) < 1e-6:
            # record_execution 內的 _recalculate_rollup 平倉時會把 closed_at 設成
            #「現在」；改回真正的最後一筆成交日，報表／分析才會算對持有天數。
            journal.close_trade(db_path, trade_id, closed_at=executions[-1]["date"])
        trade_ids.append(trade_id)
    return trade_ids


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", type=Path,
                         help="券商成交回報匯出檔（.xls，Big5 編碼的 HTML 表格）")
    parser.add_argument("--db", type=Path, default=APP_PATHS.history_db,
                         help="預設寫進 app 正在用的 history.db")
    parser.add_argument("--dry-run", action="store_true", help="只印出會分成哪幾筆交易，不寫入資料庫")
    args = parser.parse_args()

    records = load_records(args.files)
    print(f"解析 {len(args.files)} 份檔案，共 {len(records)} 筆成交。")

    trades, skipped = group_into_trades(records)
    if skipped:
        skipped_qty = sum(s[2] for s in skipped)
        print(f"略過 {len(skipped)} 筆賣出（共 {skipped_qty:.0f} 股，找不到成本基礎，"
              f"代表倉位建立在這批檔案的時間範圍之前）：")
        for code, date, qty, price, reason in skipped:
            print(f"  {code:8} {date}  賣出 {qty:.0f} 股 @ {price:g}：{reason}")

    print(f"分組成 {len(trades)} 筆交易：")
    for trade in trades:
        status = "OPEN" if abs(trade["open_qty"]) > 1e-6 else "CLOSED"
        flag = "（部分回填，見 notes）" if trade["partial"] else ""
        execs = trade["executions"]
        print(f"  {trade['code']:8} {trade['name']:14} {len(execs):>2} 筆成交，"
              f"{execs[0]['date']} ~ {execs[-1]['date']}，{status}{flag}")

    if args.dry_run:
        print("（--dry-run，沒有寫入資料庫）")
        return

    trade_ids = import_trades(args.db, trades)
    print(f"已寫入 {args.db}，trade_id={trade_ids}")


if __name__ == "__main__":
    main()

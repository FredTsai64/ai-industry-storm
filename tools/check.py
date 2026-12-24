#!/usr/bin/env python3
"""AI產業風暴觀察：交付前檢查（Codex 寫完後跑一次，Claude 發布前再跑一次）。

用法：python3 -I tools/check.py <repo路徑> [YYYY-MM-DD] [--base <舊版 src 資料夾>]
結果以 JSON 印到 stdout；有 error 時 exit code 為 1。
"""
import json, os, re, subprocess, sys, tempfile
from datetime import date

FIXED_IMPACT_LEAD = "這一頁整理重點台廠觀察名單、全球 AI 半導體供應鏈的股價反應、會留下來的結構性影響，以及 AI 融資與放空動態。"
POL = {"pos", "neg", "neu"}
CAT = {"政治", "言論", "調查", "公司", "財報", "市場", "融資", "放空"}

errors, warns, info = [], [], {}


def tick(p):
    return 0.01 if p < 10 else 0.05 if p < 50 else 0.1 if p < 100 else 0.5 if p < 500 else 1 if p < 1000 else 5


def limit_prices(prev):
    up = prev * 1.1
    dn = prev * 0.9
    t = tick(up)
    up_p = int(up / t + 1e-9) * t
    t = tick(dn)
    dn_p = -int(-dn / t + 1e-9) * t
    return round(up_p, 2), round(dn_p, 2)


def node_check(code, label):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(code)
        p = f.name
    try:
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        if r.returncode != 0:
            errors.append(f"{label} 的 <script> 語法錯誤：{r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '未知'}")
    except FileNotFoundError:
        warns.append("找不到 node，略過 JavaScript 語法檢查")
    finally:
        os.unlink(p)


def scripts(html):
    return re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)


def grab_json_array(html, name):
    m = re.search(r"const\s+" + name + r"\s*=\s*\[", html)
    if not m:
        return None
    dec = json.JSONDecoder()
    try:
        val, _ = dec.raw_decode(html[m.end() - 1:])
        return val
    except Exception as e:
        errors.append(f"{name} 陣列不是合法 JSON：{e}")
        return None


def main():
    args = sys.argv[1:]
    repo = args[0] if args else "."
    day = args[1] if len(args) > 1 and not args[1].startswith("--") else date.today().isoformat()
    base = None
    if "--base" in args:
        base = args[args.index("--base") + 1]
    info["date"] = day
    idx_p, imp_p = os.path.join(repo, "src/index.html"), os.path.join(repo, "src/impact.html")
    idx = open(idx_p, encoding="utf-8").read()
    imp = open(imp_p, encoding="utf-8").read()

    # 1. 固定文字
    if not idx.startswith("<title>AI產業風暴觀察</title>"):
        errors.append("src/index.html 必須以 <title>AI產業風暴觀察</title> 開頭（不能含 <!doctype>…<body> 外殼）")
    if "</body></html>" in idx:
        errors.append("src/index.html 不能含結尾的 </body></html>")
    if "<h1>AI產業風暴觀察</h1>" not in idx:
        errors.append("主頁 <h1> 必須是「AI產業風暴觀察」")
    if "<title>AI產業風暴觀察</title>" not in imp:
        errors.append("impact.html 的 <title> 必須是「AI產業風暴觀察」")
    if not re.search(r"<h1[^>]*>AI產業風暴觀察</h1>", imp):
        errors.append("impact.html 的 <h1> 必須是「AI產業風暴觀察」")
    if FIXED_IMPACT_LEAD not in imp:
        errors.append("impact.html 頁首副標被改動")
    if "起點：10/29《紐時》首報" not in idx:
        errors.append("主頁導言開頭固定句「起點：10/29《紐時》首報……」不見了")
    for sec in ['id="h-risk"', 'id="h-bubble"', 'id="h-next"', 'id="h-idx"', 'id="h-price"', 'id="holo-theme"']:
        if sec not in idx:
            errors.append(f"主頁缺少區塊 {sec}")
    for sec in ['id="h-watch"', 'id="h-riskmap"', 'id="h-capex"', 'id="h-fin"', 'id="holo-theme"']:
        if sec not in imp:
            errors.append(f"impact.html 缺少區塊 {sec}")

    # 2. 截至時間
    m = re.search(r"截至 (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})", idx)
    info["index_asof"] = m.group(0) if m else None
    if not m:
        errors.append("主頁頁首找不到「截至 YYYY-MM-DD HH:MM」")
    elif m.group(1) != day:
        warns.append(f"主頁「截至」日期是 {m.group(1)}，不是 {day}")
    m2 = re.search(r"截至 (\d{4}-\d{2}-\d{2})", imp)
    info["impact_asof"] = m2.group(1) if m2 else None

    # 3. JavaScript 語法
    for i, s in enumerate(scripts(idx)):
        node_check(s, f"主頁第 {i+1} 段")
    for i, s in enumerate(scripts(imp)):
        node_check(s, f"impact.html 第 {i+1} 段")

    # 4. 時間軸事件 E
    ev = re.findall(r'\{d:"(\d{4}-\d{2}-\d{2})",label:"[^"]*",pol:"(\w+)",cat:"([^"]+)"', idx)
    info["events_total"] = len(ev)
    info["events_today"] = sum(1 for e in ev if e[0] == day)
    for d, pol, cat in ev:
        if pol not in POL:
            errors.append(f"事件 {d} 的 pol「{pol}」不合法")
        if cat not in CAT:
            errors.append(f"事件 {d} 的 cat「{cat}」不合法")
    e_block = re.search(r"const E = \[(.*?)\n\];", idx, re.S)
    if e_block:
        n_src = len(re.findall(r"src:\[\[", e_block.group(1)))
        if n_src < len(ev):
            errors.append(f"有 {len(ev) - n_src} 則事件沒有 src 來源")

    # 5. 觀察名單 W
    W = grab_json_array(imp, "W")
    if W is not None:
        info["watch_count"] = len(W)
        last_dates = set()
        for c in W:
            if "金融" in c.get("ind", "") or "保險" in c.get("ind", ""):
                errors.append(f"觀察名單不得含金融保險股：{c.get('code')} {c.get('name')}")
            for k in ("code", "name", "px", "prod"):
                if k not in c:
                    errors.append(f"{c.get('code', '?')} 缺少欄位 {k}")
            px = c.get("px", {})
            ds = sorted(px)
            if ds:
                last_dates.add(ds[-1])
            if len(ds) >= 2:
                d0, d1 = ds[-2], ds[-1]
                p0, p1 = px[d0][0], px[d1][0]
                chg = px[d1][1]
                calc = round((p1 / p0 - 1) * 100, 2)
                if abs(calc - chg) > 0.06:
                    errors.append(f"{c['code']} {c['name']} {d1} 漲跌幅 {chg}% 與收盤推算 {calc}% 不符")
                up, dn = limit_prices(p0)
                flag = px[d1][2]
                want = "up" if abs(p1 - up) < 1e-6 else "dn" if abs(p1 - dn) < 1e-6 else ""
                if flag != want:
                    errors.append(f"{c['code']} {c['name']} {d1} 漲跌停旗標「{flag}」應為「{want}」（前收 {p0}，漲停 {up}／跌停 {dn}）")
        info["watch_latest_dates"] = sorted(last_dates)
        if len(last_dates) > 1:
            behind = [c["code"] for c in W if sorted(c.get("px", {}))[-1:] != [max(last_dates)]]
            warns.append(f"有 {len(behind)} 檔股價沒更新到 {max(last_dates)}：{', '.join(behind[:20])}")
        btn = re.search(r'全部（(\d+)）', imp)
        if btn and int(btn.group(1)) != len(W):
            errors.append(f"篩選按鈕「全部（{btn.group(1)}）」與名單 {len(W)} 家不一致")

    # 6. 檔案大小（防止誤刪）
    if base:
        for name, cur in (("index.html", idx), ("impact.html", imp)):
            bp = os.path.join(base, name)
            if os.path.exists(bp):
                old = len(open(bp, encoding="utf-8").read())
                if len(cur) < old * 0.97:
                    errors.append(f"{name} 比上一版少了 {100 - len(cur) * 100 // old}%，疑似誤刪內容")

    # 7. 交付說明
    cj = os.path.join(repo, "updates", day, "changes.json")
    if os.path.exists(cj):
        try:
            ch = json.load(open(cj, encoding="utf-8"))
            for k in ("date", "summary", "events_added", "verify"):
                if k not in ch:
                    errors.append(f"changes.json 缺少 {k}")
            v = ch.get("verify", [])
            if len(v) < 3:
                errors.append("changes.json 的 verify 至少要列 3 項可抽查的數字或說法")
            for item in v:
                if not str(item.get("url", "")).startswith("http"):
                    errors.append(f"verify 項目缺少網址：{item.get('claim', '')[:30]}")
            info["changes_summary"] = ch.get("summary", [])[:5]
        except Exception as e:
            errors.append(f"changes.json 不是合法 JSON：{e}")
    else:
        warns.append(f"找不到 updates/{day}/changes.json")

    out = {"ok": not errors, "errors": errors, "warnings": warns, "info": info}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()

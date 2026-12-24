#!/usr/bin/env python3
"""把 src/ 的頁面原稿包成 GitHub Pages 用的 index.html、impact.html（放在 repo 根目錄）。
用法：python3 -I tools/build_pages.py <repo路徑>"""
import os, sys
repo = sys.argv[1] if len(sys.argv) > 1 else "."
body = open(os.path.join(repo, "src/index.html"), encoding="utf-8").read().rstrip()
head = '''<!doctype html>
<html lang="zh-Hant"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
</head><body>
'''
open(os.path.join(repo, "index.html"), "w", encoding="utf-8").write(head + body + "\n</body></html>\n")
open(os.path.join(repo, "impact.html"), "w", encoding="utf-8").write(open(os.path.join(repo, "src/impact.html"), encoding="utf-8").read())
open(os.path.join(repo, ".nojekyll"), "w").close()
print("built")

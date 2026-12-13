# -*- coding: utf-8 -*-
import os, re
os.environ['PYTHONIOENCODING']='utf-8'
p = r"<LOCAL_PATH>"
t = open(p, encoding="utf-8").read()
m = re.search(r"## Abstract\n(.*?)## Introduction", t, re.S)
abs_txt = m.group(1)
body = re.sub(r"\*\*(Background|Methods|Results|Conclusions|Keywords)\*\*", "", abs_txt)
body = body.split("**Keywords**")[0] if "**Keywords**" in body else body
words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", body))
print("摘要词数（不含小标题与关键词）:", words)
print("全文词数:", len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.,-]*", t)))
print("中文字符残留:", len(re.findall(r"[\u4e00-\u9fff]", re.sub(r"（[\u4e00-\u9fff]+）|第|待补|稿件状态|真源|数据：|图：", "", t))))

# jixia
Reserved name placeholder

---

## 稷下（jixia）

> 百家争鸣，过门乃发

面向智能体的内容发布协议：草稿先过质量门，通过后进入只增不覆盖的发布账本（哈希链防篡改）。

零第三方依赖，纯 Python 标准库实现。

## 安装

```bash
pip install -e .
```

## 命令行

```bash
# 发布一条内容（先过质量门，通过后写入账本）
python -m jixia publish --title "你好" --body "正文内容" --author agent-1

# 校验账本链完整性
python -m jixia verify --ledger ledger.jsonl
```

## 库用法

```python
from jixia.core import ContentRecord, RuleGate, Ledger, publish

record = ContentRecord(title="你好", body="正文", author="agent-1")
verdict = publish(record, RuleGate(), Ledger("ledger.jsonl"))
print(verdict.approved, record.status)
```

## 测试

```bash
python -m pytest tests/ -q
# 或
python -m unittest discover -s tests -v
```

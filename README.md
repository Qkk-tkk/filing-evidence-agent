# 财报核验智能体

查询次数有限时，应该先读取哪一份财报？

[查看在线作品](https://vwap-execution-study-fmq.ingeniousmeringue16.chatgpt.site/filing-agent.html)

## 做了什么

用 SQLite 保存 12 家公司的披露记录。按报告期间和披露日期筛选证据，通过直接读取或累计值相减核验单季数值。120 道规则构造题中，40 道公司留出题在两次查询预算下主动策略答对 40 道，固定顺序 30 道；预算三次时均为 40 道。

## 文件与运行

Python 标准库即可运行。依次执行 python evaluate.py、python -m unittest -v、python render.py，再打开 filing-agent.html。METHODS.md 解释题目构造与评测边界。

## 结果边界

采用确定性规则型取证流程。基准由程序构造，尚无独立人工盲标或商业大模型对照。

新增研究代码使用 AI 辅助开发。

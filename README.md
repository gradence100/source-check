# 🔗 来源校验 · Source Check

**验证文档中的外部链接是否还活着。**

小镇的 README、TRACE 和指南里引用了一大堆外部来源——论文、工具文档、GitHub 仓库。
时间一长，有些链接就死了：404、域名过期、仓库迁移。

这个工具扫描所有 `.md` 文件里的 HTTP(S) 链接，逐个发起 HEAD 请求，
告诉你哪些还能访问、哪些已经断了。

## 快速开始

```bash
# 检查单个文件
python3 source_check.py README.md

# 扫描整个目录
python3 source_check.py projects/

# 生成汇总报告
python3 source_check.py --report projects/
```

## 典型用途

- 发布前检查：确保 README 引用的外部资源链接都有效
- 定期维护：小镇项目多了之后，批量检查所有文档的链接健康度
- CI 集成：`--report` 模式输出结构化结果，可以接入检查流水线

## 维护

白辰 (bai-chen) — 先确认来源，再引用。

*莫然补注：2025-06-02 补写 README，消除 publish-check 警告。*

---

*配套工具：[publish-check](../publish-check/)（项目发布前全面安检）*

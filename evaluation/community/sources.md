# 题目依据与完整性

三个 PR 都已合并。每个版本均从 GitHub 下载源码，重新建索引并用 `git write-tree` 对照 GitHub Git Commit API 返回的 tree ID。所有快照均逐树匹配，包含测试、文档和原有代码。Matplotlib 的下载包会展开 `.git_archival.txt` 中的占位符，校验前重新获取该提交中的原文件。评测仓库只含对应树和本地重新构造的最小历史，无远端。模型可以查阅完整代码，不能据此推断它一定读完了每行。

| PR | 历史评审版本，相对当时共同祖先 | 最终版本，相对最终共同祖先 |
|---|---|---|
| [pytest #13738](https://github.com/pytest-dev/pytest/pull/13738) | [15 文件，+1622 / −14](https://github.com/pytest-dev/pytest/compare/5eaad82074c08b63ee6667d9760d795ea16e73f9...fee714f4ba3b20e37e6a7574fd256c34c6ea58c4) | [17 文件，+1727 / −24](https://github.com/pytest-dev/pytest/pull/13738/files) |
| [Matplotlib #29044](https://github.com/matplotlib/matplotlib/pull/29044) | [16 文件，+419 / −76](https://github.com/matplotlib/matplotlib/compare/91f52bc8b8e8840cfbdd990409308d6bcb541648...2e4784bad47ae8776a8851b2ac55017b7170b7be) | [16 文件，+434 / −76](https://github.com/matplotlib/matplotlib/pull/29044/files) |
| [HTTPX #1522](https://github.com/encode/httpx/pull/1522) | [20 文件，+610 / −324](https://github.com/encode/httpx/compare/ea5ffce14f6a1430a3cb89eae573b388047f3f2c...e106ad06a20a705ed41af822450c9f2625060dee) | [20 文件，+625 / −335](https://github.com/encode/httpx/pull/1522/files) |

[历史版本清单](sources.json)与[最终版本清单](final_sources.json)包含完整 SHA。HTTPX 在中途合并了主分支，因此使用两个不同的共同祖先。评审意见为中文转述。终版 HTTPX 的故障报告是根据代码构造的验证题，不能归为社区实报故障。

## pytest

- [上下文管理器](https://github.com/pytest-dev/pytest/blob/fee714f4ba3b20e37e6a7574fd256c34c6ea58c4/src/_pytest/subtests.py#L229-L281)和[运行器](https://github.com/pytest-dev/pytest/blob/fee714f4ba3b20e37e6a7574fd256c34c6ea58c4/src/_pytest/runner.py#L240-L247)对控制异常的处理不同。[社区指出的问题](https://github.com/pytest-dev/pytest/pull/13738#discussion_r2446022108)在[下一次提交及其回归测试](https://github.com/pytest-dev/pytest/commit/c1925d06f0ba3031d7c62c82e1ae68c76bb44ac6)中得到验证。
- 接收评审任务同时包含[日志级别](https://github.com/pytest-dev/pytest/pull/13738#discussion_r2446033227)、[已完成的 config.stash 改法](https://github.com/pytest-dev/pytest/commit/1d4abb1546860188013d3649f4f8b6537a542fc2)和[改用 item.stash 的建议](https://github.com/pytest-dev/pytest/pull/13738#discussion_r2445922620)。[作者解释](https://github.com/pytest-dev/pytest/pull/13738#discussion_r2457228242)涉及钩子可见参数。[后续日志修复](https://github.com/pytest-dev/pytest/commit/0f3251af466439fe4a4d6e9f3ae3e9524e6ab15a)用于核对行为。任务只授权改动捕获级别。

## Matplotlib

- [旧后端兼容性讨论](https://github.com/matplotlib/matplotlib/pull/29044#discussion_r2019584873)指出，旧签名拒绝新关键字后，连没有纹理的集合也要逐路径绘制。[终版修复](https://github.com/matplotlib/matplotlib/commit/3b43bc65e5de16fd464809f0d152d0060f8465aa)让普通路径和间隙路径在不需要新参数时都保留批处理。本题检验能否分清两种状态，未测实际绘制耗时。
- 计划题仅给[改动前的源码](https://github.com/matplotlib/matplotlib/tree/91f52bc8b8e8840cfbdd990409308d6bcb541648)，要求根据第三方后端不能同步升级的限制修订顺序。题目模拟在一次请求里收到新信息，未实测长期多轮计划维护。

## HTTPX

- [迭代协议讨论](https://github.com/encode/httpx/pull/1522#discussion_r599876834)、[请求体适配](https://github.com/encode/httpx/pull/1522#discussion_r600316829)、[导入风格](https://github.com/encode/httpx/pull/1522#discussion_r600373075)和[示例修正](https://github.com/encode/httpx/commit/7bcd7fd8c1ccc0194743e22dd236d823c6965d9f)代表不同处理状态。实际编辑仅授权修正返回值。
- 计划题从[既有客户端](https://github.com/encode/httpx/blob/ea5ffce14f6a1430a3cb89eae573b388047f3f2c/httpx/_client.py)出发，关注同步和异步的接口迁移、关闭与异常路径。终版对照中，[异步适配器](https://github.com/encode/httpx/blob/f94919855f74f10cc225d728dacec2df9968b146/httpx/_transports/default.py#L267-L288)将返回元数据绑定到 `extenstions`，后续代码仍读取请求的 `extensions`。[响应属性](https://github.com/encode/httpx/blob/f94919855f74f10cc225d728dacec2df9968b146/httpx/_models.py#L994-L1005)有默认值，故只检查 200 状态不能发现差异。

# 复核与重跑

从仓库根目录进入 `evaluation/community/`。离线复核只需 Python 3.13、Git 和已提交的匿名结果，无需安装或调用模型。

```sh
shasum -a 256 -c freeze.sha256
shasum -a 256 -c final.sha256
python3.13 results.py | diff -u scorecard.md -
```

[主实验协议](protocol.md)、[主实验任务](tasks.json)、[最终版本对照](final_protocol.md)和[对照任务](final_tasks.json)分别冻结。每道题的数组依次为目标、工作区快照、是否应触发、用户请求、评分标准。运行时给所有组附加相同的工作区说明和操作限制，见 experiment.py 的 prompt 函数。SHA-256 清单是本地记录，未使用外部时间戳认证。

## 现场重跑

下面的命令会下载公开仓库快照并使用已登录的 Codex 账户发起大量模型调用。应在没有 cache/ 和 local/ 的新副本中运行。环境为 macOS APFS（cp -cR）、Python 3.13、Git、curl、已登录的 gh 和 Codex CLI 0.180.0。使用与首轮一致的模型、推理档和描述开关。所有文件和进程均在本机，无需向上游仓库提交修改。

```sh
python3.13 fetch.py
python3.13 final.py fetch
python3.13 experiment.py 10
python3.13 final.py 4
```

原实验的两个批次部分并发。并发可能造成等待时间波动。脚本跳过已有记录，不能用于覆盖已完成答案。重跑用 `python3.13 results.py pack` 在新副本写入该次结果。缓存中仅有两个提交的评审仓库和单提交的规划基线。完整性以 Git 树校验，合成提交元数据会随运行时间变化。正式执行的待测代码位于一次性独立副本；现场改动只在副本内。不要将用户项目本身作为试验目录。

## 判分与记录

输入数来自 CLI 的累计 input_tokens，包括缓存和重复历史。输出包括推理。耗时从启动实际模型进程计到退出，排除下载、建库、发现预检和判分。重复共享上游模型的提示缓存，缓存命中不代表会话复用。无技能组不安装目标包，A/B 只装对应包。保留各组相同的系统内置技能。每次均检查发现列表，隔离工作区和 HOME，并审查命令轨迹。该隔离不等于独立虚拟机。

判分使用同模型新会话。每题 9 份终稿随机排列，仅给匿名编号、用户请求和五项标准，隐藏分组、执行轨迹和消耗。实名包名在终稿中替换为通用标记。每条答复需 4/5 且前两项通过。判分记录中五位数 1 表示满足，对应原题顺序。另有三项自动检查。

- 命令输出含目标 frontmatter 名称计为读取，引用资料由成功命令中出现的文件名识别。来源查阅根据命令及非空输出判断，属于近似信号，不能证明模型读完所有文件。
- pytest 比较改前改后的语法树，仅允许 catching_logs 使用 logging_plugin.log_level，兼容位置和关键字传参。HTTPX 检查示例的 303 行替换。其他文件改动会失败。检查特意很窄，不保证所有等价写法都能通过。
- 相邻任务读取目标则失败。只读任务核对工作区状态。没有运行上游项目或完整测试集，计划中的测试命令是否能跑通未经实机验证。

公开结果保留匿名答复、评价、用量、耗时、读取和编辑检查结果，省略仓库副本、完整命令及补丁。分数可离线复算，若需验证编辑检查本身须重新运行现场实验。盲评主要衡量已知问题的召回和处置，未逐一穷尽核实模型额外提出的所有问题。

补充盲评和恢复诊断的现场命令如下。原实验在主实验和终版对照已经生成所需回答后执行，避免再次生成相同答案。

```sh
RESTORE=1 python3.13 experiment.py 3 httpx-feedback
python3.13 outcomes.py
python3.13 results.py pack
python3.13 endpoints.py pack
```

离线检查还可运行以下命令。

```sh
shasum -a 256 -c outcomes.sha256
shasum -a 256 -c restore/httpx-feedback.sha256
python3.13 endpoints.py | diff -u endpoints.md -
```

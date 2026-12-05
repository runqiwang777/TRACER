# Contributing to TRACER / 参与贡献

[English](#english) · [简体中文](#简体中文)

## English

TRACER connects model-generated Lean 4 proof repairs to compiler checks, failure replay, and auditable research records. Small documentation fixes, reproducible bug reports, tests, Lean examples, and safety improvements are welcome.

### 1. Pick a task

- Search [open issues](https://github.com/runqiwang777/TRACER/issues) before starting. Comment on the issue if the change may overlap another contribution.
- For a bug, provide the smallest Lean file that reproduces it, the command, Lean version, expected behavior, and actual diagnostic. Remove local paths, credentials, and private source code before posting.
- For a research or benchmark change, describe the hypothesis, data source, frozen settings, and how another person can verify the result. Do not add a proof-answer table or route answers by problem ID.

### 2. Set up

Install Python 3.11 or newer and the Lean toolchain specified by `lean-toolchain`. From the repository root:

```bash
git clone https://github.com/runqiwang777/TRACER.git
cd TRACER
python -m pip install -r requirements.txt
lake build
python scripts/run_ci_tests.py
```

The test suite includes real Lean compilation. The first run may take longer while Lean dependencies are prepared. If a dependency download fails, report the network error separately from a proof failure.

### 3. Make a focused change

Create a branch from the latest `main`. Keep unrelated generated files, caches, local experiments, and credentials out of the change. Add or update a test when behavior changes. Update the relevant README translations when a user-facing command or result changes. Code and README comments should use clear Chinese where the surrounding project uses Chinese.

Use the checks relevant to your change:

| Change | Local check |
| --- | --- |
| Python behavior | `python scripts/run_ci_tests.py` |
| Lean project or compiler wrapper | `lake build` and the relevant Python tests |
| Compiler feedback fixtures | `python scripts/verify_compiler_feedback_v1.py --verify-only` |
| Public Capsule content | `python -m leancapsule audit capsules` and `python -m leancapsule verify capsules` |
| Documentation only | Check commands, local links, and changed examples against the current CLI |

For Mathlib Capsule replay, prepare its separate dependency project first with `bash scripts/setup_mathlib.sh` or `.\scripts\setup_mathlib.ps1` in PowerShell. CI is the final integration check.

### 4. Open a pull request

Explain the problem, the exact change, and the checks you ran. Include the observed output or a concise failure description. Link the issue with `Fixes #number` when the PR fully resolves it. Keep PRs focused so reviewers can inspect the Lean source, diagnostics, and expected outcome together.

Do not commit API keys, `.env` files, private paths, raw prompts containing private material, or unpublished provider traces. Use the hidden API-key prompt for local runs. A mock provider, static demo, or passing unit test is evidence about the engineering path; it is not evidence that a live model improved repair success. Research claims need fixed configurations, complete task accounting, saved accepted proofs, and a stated review method.

Credit only people who actually contributed to that commit. Obtain consent before placing a person's email in a public `Co-authored-by:` trailer.

## 简体中文

TRACER 欢迎文档修正、可复现的错误报告、测试、Lean 示例和安全改进。

1. **选题。** 先查 [Issues](https://github.com/runqiwang777/TRACER/issues)，避免重复工作。报错请附最小 Lean 文件、运行命令、Lean 版本、预期与实际诊断；公开前移除本机路径、密钥和私有源码。研究或题库改动要说明假设、数据来源、冻结配置和复核方法，不得按题号预置答案。
2. **准备环境。** 安装 Python 3.11+ 和 `lean-toolchain` 指定的 Lean。在仓库根目录运行 `python -m pip install -r requirements.txt`、`lake build`、`python scripts/run_ci_tests.py`。测试会实际调用 Lean；依赖下载故障要与证明错误分开报告。
3. **修改并验证。** 从最新 `main` 建分支，只提交本次相关文件。行为变化应补测试；用户命令或结果变化应同步相关语言的 README。编译反馈夹具、Capsule 和 Mathlib 的专用验证命令见上表。不要提交构建缓存、本机实验、凭据或未经脱敏的模型轨迹。
4. **提交 PR。** 写明问题、改动、运行过的检查及其结果。完整解决 Issue 时在 PR 描述中写 `Fixes #编号`。让评审者能找到 Lean 源码、原始诊断与预期结果。

静态演示、mock provider 和单元测试只能证明工程路径；不能据此声称真实模型修复率提升。研究结论需要固定配置、完整任务账本、成功证明及明确的复核方式。共同作者只写实际参与该次提交的人，公开邮箱须经本人同意。

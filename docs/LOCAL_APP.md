# TRACER 本地小软件

这个界面调用仓库现有的证明修复程序。它只监听 `127.0.0.1`，不会将 API Key 写入命令行、运行日志或浏览器存储。实时修复会把所选定理及必要的 Lean 上下文发送到你填写的模型服务。

## 启动

先安装 Python 3.11+、仓库 `lean-toolchain` 指定的 Lean 4，并从仓库根目录安装依赖：

```powershell
python -m pip install -r requirements.txt
.\scripts\run_local_app.ps1
```

终端会打印本机网址，浏览器通常会自动打开。如果浏览器没有打开，复制终端里的 `http://127.0.0.1:端口/`。停止服务时在终端按 `Ctrl+C`。不需要另装网页框架。

## 先试离线体验

点击 **先看离线体验**。软件使用 `app/demo.lean` 和固定的模拟候选检查完整链路：生成候选、调用 Lean、显示结果、保存并下载证明。这个模式不调用模型 API，也不用于衡量模型修复能力。

## 运行自己的题目

1. 点击 **浏览…** 选择项目中的 `.lean` 文件，或直接粘贴绝对路径。保持文件在原项目位置，TRACER 才能发现相应的 Lake 环境。
2. 输入目标定理名，例如 `Demo.target`。定理内应有一对 `-- PROOF_START` / `-- PROOF_END` 标记，或唯一一个 `sorry`。
3. 选择信息设置。**编译反馈**会把上一轮报错送回模型；**编译反馈 + 检索例子**还会读取 `examples/*.lean`。仅重试和仅检索是对照设置。
4. 填写完整 HTTPS API 端点、模型名和 API Key。默认示例是 DeepSeek Chat Completions；其他 OpenAI 兼容服务可直接改这两个字段。接口格式为 Responses 的服务可切换下拉框。
5. 点击 **开始修复**。右侧逐轮显示候选、Lean 诊断、检索例子、用量和耗时。成功后点击 **下载 .lean 文件**。

每次运行的轨迹、缓存和证明分别保存在 `results/local_app/<运行编号>/`，该目录被仓库忽略。API Key 只通过子进程的标准输入传递，不会写入上述文件。请自行检查模型服务的计费与隐私条款。

## 运行边界

- 当前一次只运行一题；可随时点击 **停止运行**。停止后已生成的轮次记录仍留在本机。
- `Lean 单轮超时` 是每个候选的编译等待上限；模型网络等待仍由现有 provider 控制。
- 检索示例是根据词项与错误焦点排序的本地例子，不是向量数据库。
- 这个界面是使用工具，不改变已有研究协议或历史实验结果。

## English quick start

From the repository root, install Python dependencies and the pinned Lean toolchain, then run `python src/local_app.py` (or `./scripts/run_local_app.ps1` in PowerShell). The app opens a browser on `127.0.0.1`. Choose **offline demo** to test the Lean pipeline without an API key, or select a `.lean` file, target theorem, HTTPS API endpoint, model and key for a live repair. The key is sent to the child process on standard input and is not stored in the app's run files. Results remain under `results/local_app/`. The live mode sends theorem context to the model provider you configure.

The prefilled DeepSeek endpoint and model follow the [official API documentation](https://api-docs.deepseek.com/quick_start/pricing/); both fields are editable for other compatible services.


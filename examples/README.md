# 检索示例库 / Retrieval examples

TRACER 的 `src/retriever.py` 读取本目录第一层的 `*.lean` 文件。每个文件以 `-- tags:` 声明检索标签。条件 C 使用编译反馈和检索示例，条件 D 只使用检索示例；检索结果会进入模型提示，但最终证明仍须由 Lean 编译验证。这里的检索是基于词项及错误焦点的排序，不是向量检索，也没有训练模型。

| 文件 | 来源 | 展示的修复动作 |
| --- | --- | --- |
| [repair_representation_change.lean](repair_representation_change.lean) | 本地开发先导 `pilot-044`，PhysLean | 把函数相等转化为逐点目标，再化简等价表示 |
| [repair_explicit_equations.lean](repair_explicit_equations.lean) | 本地开发先导 `pilot-066`，Equational Theories | 把局部等式代入目标，显式消去未解决的矛盾 |
| [repair_local_instance.lean](repair_local_instance.lean) | 本地开发先导 `pilot-024`，PFR | 补齐局部类型类实例，再完成证明 |
| [repair_projected_context.lean](repair_projected_context.lean) | 本地开发先导 `pilot-060`，PFR | 把总体等式传递到两个投影，再改写目标 |
| [repair_iff_directions.lean](repair_iff_directions.lean) | 本地开发先导 `pilot-029`，FLT | 将双向命题拆成两个方向分别证明 |

这五份文件是从已成功修复记录提炼的**不同命题的教学改写案例**，并非原题的完整成功证明。原始实验材料、完整提示词、项目源码不进入检索库。这样可以展示可复用的修复动作，同时避免把评测题答案送给模型。新增示例会影响今后启用检索的运行；已有实验记录保持原样。

验收：五份文件用 Lean 4.32.0 独立编译通过；检索器均能读取并按相关错误词排到结果；与冻结 18 题、repair24 和 TRACER-REAL v2 的题目声明及命题签名没有重合。

## 如何添加示例

1. **放到顶层目录。** 将独立的 `.lean` 文件直接放在 `examples/<filename>.lean`。`src/retriever.py` 的 `load_examples` 只读取本目录第一层的 `*.lean`（`root.glob("*.lean")`），不会加载子目录（如 `capsule_failures/`）中的文件。
2. **添加 `-- tags:` 标签行。** 在文件顶部写一行以 `-- tags:` 开头、用空格分隔关键词的注释；检索器会读取这行作为标签，并结合全文做词项与错误焦点匹配：

   ```lean
   -- tags: unsolved_goals iff two_directions
   ```

3. **注明来源并避免基准答案。** 在文件头注释和上方表格中记录示例的来源或出处（例如哪个本地先导记录或项目启发）。请编写不同命题的教学改写案例，不要提交原题声明、原始基准答案、完整提示词或私有源码。
4. **本地编译验证。** 在仓库根目录运行以下命令，并把 `<filename>` 替换为你的实际文件名（不含路径，且与 `examples/` 下的文件一致）：

   ```bash
   lake env lean examples/<filename>.lean
   ```

   例如验证现有示例时运行 `lake env lean examples/repair_iff_directions.lean`。确保零错误编译通过后再提交 PR。

---

TRACER loads top-level `*.lean` files here as its example retrieval corpus. Each file begins with `-- tags:`. The new examples are independently compiled teaching analogues adapted from completed local repair records. They show repair techniques without publishing the original benchmark answers. Retrieval uses lexical and diagnostic-focus matching; Lean validates the generated proof.

## How to add an example

1. **Place the file at the top level.** Add a standalone `.lean` file directly under `examples/<filename>.lean`. The loader in [src/retriever.py](../src/retriever.py) scans only `root.glob("*.lean")`, so files inside subdirectories such as `capsule_failures/` are not loaded.
2. **Start with a `-- tags:` line.** Put a comment line beginning with `-- tags:` followed by space-separated keywords that match the diagnostic or repair pattern:

   ```lean
   -- tags: unsolved_goals iff two_directions
   ```

   `load_examples` parses the first line starting with `-- tags:` and combines those tags with the file text during lexical retrieval.
3. **Record provenance and keep benchmark answers out.** Note the source or provenance in a header comment and add a row to the table above. Write an independently compiled teaching analogue rather than committing benchmark problem declarations, benchmark answers, raw prompts, or private source code.
4. **Verify with Lean.** From the repository root, run:

   ```bash
   lake env lean examples/<filename>.lean
   ```

   Replace `<filename>` with the base name of your new file (for example, `lake env lean examples/repair_iff_directions.lean`). Confirm the file compiles cleanly before opening a pull request.

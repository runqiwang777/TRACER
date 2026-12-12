# 检索示例库 / Retrieval examples

TRACER 的 `src/retriever.py` 读取本目录第一层的 `*.lean` 文件。每个文件以 `-- tags:` 声明检索标签。条件 C 使用编译反馈和检索示例，条件 D 只使用检索示例；检索结果会进入模型提示，但最终证明仍须由 Lean 编译验证。这里的检索是基于词项及错误焦点的排序，不是向量检索，也没有训练模型。

| 文件 | 来源 | 展示的修复动作 |
| --- | --- | --- |
| [repair_representation_change.lean](repair_representation_change.lean) | 本地开发先导 `pilot-044`，PhysLean | 把函数相等转换为逐点目标，再化简等价表示 |
| [repair_explicit_equations.lean](repair_explicit_equations.lean) | 本地开发先导 `pilot-066`，Equational Theories | 把局部等式代入目标，显式消去未解决的矛盾 |
| [repair_local_instance.lean](repair_local_instance.lean) | 本地开发先导 `pilot-024`，PFR | 补齐局部类型类实例，再完成证明 |
| [repair_projected_context.lean](repair_projected_context.lean) | 本地开发先导 `pilot-060`，PFR | 把总体等式传递到两个投影，再改写目标 |
| [repair_iff_directions.lean](repair_iff_directions.lean) | 本地开发先导 `pilot-029`，FLT | 将双向命题拆成两个方向分别证明 |

这五份文件是从已成功修复记录提炼的**不同命题的教学改写案例**，并非原题的完整成功证明。原始实验材料、完整提示词和项目源码不进入检索库。这样可以展示可复用的修复动作，同时避免把评测题答案送给模型。新增示例会影响今后启用检索的运行；已有实验记录保持原样。

验收：五份文件用 Lean 4.32.0 独立编译通过；检索器均能读取并按相关错误词排入结果；与冻结 18 题、repair24 和 TRACER-REAL v2 的题目声明及命题签名没有重合。

---

TRACER loads top-level `*.lean` files here as its example retrieval corpus. Each file begins with `-- tags:`. The new examples are independently compiled teaching analogues adapted from completed local repair records. They show repair techniques without publishing the original benchmark answers. Retrieval uses lexical and diagnostic-focus matching; Lean validates the generated proof.

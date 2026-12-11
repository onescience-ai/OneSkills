# 显式局部激活分析工具

仅在用户明确要求检查模型内部激活或执行局部替换、且该动作已获准时使用。普通训练优化不加载，不注册独立技能，不取代 Experiment Optimization 的竞争解释与优化目标，也不成为实验评测的默认阶段。

`scripts/local_activation_patch.py` 提供 `patch(model, target, inputs, donor_inputs)`。模型所有层须在 eval 模式；指定子层每个 forward 只调用一次且输出非空有限 Tensor；输入为已对齐的 positional Tensor tuple。工具取得原输出、源/目标激活、自替换对照及干预输出，检查接口与同源对照，退出时清理 hook。对照失败是技术问题，不能记为无效应。

需要本地文件交接时，在 Runtime 获准步骤内运行：

```bash
python <已物化工具>/scripts/run_step.py --runtime-scripts <已安装Runtime>/scripts --workspace <项目> --handoff <step.yaml> --trusted-factory <获准工厂.py>
```

工具依赖当前安装的 Runtime 支持库，不复制运行治理模块。handoff 的 `execution_skill=onescience-runtime`；`inputs.approved_model` 包含 factory/checkpoint，`approved_inputs` 包含 baseline/donor，文件均为 `{path,sha256}`。工厂定义 CPU `build_model()`，checkpoint 为纯 state dict，输入为对齐的 Tensor 列表；`intervention_spec.target_layer` 为冻结层，输出必须位于获准 `output_root` 的新目录。

输出 `intervention_manifest.json` 及 Runtime 归属的正式回执，保留版本、输入/权重身份、激活与响应摘要、同源对照和限制。文件 runner 只保存摘要，不声称已保存完整激活或原始响应。局部变化不能证明普遍生物/物理机制，也不能直接证明训练改法有效。统计分析、研究判断与后续调度分别沿已有职责，不由工具自行启动。

获取脚本须显式请求 `include_execution_assets: true`，按 [spec.md](spec.md) 白名单及 SHA256 物化后使用；读取知识不授权执行可信工厂或下载/训练模型。现有工具不支持远程观察、第三方解释适配器或 SAE 训练。

来源：Orchestra Research 固定提交 `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）`04-mechanistic-interpretability/` 的受控干预方法；本地脚本与输入核验由 OneSkills 实现。

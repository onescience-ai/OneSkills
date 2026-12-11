# 环境就绪预检验证（Preflight Validation）

当 `installer_reason=preflight_validation` 时，installer 进入纯验证模式：只做环境就绪检查，不做任何安装操作。此模式是 orchestrator 和 runtime 的环境前置检测的统一入口。

## 1. 触发条件

installer 收到以下任一来源的 `installer_reason=preflight_validation` 委托时进入本流程：

- **来自 orchestrator**：Global Plan 中包含长时间运行任务（预估运行时间 > 10 分钟），orchestrator 规划 `executor_step` 委托 installer 做执行前环境预检。
- **来自 runtime**：runtime 在 preflight 阶段将环境就绪检查完整委托给 installer，installer 返回 readiness 结果后再由 runtime 决定是否进入 execute。

## 2. 预检上下文读取

模型任务的版本与设备证据以真实入口使用的解释器、模块、环境和执行站点为准。区分启用 conda 与当前环境，不把登录节点或本机的探测当成计算节点结果。保留 Python/框架版本与构建后端、驱动、CUDA/ROCm/DTK、所需 MPI/编译器、包锁和入口证据。CPU 任务跳过未经要求的加速检查。

1. 读取Runsite 回执 `config_path` 绑定的任务配置，获取：
   - `runtime.execution_profile`（`run_site`、`execution_mode`、`access_mode`）
   - `runtime.conda`（`enabled`、`env_name`、`activate_script`）
   - `runtime.target`（硬件类型）
   - `runtime.script.work_dir` / `runtime.script.code_path`
   - `runtime.ssh.*`（所有远程环境检查需要）
   - `runtime.cluster.*`（SLURM 通道需要）
2. 从上游 handoff 中获取：
   - `execution_channel`（`local_direct` / `local_slurm` / `ssh_direct` / `ssh_slurm` / `scnet_mcp`）
   - 入口脚本路径
   - 业务依赖列表（如有），以及本次 `job_cluster`、需求、`target_identity`、目标事实和输入清单；不以配置默认值覆盖作业参数

具名 HPC 软件的入口按交接的可执行路径和环境初始化方式核对，使用实际作业的站点、分区及运行依赖。适用的 `install_result` 提供安装路径与构建证据。计算节点专属条件沿用现有 Slurm 预检规则。

## 3. 预检项目清单

### 3.1 Conda 配置校验

检查 `runtime.conda` 结构是否有效：

- `runtime.conda` 存在且结构完整
- `enabled` 字段已明确设置（`true` 或 `false`）
- `enabled=true` 时 `env_name` 和 `activate_script`（或可据此渲染最小激活命令）齐备
- `enabled=false` 时为明确写出的值，不得将缺失自动解释为 `enabled=false`

### 3.2 Python 解释器检查

**适用场景**：所有通道。

按当前通道在目标环境执行：

先加载 Runsite 回执绑定的 module 和环境变量。已绑定的 Conda 使用记录的 `activate_script`。若用 `conda run` 且记录了 `env_prefix`，下面的 `-n <env_name>` 使用 `--prefix <env_prefix>`。已绑定非 Conda Python 且记录了 `python_executable` 时，使用该绝对路径。

```bash
# 本地 / conda 环境
python --version
which python

# conda 环境
conda run -n <env_name> python --version
```

**远程环境检查**统一使用 [Installer SSH 入口](install_flow.md)。连接缺失或失败时按 [Runsite 交接](../runsite-handoff.md) 处理。

### 3.3 核心依赖导入检查

**适用场景**：所有通道。原有业务依赖检查保持不变；模型、数据处理或损失函数本身依赖 OneScience 时，`checks.onescience_import` 仍为必需项，导入失败按原规则处理。仅为监控引入的依赖按文末“明确训练监控需求的环境预检”单独检查，不影响业务训练的 readiness。此时业务侧的 `checks.onescience_import` 可记 `skipped`，但必须另行记录实际监控检查结果，不能用 `skipped` 代替监控可用性结论。

```bash
# 业务本身依赖 OneScience 时必须通过；仅监控使用时按文末流程检查实际监控接口
python -c "import onescience; print('onescience import OK')"

# 框架导入和版本
python -c "import torch; print(torch.__version__)"

# 业务依赖（从 handoff 中获取列表）
python -c "import <模块名>; print('<模块名> import OK')"
```

**参考案例**：
- `bionemo.evo2.lightning` 缺失 → 在实际推理中发现模块导入失败后才报错
- `causal_conv1d` 缺失 → 模型加载完成后才报错，浪费了加载时间
- 正确做法：在预检阶段提前发现，避免后续步骤浪费时间

### 3.4 CUDA 扩展可用性检查

**适用场景**：任务使用 GPU 且依赖 CUDA 编译扩展。

```bash
# 检查 torch CUDA 可用
python -c "import torch; assert torch.cuda.is_available(), 'CUDA not available'; print(f'CUDA OK, device count: {torch.cuda.device_count()}')"

# 检查具体 CUDA 扩展
python -c "import <cuda_extension>; print('<cuda_extension> OK')"
```

### 3.5 入口脚本检查

**适用场景**：所有通道。

- 入口脚本路径存在且非空
- 语法编译检查（不实际执行）：

```bash
python -c "import py_compile; py_compile.compile('<脚本路径>', doraise=True); print('Syntax OK')"
```

### 3.6 环境依赖一致性检查

**适用场景**：任务使用 conda 或 pip 环境。

```bash
# pip 依赖一致性检查
pip check

# conda 环境包清单（确认包存在）
conda run -n <env_name> pip list | grep <关键包名>
```

### 3.7 GPU 可访问性检查

**适用场景**：任务需要 NVIDIA GPU 或 DCU。用实际入口的解释器、环境初始化和设备可见范围执行。若当前探测进程运行在沙箱或登录节点，由 Runtime 在实际计算节点上补验。符合[单节点 Slurm Overlay 延后条件](../overlay/environment.md)时，可将待验项绑定到正式作业的启动守卫，`checks.gpu_accessible` 在补验前记录为 `skipped`。

```bash
python - <<'PY'
import torch

assert torch.cuda.is_available()
assert torch.ones(1, device="cuda").add_(1).item() == 2
print(torch.version.hip or torch.version.cuda, torch.cuda.device_count(), torch.cuda.get_device_name(0))
PY
```

按已选卡型核对构建后端。DCU 使用 `torch.version.hip`，NVIDIA GPU 使用 `torch.version.cuda`。其它框架使用等效的设备枚举和最小实际运算。

### 3.8 必要数据文件存在性检查

**适用场景**：任务依赖输入数据文件。

```bash
# 检查文件是否存在
test -f <文件路径> && echo "EXISTS" || echo "MISSING"
```

### 3.9 GPU 显存预算估算

**适用场景**：任务涉及 GPU 推理或训练，且模型/输入规模较大（如蛋白质结构预测、大语言模型推理、长序列处理）。

Slurm 作业优先消费上游 `resource_requirements`，按本次 `job_cluster` 核验目标分区/计算节点；提交机或登录节点的卡数和显存不能作为容量结论。缺少目标侧证据则按 4.3/4.4 延后核验，保留待验项。主机内存 `--mem` 与每卡显存分开检查。

训练任务消费 `training_contract` 和上游资源估算，核对梯度、optimizer、激活、分片及实际后端；不足时返回证据，由编排调整方案。缺估算时交回补齐，不套用下列推理启发式，不用独立多 seed 解决单次训练 OOM。`pending_checks` 优先在目标侧补证；仅每卡容量可在确认目标 Python 已有 CUDA/HIP PyTorch 探测接口后延后，标记 `deferred_device_check=true`。Runtime 必须按作业资源解析流程实际挂接并验证启动守卫；站点身份/限制待验不可由该守卫豁免。其它框架无法提供同等证据时保持 partial，不为守卫额外安装 PyTorch。

以下 1–7 仅用于推理场景，不能替代训练峰值估算：

1. **估算模型权重显存**：
   - 参数量 × bytes_per_element（float32=4, float16=2）
   - 验证方式：检查 checkpoint 文件大小
   ```bash
   du -sh <checkpoint_path>
   ```

2. **估算输入数据显存**：
   - tokens × dimensions × bytes_per_element
   - 对于蛋白质结构预测：num_tokens × token_dim × 4

3. **估算中间激活显存**：
   - 模型权重显存的 2-5 倍
   - 若有 recycles 参数：× (1 + num_recycles × 0.3)

4. **估算结果物化显存**：
   - 输出张量大小 × 2.0（Python 内存拷贝开销）

5. **总估算与可用显存对比**：
   ```bash
   nvidia-smi --query-gpu=index,memory.total,memory.free --format=csv,noheader
   ```

6. **风险判定**：
   | 总估算 / 单卡可用显存 | 风险等级 | 处理方式 |
   |---|---|---|
   | < 60% | 低风险 | 正常执行 |
   | 60%-80% | 中风险 | 在返回结果中标记需启用内存优化参数 |
   | 80%-95% | 高风险 | 在返回结果中标记低内存配置建议（最小 recycles、分段物化） |
   | > 95% | 单卡超限 | 不阻断——进入多卡聚合判断（步骤 7） |

7. **多卡聚合判断**（仅当单卡超限时执行）：
   - 确认任务是否支持多 seed 并行（检查推理入口是否有 `--seed` 参数）
   - 若支持：计算最低配置下每张卡是否可容纳单任务
     - `task_memory_low = model + base_activation × 1.3 + materialization × 0.5`
   - 根据本次 Runsite 选定的后端筛选可用设备。以下是 NVIDIA 的查询示例：
     ```bash
     nvidia-smi --query-gpu=index,memory.free --format=csv,noheader | \
       awk -F', ' -v t=<threshold> '{if($2>t) print "GPU "$1" feasible"}'
     ```
   - 决策：
     | 可行 GPU 数 | 决策 | 返回建议 |
     |---|---|---|
     | 0 | 阻断 | `blocking_reason=gpu_oom_all_gpus_insufficient` |
     | 1 | 单卡低内存模式 | 建议 `num_recycles=1` + 分段物化 |
     | >=2 | 多卡多 seed 并行 | 建议 `num_seeds = feasible_gpus`（不做人为截断） |
   - 若任务不支持多 seed：按原单卡超限处理，阻断并建议降低输入规模

估算结果写入预检报告中的 `gpu_memory_budget` 字段。

本地加速直跑在实际解释器和可见设备范围内按选站传入的 `resource_requirements` 检查每卡显存、卡数、CPU 与主机内存。选择满足容量的设备，在 `evidence.gpu_info` 中记录实际入口需使用的设备及绑定方式，并核验该绑定。设备不可见返回 `local_accelerator_unavailable`，卡数、CPU 或主机内存不足返回 `insufficient_local_resources`，每卡显存不足沿用 `gpu_oom_all_gpus_insufficient`。Runtime 据此处理本地推理回退。缺包、后端不兼容或 ABI 错误沿环境诊断返回。 [Runtime 预检回退](../../../onescience-runtime/references/preflight.md#本地推理资源不足时重新选站)

**参考案例**：
- AlphaFold 3 7PNM (5337 tokens, 10 recycles)：推理 35 GiB + 物化 69 GiB，单卡需求 104 GiB > 可用 83 GiB → 单卡超限。多卡聚合：最低配置 ~74 GiB/卡 < 83 GiB，8 张卡均可行 → 建议 8 seed 多卡并行。
- Evo 2 SAE (100k tokens, FFT 计算)：单次 FFT 需要巨大中间内存。若预检阶段完成估算，可建议分块处理策略（chunk_size=8192）。

## 4. 登录节点 vs 计算节点环境区分（SLURM 通道专用）

在 SLURM 集群环境中，登录节点（login node）与计算节点（compute node）的环境通常不同。

### 4.1 登录节点核心验证项

- Python 解释器存在且可执行
- 验证实际业务依赖和 `torch`（或对应框架）的导入。模型、数据处理或损失函数使用 OneScience 时也检查其导入。仅监控依赖的结果单独记录。由计算节点专属库导致的导入失败按 4.3 处理
- Runsite 指定的 module 可加载，所选 Conda 环境可激活（若启用）
- 入口脚本存在

### 4.2 需要计算节点的验证项

- 目标站点确认仅在计算节点可用的系统共享库
- 设备可见性、GPU 驱动及实际设备运算
- 高速网络库（如 InfiniBand verbs）
- SLURM 作业执行时的实际资源可用性

### 4.3 计算节点专属库缺失的处理

在 Slurm 登录节点用已绑定的 Python 和 module 复现错误。若导入已安装的 `torch` 或业务模块时，动态加载器明确报告缺少目标站点确认只在计算节点提供的库（如某些 DCU 站点的 `libgalaxyhip.so.5`），仅推迟受影响的导入。保留原错误，记录 `missing_libs_on_login_node` 和 `deferred_imports`，并完成其余登录节点检查。普通 Python 缺包、module 加载失败、ABI 错误以及未确认属于节点差异的缺库均按常规失败处理。

设置 `deferred_lib_checks=true` 后，把待验的模块交给 Runtime。在目标计算节点按作业相同的环境初始化复验导入，或确认 Runtime 能在业务入口前执行失败即退出的导入检查。复验或启动检查的安排尚未落实时返回 `partial`。

### 4.4 执行通道差异

- `local_direct` 通道：所有业务必需库依赖必须在当前环境通过，不允许 defer；仅监控依赖的检查结果单列，失败记录 warning
- `local_slurm` 通道：允许将计算节点特有的库检查推迟到 SLURM 作业执行阶段
- `ssh_*` 通道：远端检查按上述规则，登录节点/计算节点以远端环境为准

## 5. 通道级必检项

### 5.1 `local_direct`

- `runtime.script.work_dir` 存在；缺失时可退回到 `runtime.script.code_path` 所在目录
- 当前解释器可执行
- conda 环境可激活（若 `enabled=true`）
- `torch`（或业务框架）及实际业务依赖可导入；模型、数据处理或损失函数依赖 OneScience 时，其导入仍为必检项
- Runsite 回执中的 `execution_target.modules` 为空或可加载

### 5.2 `local_slurm`

- 除入口与环境检查外，确认当前环境可直接调用 `sbatch`、`squeue`、`sacct`
- 本次 `job_cluster`（未提供时取 `runtime.cluster`）的 partition、nodes、cpus_per_task、time_limit 等提交字段齐备
- 测试目录可写

### 5.3 `ssh_direct`

- `runtime.ssh.remote_work_dir` 与 SSH 连接信息齐备
- 本地测试目录、入口脚本、远端工作目录和远端写入权限齐备
- readiness 检查必须通过 SSH 确认，不得用本地 import 结果替代远端环境结论
- 不要求 SLURM 字段或 `sbatch` / `squeue` / `sacct` 可用

### 5.4 `ssh_slurm`

- `runtime.ssh.remote_work_dir` 与 SSH 连接信息齐备
- 远端工作目录、入口脚本、SLURM 提交所需字段齐备
- readiness 检查必须通过 SSH 确认，不得用本地 import 结果替代远端环境结论

### 5.5 平台作业的环境检查

- 通过任务级 SSH 连接核验与业务站点对应的登录环境、远端目录和输入文件。
- 平台提交参数交 Runtime 核验。GPU 可见性等计算节点专属检查交 Runtime 在作业侧核验。
- 本地测试目录、运行命令和提交清单存在；远端输入清单中的数据、权重及变换在目标环境可读

## 6. 预检失败处理流程

针对已要求的后端检查目标进程设备可见性、扩展 import/最小算子或 ABI、入口可读与依赖一致性。多节点另核对该框架支持的通信后端、launcher 和共享挂载，必要时将验证交既有受控 compute-node 分支。区分资源未分配、设备不可见、后端不匹配、依赖/ABI 失败和需延后到计算节点验证，并附真实命令结果。

### 6.1 失败分类

| 失败类型 | 判定条件 | 处理方式 |
|----------|----------|----------|
| Conda 配置缺失 | `runtime.conda` 缺失或结构无效 | 进入 conda 发现/安装流程 |
| 仅监控依赖/版本/配置不可用 | 不影响模型、数据或优化器运行 | 明确要求监控时，缺失依赖沿用现有缺包处理流程；无法补齐或仍不可用时记录 unavailable/warnings，保留训练 readiness |
| 缺失业务必需 Python 包 | `ModuleNotFoundError` | 进入 `install_intent=python_packages` 安装流程 |
| 缺失 CUDA 扩展 | `ImportError` + CUDA 相关 | 进入源码编译安装流程 |
| 缺失数据文件 | 文件不存在 | 返回阻断，建议 orchestrator 插入下载/定位步骤 |
| 权限问题 | `PermissionError` / `Access denied` | 返回阻断，要求用户授权或调整 |
| GPU 不可用 | `torch.cuda.is_available()=False` | 确认是否需要 GPU；若需要则返回阻断 |
| 环境不一致 | `pip check` 返回冲突 | 进入 `pip install` 修复冲突 |
| GPU 显存不足（单卡） | 显存预算估算 > 95% 且任务不支持多 seed | 返回阻断并建议降低输入规模 |
| GPU 显存不足（全部卡） | 多卡聚合后 0 张卡可行 | 返回阻断，`blocking_reason=gpu_oom_all_gpus_insufficient` |
| GPU 显存高风险（多卡可行） | 多卡聚合后 >=2 张卡可行 | 返回 `partial` 状态，附带多 seed 并行建议 |

### 6.2 修复规则

1. 预检失败后，installer 先分析失败原因
2. 对于 installer 可自行修复的项（缺包、conda 配置），直接进入对应安装/修复分支
3. 修复完成后重新执行预检；预检通过后方可返回成功状态
4. 对于超出 installer 边界的问题（权限、数据文件、GPU 硬件不足），返回阻断状态并附带建议

### 6.3 不应阻塞的情况

以下情况不应判定为预检失败：
- OneScience 监控不可用时先检查原生 TensorBoard；两个后端均不可用，或平台身份/采集连接不可用时单列监控 warning，不降低业务 readiness，不自动重训
- SLURM 通道中登录节点缺失计算节点专属共享库（按 4.3 规则处理为 deferred）
- 预估显存使用 < 60% 但 `nvidia-smi` 显示有其他进程占用（记录 warning，不阻塞）

## 7. 输出契约

在现有结果中按需附 `environment_evidence`，记录目标/节点类型、实际解释器、框架构建、设备结果、依赖锁引用、扩展/通信/挂载证据及未测项。监控后端就绪证据沿现有分支单列。

预检完成后返回结构化结果：

```yaml
preflight_result:
  status: passed | partial | failed | blocked
  checks:
    conda_config: passed | failed | skipped
    python_interpreter: passed | failed | skipped
    onescience_import: passed | failed | skipped | deferred
    torch_cuda: passed | failed | skipped
    business_dependencies:
      - name: <模块名>
        status: passed | failed | deferred
    entry_script: passed | failed | skipped
    environment_consistency: passed | failed | skipped
    gpu_accessible: passed | failed | skipped
    data_files: passed | failed | skipped
    gpu_memory_budget:
      estimated_total_gb: <数值>
      available_per_gpu_gb: <数值>
      risk_level: low | medium | high | exceeded
      recommendation: <建议文本>
  warnings: []
  environment_evidence: {}  # 加速作业记录 config_sha256、target_identity、accelerator_kind 与真实环境证据
  missing_libs_on_login_node: []
  deferred_imports: []  # 各项记录 module 和 missing_library
  deferred_lib_checks: false
  deferred_input_files: []  # 仅站点允许延后的任务资源精确绝对路径
  deferred_device_check: false  # 仅已确认可挂接目标 CUDA/HIP 守卫时为 true
  blocking_reason: <未解除的阻断或缺口；partial/blocked 时填写>
  next_action: <修复建议或 continue>
  resume_target: <委托来源，如 onescience-runtime 或 onescience-orchestrator>
  resume_phase: <恢复阶段>
```

## 8. 硬门禁

文件系统策略由 Task State 绑定。对新业务执行，在实际目标、环境和作业分配核验隔离启动器，以受控文件验证工作区可读写、授权外部输入只读和其他路径拒绝。把验证结果交 Runtime。 [任务文件系统隔离](../../../onescience-runtime/references/task_filesystem.md)

- 预检验证阶段：可直接执行所有检测命令，不需要用户确认。
- 检测完成后只报告结果；若需进入安装/修复分支，仍需获得用户明确同意（遵循 installer 主流程的硬门禁规则）。
- `run_site=remote` 时，所有 Installer 检测通过任务级 SSH 连接执行。
- 不得在预检阶段创建 conda 环境或安装任何包；如需修复，应切换到对应的安装分支。
- 检测失败不等于任务失败；installer 按 6.1 分类表决定是自行修复、返回 `failed` 还是 `blocked`。

## 9. 与主流程的关系

当 `installer_reason=preflight_validation` 时：
- 跳过 `discover-route.md` 中的意图识别（意图已知 = 预检验证）
- 跳过 bootstrap 和 python_packages 安装分支
- 直接进入本文件的预检流程
- 若预检发现环境缺失需要修复，再路由到对应安装分支
- 完成后按 `resume_target` 回到调用方

## 明确训练监控需求的环境预检

仅明确或持久化要求监控时检查，在实际训练环境使用实际训练解释器；远端训练不以本机环境代替。检查继续由 installer 负责，完整选路策略由监控任务卡维护。

1. 检查 OneScience 监控公共接口和目标版本兼容性；可用时保留 capabilities 原始报告。
2. OneScience 不可用时检查 `from torch.utils.tensorboard import SummaryWriter`。预检不创建 writer 或测试事件；最终后端由训练启动时的真实初始化决定。
3. 明确要求监控时，缺失依赖沿用现有缺包处理流程。无法补齐或仍不可用时报告监控告警，保留业务 readiness；模型本身依赖 OneScience 时，该业务依赖仍按原规则检查。
4. 显式关闭监控时跳过后端选择，缺身份或采集连接单独报告；安装沿用已有授权。

环境预检不附加 verify 或真实事件验收。正常训练写事件后交给现有采集流程；用户明确要求验证或诊断时，runtime 再按范围检查已有证据。

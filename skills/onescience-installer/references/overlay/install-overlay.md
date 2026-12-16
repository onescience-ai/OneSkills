# 个人 Overlay 安装工作流

用户要求创建个人环境，或已确认任务需要补装个人依赖时使用本流程。沿用安装授权和任务的 Runsite 回执。从 `runtime.environment` 获取 Base、目标账号、个人 Overlay 名称（`overlay_name`）和站点 `overlay_profile`。OneScience 的个人 Overlay 名称固定为 `<账号名>-onescience`，FlagOS-OneScience 固定为 `<账号名>-flagos-onescience`。Installer 根据站点配置执行查询、创建、装包和初始化。缺少站点配置时，按 [Runsite Overlay 交接](../../../onescience-runsite/references/overlay/environment.md)补齐。

## 创建、装包和验证

1. 自动补装使用 `overlay --repair-from <探测回执>` 和对应的 `--repair-package MODULE=SPEC`。Installer 核对回执和 Runsite 绑定，复查回执中的全部业务模块，只安装仍缺失且有对应包规格的依赖。复查可以直接返回可复用的环境或具体导入错误。
2. 显式创建或安装使用 `overlay --install`。每项包用一个 `--package`，每个待验证模块用一个 `--import`。创建空 Overlay 时省略包参数。Installer 在目标站点核对账号，按需创建并激活固定名称的 Overlay，使用站点安装命令装包并在同一环境复验导入。远端操作使用任务绑定的 Installer SSH 连接。
3. 确认回执为 `status=success` 后调用 `bind`。脚本将已验证的环境写入任务 `.onescience/onescience.json` 的 `runtime.overlay`，并返回 `binding`。将结果交给编排器，从原预检步骤恢复。

## 补装依赖示例

将下方两个路径换成本次实际的 Installer 目录和任务根。示例在该任务绑定的目标站点补装 `PyYAML` 并验证 `import yaml`。

```bash
installer_dir="/path/to/onescience-installer"
task_dir="/path/to/task"
probe_report="$task_dir/.onescience/environment/overlay_probe.json"
repair_report="$task_dir/.onescience/environment/overlay_repair.json"

mkdir -p -- "$task_dir/.onescience/environment"
python3 "$installer_dir/scripts/task_environment.py" overlay \
  --task-dir "$task_dir" --import yaml > "$probe_report"
```

当探测回执为 `overlay_dependencies_missing` 时补装。

```bash
python3 "$installer_dir/scripts/task_environment.py" overlay \
  --task-dir "$task_dir" --repair-from "$probe_report" \
  --repair-package yaml=PyYAML > "$repair_report"
```

将成功的探测或补装回执写回配置。以下使用补装回执。

```bash
python3 "$installer_dir/scripts/task_environment.py" bind \
  --task-dir "$task_dir" --probe-report "$repair_report"
```

创建、装包或导入失败时保留探测回执中的 `reason` 和 `detail`，交给编排器处理。SSH 连接缺项按[运行站点交接](../runsite-handoff.md)恢复。修正后继续使用同一个个人 Overlay，按尚未满足的依赖重新执行安装。

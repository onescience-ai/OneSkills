# 个人 Overlay 安装工作流

用户要求创建个人环境，或已确认任务需要补装个人依赖时使用本流程。沿用安装授权和任务的 Runsite 回执。从 `runtime.environment` 获取 Base、目标账号和站点 `overlay_profile`。OneScience 使用 `<账号名称>-onescience`，FlagOS-OneScience 使用 `<账号名称>-flagos-onescience`。Installer 根据站点配置执行查询、创建、装包和初始化。缺少站点配置时，按 [Runsite Overlay 交接](../../../onescience-runsite/references/overlay/environment.md)补齐。

## 创建、装包和验证

1. 整理待安装包的规格和要验证的 Python 模块名。每项包用一个 `--package`，每个业务模块用一个 `--import`。仅创建空的个人 Overlay 时省略 `--package`。包名与导入名可以不同，例如 `PyYAML` 对应 `yaml`。
2. 调用 `task_environment.py overlay --install`。Installer 在目标站点核对实际账号，初始化选定的 Base，再查询固定名称的 Overlay。缺失时调用站点的 `create` 并复查，已有时直接加载。随后使用站点的 `install` 将指定包安装到个人 Overlay，在加载同一 Base 与 Overlay 的 Python 中验证导入。远端操作使用任务绑定的 Installer SSH 连接。
3. 确认探测回执为 `status=success` 且 `overlay.use_overlay=true` 后调用 `bind`。脚本把 Base、账号、Overlay 名称和已验证的 Python 写入任务 `.onescience/onescience.json` 的 `runtime.overlay`，并返回 `binding`。将绑定和安装结果交给编排器，从原预检步骤恢复。

## 补装依赖示例

将下方两个路径换成本次实际的 Installer 目录和任务根。示例在该任务绑定的目标站点补装 `PyYAML` 并验证 `import yaml`。

```bash
installer_dir="/path/to/onescience-installer"
task_dir="/path/to/task"
probe_report="$task_dir/.onescience/environment/overlay_install.json"

mkdir -p -- "$task_dir/.onescience/environment"
python3 "$installer_dir/scripts/task_environment.py" overlay \
  --task-dir "$task_dir" --install --package PyYAML --import yaml > "$probe_report"
```

确认回执通过后写回配置。

```bash
python3 "$installer_dir/scripts/task_environment.py" bind \
  --task-dir "$task_dir" --probe-report "$probe_report"
```

创建、装包或导入失败时保留探测回执中的 `reason` 和 `detail`，交给编排器处理。SSH 连接缺项按[运行站点交接](../runsite-handoff.md)恢复。修正后继续使用同一个个人 Overlay，按尚未满足的依赖重新执行安装。

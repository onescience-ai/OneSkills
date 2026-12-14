# 具名 HPC 软件的运行库准备与节点验收

适用于声明了 `isolated_runtime` 且执行策略要求使用任务内运行库的构建。首个适配为 VASP 6.4.2 DTK 26.04，目标为本地原生 Slurm 单节点、单任务、单 DCU。构建与运行库需求由 HPC 原语提供，站点回执绑定目标，组件根路径由站点和本次授权确定。

## 准备运行库

用 `hpc_package.py` 解析选定构建，保存 JSON。按普通流程安装主归档，随后在目标任务根执行 Installer 的 `hpc_runtime.py`。它根据构建声明从站点已选组件根暂存文件，保留必要的库别名，原子发布并核对校验值。记录明确的缺项，重试时复用校验通过的副本。

```sh
python3 scripts/hpc_runtime.py --workspace "$task_dir" --package "$package_json" \
    --install-dir "$relative_install_dir" --executable bin/vasp_std \
    --sources "$authorized_component_roots" > "$task_dir/.onescience/hpc-runtime.json"
```

来源 JSON 是清单中组件名到目标站点绝对路径的映射。VASP 构建使用与站点匹配的 DTK 26.04、HYHAL、MKL、Intel OpenMP 和 Intel MPI 根。经校验并按原组件布局解包的配套归档也可以提供这些根。材料库、站点数据和其他任务目录不由此流程隐式授权。归档校验和运行库暂存分别记录结果。实际运行前，按下节核对计算节点上的库和设备。

## 计算节点运行库和设备验收

1. 用 Runtime 的 `prepare_slurm_job.py --hpc-runtime` 解析已绑定站点的队列资源并保存回执。用 `hpc_slurm.py --workspace "$task_dir" --resolution "$resolution"` 在任务内渲染探测与正式作业入口。Task State 绑定 `allocated_dcu: true` 与空 `devices`。Runtime 通过原生 Slurm 提交生成的 `.onescience/hpc/probe.slurm`，工作目录和日志路径均在任务内。
2. 等待节点探测退出码为 0。由 Installer 将探测输出中的 `hpc_runtime` 原样录入 `preflight_result`。在与正式作业匹配的文件权限下核验库解析、分配设备数量、rocBLAS 和构建指定的 FFT 尺寸。文件隔离与库和设备检查在同一次探测中生效。失败时保留 Slurm 和探测日志并返回具体缺项。
3. 正式作业通过 Runtime 的 `job_lifecycle.py` 提交。指定 `.onescience/hpc/run.slurm`、资源回执及包含 `hpc_runtime` 节点验收结果的 `preflight_result`，用通常的作业引用观察结果。此分支绑定原生 HPC 运行库。资源、隔离策略、程序与依赖内容都由已绑定入口复核。

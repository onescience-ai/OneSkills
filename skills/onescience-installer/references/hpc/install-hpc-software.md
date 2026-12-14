# HPC 软件安装

## 选择软件、构建和安装位置

1. 确认站点、目标路径和安装授权。远端操作使用已绑定的 SSH 通道。缺少连接时按 [Runsite 交接](../runsite-handoff.md) 请求 `purpose=installer_ssh`，恢复本步骤后继续。
2. 编排步骤传入 `inputs.hpc_software_resource` 时，核对条目的软件名和 `type=hpc_software_primitive`，从 `content.installation.packages` 取得构建清单，从 `content` 取得安装、验证和初始化资料。独立安装按软件名使用同一套构建清单。需要原语正文时交编排器按软件名召回使用说明和参考资料。已有 GROMACS、LAMMPS profile 继续提供目录及适用的安装和验证配置。仅有 profile 的软件使用 profile 中的下载信息。
3. 按目标加速器、DTK/MPI 及用户要求的执行方式选择构建。GROMACS 未指定变体时默认选 serial，要求 MPI 时选 mpi。当前站点兼容性未知时保留待验项，有多个符合要求且无默认值的构建时列出候选。
4. `inputs.hpc_install_scope=task` 使用目标任务根下的 `.onescience/software/<软件名>/<构建>/`。`standalone` 使用用户指定的路径、profile 的默认目录或目标侧 `~/hpc_software/<软件名>/<构建>/`。旧交接含原语条目时默认 `task`，直接响应用户的安装请求时默认 `standalone`。已有符合本次构建的安装时直接核验和复用。目录有其他内容时，保留现有文件并确定独立安装位置。

## 解析下载地址

两种入口均使用 `scripts/hpc_package.py`。命令接受软件名、可选的 `--version`、`--build` 和 `--variant`。已有 handoff 时，通过 `--resource` 传入仅包含匹配原语条目的 JSON 文件。独立安装可使用同一插件随附的原语元数据。解析结果含 `build`、`archive_name`、`package_url` 和 `source`。

```bash
python3 "$installer_scripts/hpc_package.py" vasp
python3 "$installer_scripts/hpc_package.py" gromacs --variant mpi
python3 "$installer_scripts/hpc_package.py" vasp --resource "$hpc_software_resource_file"
```

已有同一站点和构建的有效安装或已校验归档时直接复用。需要下载时按显式指定的 `--package-url`、站点为当前构建配置的 `--site-package-url`、所选构建内置的 `package_url` 取值。既有站点通过 `PACKAGE_URL` 或软件专用变量提供地址时，核对构建后按站点覆盖传入。默认地址直接用于下载，无需先设置环境变量。对含授权信息的覆盖值，按目标侧执行环境传递并避免写入持久化日志或回执。

## 下载、发布和验证

1. 使用 [HPC 命令模板](install_flow.md) 在目标站点下载。归档固定使用解析出的 `archive_name`，任务安装的归档保存在 `.onescience/software/<软件名>/.downloads/`。检查目标磁盘空间及下载工具。成功下载后记录实际归档路径和字节数。
2. 核对发布者提供的校验值（如有），记录实际 SHA-256。按应用资料检查实际归档布局、路径和链接，在目标文件系统的临时目录解包，确认内容和链接只能落在安装目录内。按该构建资料决定是否移除顶层目录或排除已知不安全的条目。验证成功后再发布，失败时保留已有有效安装。
3. 按所选构建的原语或 profile 验证包布局、可执行入口和初始化文件。VASP 6.4.2 DCU 检查 `env.sh` 与所选 `bin/vasp_*`，GROMACS 检查对应变体的 `bin/gmx` 或 `bin/gmx_mpi`。含 wheel 的构建按原语核对 wheel 与解释器，再由配置了 Python 环境的步骤处理安装或使用。需要计算节点才能完成的检查交给 Runtime，保留具体待验项。
4. 通过 `execution_result` 返回 `install_result` 和原恢复位置。独立安装同时给出按该软件初始化环境的命令。站点通道故障、缺少构建或下载地址、下载失败、校验失败各自记录具体原因。

业务步骤要运行声明了 `isolated_runtime` 的构建，并且已绑定任务内运行库时，按[运行库准备与节点验收](isolated-runtime.md)补齐依赖并登记回执。Runtime 在实际计算节点验收该构建依赖的库和设备。

安装回执包含 `software_name`、`software_version`、`build`、`target_identity`、`install_dir`、`download_state`、`extract_state`、`verify_state`、`install_state` 和 `next_action`。实际取得归档时记录 `archive_path`、`archive_size_bytes`、`archive_sha256` 和来源标识。已验证入口时写入绝对路径及环境初始化方式。

按站点既有容器或 Spack 配置安装、使用的任务，沿所选容器或 Spack 入口核对镜像、绑定或构建依赖。 [Apptainer GPU](https://apptainer.org/docs/user/latest/gpu.html) · [Spack Environments](https://spack.readthedocs.io/en/latest/environments.html)

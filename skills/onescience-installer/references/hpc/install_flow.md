# HPC 安装命令模板

从 [HPC 软件安装](install-hpc-software.md) 获取所选构建、实际包地址和目标目录。命令中的参数由 Installer 根据已解析路径和包记录设置，路径及 URL 用引号传入。所有阶段使用同一目标。远端从控制端使用 `task_environment.py run-remote --task-dir <任务目录>`，通过标准输入传递在目标运行的 Bash 脚本。

## 下载归档

在目标侧设置 `archive_dir`、`archive_name` 和 `package_url`。仅当没有完整可校验的归档时执行下载。

```bash
set -e
mkdir -p -- "$archive_dir"
archive="$archive_dir/$archive_name"
partial=$(mktemp -- "$archive.part.XXXXXX")
trap 'rm -f -- "$partial"' EXIT
curl --fail --location --output "$partial" -- "$package_url"
tar -tzf "$partial" > /dev/null
mv -- "$partial" "$archive"
wc -c < "$archive"
sha256sum -- "$archive"
```

已有同一来源的部分归档且能确认无其他进程写入时，可使用 `curl -C -` 续传。若构建的安装配置使用 `wget`，用 `wget -O "$partial" -- "$package_url"`，后续校验和发布步骤相同。按工作流完成校验后使用归档。

## 解包

先核对归档的成员及链接，确认可按对应构建的布局解包，然后在与安装位置同一文件系统的暂存目录执行。

```bash
tar -xzf "$archive" -C "$stage_dir"
```

旧 profile 明确要求 `--strip-components=1` 时按其布局使用该参数。按原语从实际解包结果定位软件目录和验证入口。

## 验证

在暂存目录检查该构建的实际文件和入口。对于需要加载初始化文件的构建，以所选包为准。旧 profile 使用其 `verify.command` 和环境配置。例如 GROMACS serial 在加载匹配的运行模块和包初始化后执行 `gmx --version`。当初始化依赖最终安装路径时，发布后复核最终入口，校验失败时保留失败回执和可恢复位置。

# 任务文件系统隔离

编排器为每个新任务绑定独占工作目录。该任务的准备、实现、测试、运行、评估、报告、子任务和重试继承同一个边界。任务进程拥有工作目录的读写权限，外部数据、权重和环境按已授权的具体路径只读开放。用户真实家目录中的普通文件及相邻任务目录保持隔离。外部普通家目录文件可由受信任的控制面按已授权输入复制到任务目录。

## 绑定与派发

在首次派发前，使用宿主绑定的任务目录初始化 Task State。任务根必须是独占目录，不能是用户家目录、公共 workspace 根或两者的父目录。设备列表由目标环境核验，并受实际作业分配约束。

~~~yaml
output_root: /work/task-42
task_filesystem_required: true
task_filesystem:
  write_root: /work/task-42
  read_only: []
  devices: []
~~~

远端选站成功后，使用 Runsite 回执的最终远端任务目录设置同形状的 remote_task_filesystem。外部路径与设备列表使用该目标的绝对路径。子步骤不得覆盖绑定。Runtime 提交记录保存实际使用的绑定。历史作业查询、取消和回收按原记录处理。

工具调用及原生子任务需要宿主提供同一文件系统隔离。OpenCode 插件可由宿主在启动时通过 ONESCIENCE_TASK_FILESYSTEM_POLICY 提供上面的 task_filesystem 对象，绑定单个任务。此模式的 Bash 经隔离入口执行，通用文件工具改由隔离后的 Bash 执行。知识缺口记录沿受限的任务状态文件路径写入。其他宿主使用自己提供的文件工具和子任务沙箱。如果宿主不能绑定权限，当前任务保持在执行前。

调度连接、文件准备、预检凭据和回收由受信任的控制面按已绑定路径执行。业务进程看到只读的控制记录。安装目录、调度凭据与同级项目文件不授予业务进程。宿主启动普通步骤时使用如下入口，其中 policy.json 为受信任控制面保存的绑定文件。

~~~bash
python3 -I /path/to/task_filesystem.py \
  --policy-file /path/to/policy.json --cwd /work/task-42 -- \
  /usr/bin/python3 /work/task-42/process.py
~~~

## 预检与运行

本地及 SSH 直跑在启动入口验证 Bubblewrap。单节点本地及 SSH Slurm 的提交脚本在计算节点用同一入口启动业务代码。对用户要求限制目录访问的任务，在 Task State 设置 `task_filesystem_required`。Slurm 预检以同一启动方式验证任务目录读写、外部授权路径只读及未授权路径拒绝，并覆盖子进程。Installer 在 `preflight_result.filesystem_isolation` 记录 `status: passed` 和实测 `policy`。Runtime 校验该证据与将使用的策略一致后提交。站点缺能力时沿原 Runsite 选站流程处理。

经 Runsite 核验具备单 DCU 字符设备隔离能力时，受保护的 HPC 作业可在 Task State 绑定 `allocated_dcu: true` 和空 `devices`。计算节点在实际 Slurm 分配内只绑定可打开的唯一 render 设备及 `/dev/kfd`，并映射 HIP 所需的 `/sys/dev/char` 和 HYCU 驱动版本文件。隔离进程使用任务内生成的当前账号记录及私有临时目录。该分支遮蔽 `/usr/local`，支持从任务目录加载已暂存的站点运行库。

使用具体环境前缀和必要的软件配置挂载。任务缓存、临时文件和训练日志落在任务根之内。目录内的嵌套文件系统及能写入同一外部文件的硬链接需要移除或将输入复制入任务目录。Bubblewrap 为本地及单节点 Slurm 提供当前的隔离后端。托管 SCNet 提交和多节点 Slurm 需要能对每个实际执行进程施加相同策略的站点启动入口，当前受保护的提交会返回能力缺口。

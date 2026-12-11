---
name: onescience-runsite
description: 解析、校验和复用 OneScience 运行站点配置。用于确认任务的执行位置、调度方式、接入方式和站点资源，保存配置并回传目标事实。
type: executor
capabilities:
  owns:
    - 运行站点配置解析、校验、保存和复用
    - 远程连接验证
    - 站点、调度方式与接入方式选择
    - 站点资源和配置缺项核对
  not_owns:
    - 安装
    - 软件环境就绪检测
    - 业务资源需求估算
    - 作业提交
    - 运行执行
  inputs:
    - onescience.json
    - 任务目录和站点策略
    - resource_requirements、job_resources、站点探测回执（适用时）
  outputs:
    - onescience.json
    - runsite_handoff
  downstream:
    - scnet-chat
  prereq: []
  intent_aspects:
    - runsite_config
    - site_configuration
  operation_types:
    - create
    - adapt
  artifact_types:
    - config
  domains:
    - general
  trigger_keywords:
    - 运行站点
    - run_site
    - SSH配置
    - SLURM配置
    - 远程连接
    - 平台配置
    - 集群配置
---

# OneScience 运行站点

Runsite 根据任务约束、已有配置和站点事实解析执行目标。站点能力由 Runsite 核验，软件环境由 Installer 校验，入口和作业由 Runtime 执行。

## 输入获取方式

读取上下文 `step_handoff`。有调用方绑定的文件交接时读取该文件，并原子写回本次回执。按调用方交接取得任务目录、配置路径、目标限制和已有证据。 [文件交接契约](../onescience-orchestrator/references/file_handoff_contract.md)

## 先读哪个

| 当前任务 | 参考文件 |
|---|---|
| 检查、复用或调整已有配置 | [已有配置](references/check_existing_config.md) |
| 配置本地站点 | [本地站点](references/local_runsite.md) |
| 配置远端站点或验证连接 | [远端站点](references/remote_runsite.md) |
| 按训练或推理需求自动选择站点 | [自动选站](references/runsite_interaction_flow.md) |
| 核对字段与交接格式 | [站点契约](references/runsite_contract.md) |

## 配置与交接

`accelerator_kind` 和分区描述算力，`execution_mode` 描述调度，`environment_mode` 描述软件环境。同一个 DCU Slurm 分区可以使用个人 Overlay 或直接安装环境。

新执行缺省使用[个人 Overlay](references/overlay/environment.md)。用户明确选择 `environment_mode=direct` 时进入[直接安装模式](references/direct/environment.md)。Overlay 有可用的首选 Base 或唯一可用 Base 时直接绑定。多个 Base 可用、无有效首选且用户未选定 Base 时，返回 `choose_base_environment` 交给宿主单选。继续同一次执行时传 `resume_environment=true` 或明确传入原模式和 Base，沿用有效绑定。

先根据当前任务选择参考分支。已有配置作为解析和增量写入的基础。核对站点身份、调度方式与接入方式后，通过 `runsite_handoff` 向调用方回传配置路径、目标和证据。缺项按当前分支续接。

Runsite 执行只读站点探测并维护站点字段。Installer 管理 `runtime.conda` 和 `runtime.overlay`。作业提交、观察和执行恢复由 Runtime 负责。

收到 `purpose=installer_ssh` 时，走 [Installer 专用 SSH 配置](references/remote_runsite.md#installer-专用-ssh-配置)。

# 个人 Overlay 选站

本地 Linux 站点可读取 SDK 26.10 的 `only-onescience/activate-current.sh` 时，Runsite 自动提供该站点的 OneScience 配置。启动 Runsite 前可通过绝对路径设置 `ONESCIENCE_OVERLAY_ROOT`（兼容旧变量 `ONESCIENCE_USER_VENV_ROOT`）。Installer 和 Runtime 使用同一根目录，按当前发行版本和个人名称定位 Overlay。

新执行缺省使用 Overlay。请求可用 `base_environment` 明确选择 `onescience` 或 `flagos-onescience`。目标账号取自实际运行站点。本地查询目标进程 UID 对应的用户名，SSH 使用连接绑定的账号，平台使用已确认的运行账号。

在同一份站点配置的 `runtime.environment_profiles` 中维护 `direct`、以 Base 名为键的 `overlay`，以及可选的 `default_base_environment`。也可在选站请求传入该配置。用户未选定 Base 时，自动绑定当前站点可用的首选 Base 或唯一可用 Base。多个 Base 可用且无有效首选时返回 `choose_base_environment`。已选 Base 不可用但仍有其他 Overlay Base 时，返回 `choose_base_environment` 供用户重选。没有可用的 Overlay Base 时返回 `resolve_environment_profiles`，由编排器补齐站点能力。只有明确选择直接安装的请求才进入 `direct`。

Runsite 从已选站点获得对应的 `overlay_profile`。以下 JSON 展示查询、创建和装包命令的字段结构。激活脚本按 [Runtime 的固定 Base 映射](../../../onescience-runtime/references/overlay/environment.md)选取。

```json
{
  "environment_mode": "overlay",
  "base_environment": "onescience",
  "overlay_profile": {
    "base_environment": "onescience",
    "detect": ["/site/overlay-manager", "detect", "{base_environment}", "{overlay_name}"],
    "create": ["/site/overlay-manager", "create", "{base_environment}", "{overlay_name}"],
    "install": ["/site/overlay-manager", "install", "{base_environment}", "{overlay_name}", "{packages}"]
  }
}
```

按 argv 解析命令。查询退出码 0 表示存在，1 表示缺失，其余值表示失败。安装命令将依赖写入指定个人 Overlay。创建和安装均须支持重试。

Runsite 将选定的模式、Base、目标账号和站点 profile 绑定到 `runtime.environment`。Runsite 根据目标账号和 Base 自动生成个人 Overlay 名称（`{overlay_name}`）：OneScience 固定为 `<账号名>-onescience`，FlagOS-OneScience 固定为 `<账号名>-flagos-onescience`。缺少站点 profile 或账号时回传缺项。成功后，Installer 在目标站点验证实际账号和环境。

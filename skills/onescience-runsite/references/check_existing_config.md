# 检查已有配置

优先检查交接指定的配置路径。任务已有 `.onescience/onescience.json` 时以任务配置为准。旧调用可以继续传入任务或项目根目录的 `onescience.json`。已有配置满足当前任务约束时，核验适用的连接和站点事实后回传。缺项按本地或远端站点分支补齐。

显式维护可运行 `runsite_config.py --config-path <配置路径> check` 或 `show`，查看完整性和脱敏摘要。

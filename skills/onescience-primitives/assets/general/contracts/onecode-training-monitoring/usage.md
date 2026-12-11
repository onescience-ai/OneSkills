# OneCode 代码生成与执行交接

代码阶段交付真实训练入口、业务配置和监控接入逻辑。实际提交使用原工具并携带 onecode_execution={task_type:"training",monitoring:{enabled:true}}；MCP 同时传 monitoring.work_dir=本次实际远端绝对工作目录。无需预先登记脚本，不在项目文件中保存本次运行身份。先生成后执行、同轮生成执行均走原入口，继承“暂不运行”。

## 运行时绑定配置

平台只注入 ONECODE_* 身份和清单上下文，不保证替你生成 ONESC_MONITOR_CONFIG。业务训练脚本沿现有交接读取注入 run/attempt，优先使用 ONECODE_TENSORBOARD_DIR 构建本次独立绝对 output_dir；独立执行时才使用明确配置的输出目录，在两个后端之外保留该上下文；OneScience 分支再创建 MonitorConfig；或写本次独立配置文件后 from_file。ONESC_MONITOR_CONFIG 若使用，必须指向这份本次实际配置，禁止所有任务共享覆盖同一个文件。

未拿到完整身份时可以独立采集，但不能伪造平台身份、默认写共享 runtime.json 或称已关联。sbatch 脚本保留环境导出，不用 --export=NONE 丢弃身份；Slurm spool 中的 BASH_SOURCE 不能用来推断项目路径，使用已配置的实际工作目录。

## 默认事件目录直接采集

训练代码使用注入的 ONECODE_TENSORBOARD_DIR 初始化实际 writer。平台已绑定本次独立目录；本地/SSH/MCP 的默认目录采集均不要求训练代码写 runtime.json，也不需要调用报告函数。OneScience 的 MonitorConfig.output_dir 和原生 TensorBoard 的 log_dir 都使用该事件根目录，真实事件可以位于其后端子目录中。task/run/attempt 来自 ONECODE_*，不用报告文件来获取身份。

## 特殊场景的标准运行报告

仅自定义目录发现或 SCNet 实际子作业身份交接使用以下函数。自定义目录发现需在原提交参数中显式配置 monitoring.runtime_manifest_path；普通默认目录不能因为环境里仍有兼容用的 ONECODE_RUNTIME_MANIFEST 就额外生成报告。不要自行拼装另一种 JSON 格式，也不要把 loss/设备等业务结果写进平台报告。

以下是知识片段，不是独立启动器。与通用工具卡 open/close 边界配合使用；rank 用业务实际全局 rank。该函数不负责指标写入，也不属于 OneScience 公共接口。

```python
def onecode_runtime_context(output_root):
    import os
    from pathlib import Path
    keys = ("ONECODE_TASK_ID", "ONECODE_RUN_ID", "ONECODE_ATTEMPT_ID",
            "ONECODE_EXECUTION_TARGET")
    if not all(os.environ.get(key, "").strip() for key in keys):
        return None  # Independent execution must not forge a platform association.
    injected = os.environ.get("ONECODE_TENSORBOARD_DIR")
    root = Path(injected).resolve() if injected else Path(output_root).resolve() / os.environ["ONECODE_RUN_ID"] / os.environ["ONECODE_ATTEMPT_ID"]
    return {"schema":"onecode.training/v1", "kind":"training", "taskId":os.environ["ONECODE_TASK_ID"],
            "runId":os.environ["ONECODE_RUN_ID"], "attemptId":os.environ["ONECODE_ATTEMPT_ID"],
            "executionTargetRef":os.environ["ONECODE_EXECUTION_TARGET"], "eventRoot":str(root)}

def publish_onecode_runtime(context, *, title, rank, training_exit_code=None):
    import json
    import logging
    import os
    import tempfile
    from pathlib import Path
    if rank != 0 or context is None or not os.environ.get("ONECODE_RUNTIME_MANIFEST", "").strip():
        return False
    temporary = None
    try:
        for field, key in (("taskId","ONECODE_TASK_ID"),("runId","ONECODE_RUN_ID"),
                           ("attemptId","ONECODE_ATTEMPT_ID"),("executionTargetRef","ONECODE_EXECUTION_TARGET")):
            if context[field] != os.environ[key]:
                raise ValueError("platform identity mismatch")
        target=Path(os.environ["ONECODE_RUNTIME_MANIFEST"])
        if not target.is_absolute() or not Path(context["eventRoot"]).is_absolute():
            raise ValueError("absolute runtime/event paths required")
        event=dict(context,title=title)
        if os.environ.get("ONECODE_REGION"):
            event["region"]=os.environ["ONECODE_REGION"]
        if os.environ.get("SLURM_JOB_ID"):
            event.update(jobRef=os.environ["SLURM_JOB_ID"],scheduler="slurm")
        if training_exit_code is not None:
            if isinstance(training_exit_code,bool) or not isinstance(training_exit_code,int) or not 0<=training_exit_code<=255:
                raise ValueError("invalid training exit code")
            event["trainingExitCode"]=training_exit_code
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=target.parent,delete=False) as stream:
            temporary=stream.name
            json.dump(event,stream)
        os.replace(temporary,target)
        return True
    except Exception as error:
        logging.getLogger("training.monitoring").warning("runtime report unavailable (%s); training continues",type(error).__name__)
        return False
    finally:
        if temporary:
            try: Path(temporary).unlink(missing_ok=True)
            except OSError: pass
```

沿用已有 `context=onecode_runtime_context(项目监控根目录)`，不为后端回退新增上报动作。两个后端共用该上下文；仅 OneScience factory 内用 MonitorConfig(output_dir=context["eventRoot"],run_id=context["runId"],attempt_id=context["attemptId"],profile="base",record_every_updates=1,shutdown_timeout_seconds=120) 创建当前配置；其它选项依据通用卡和实际版本选择。不要只等 ONESC_MONITOR_CONFIG：平台注入的是 ONECODE_*，不会自动生成该变量指向的文件。

只有上述特殊场景，初始化后才调用 `publish_onecode_runtime(context,title=实际标题,rank=rank)`。训练体用 try/except/finally 保留原异常；正常训练结束设置 training_exit_code=0，真实训练异常设置非零并重新抛出。finally 中先用通用窄边界关闭监控，特殊场景再用 `publish_onecode_runtime(context,title=实际标题,rank=rank,training_exit_code=实际训练退出码)` 报告结束；即使监控初始化失败，context 仍可上报真实训练结果。监控 verify/writer/关闭失败不能把该训练退出码改成失败。默认受管训练沿用原任务状态和退出码，不为监控增加报告动作；特殊场景的 MONITOR_EVENT_DIR 文本不是替代上报。

当 context 存在时不能自行生成 run/attempt；当 context 不存在时才按明确的独立运行配置执行，不伪造平台绑定。可选 region/jobRef 没有值时省略，不填空字符串。写入失败只记录监控警告。

## 查看和诊断顺序

先只读查询当前记录，区分训练结果、来源绑定、三阶段状态、缓存和查看错误。已有曲线走缓存查看；仅需查看时不先探测远端、不安装依赖、不生成新作业。旧手动绑定和来源编辑入口不再提供；需要修改接入时沿用原授权，不通过重训或手改数据库解决展示错误。

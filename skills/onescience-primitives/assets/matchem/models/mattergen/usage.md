# launch

**训练接口**：从头训练使用 `{onescience_path}/onescience/examples/matchem/mattergen/train.py`，由 Hydra 加载 `conf/default.yaml`，调用 `onescience.models.mattergen.diffusion.run.main`。MP-20 训练读取已准备的 `cache/mp_20/{train,val,test}/`，数据根目录由 `ONESCIENCE_DATASETS_DIR` 指定。

**属性微调**：`{onescience_path}/onescience/examples/matchem/mattergen/finetune.py`。通过 `adapter.model_path` 指定已有基座，`data_module.properties` 要与适配器属性嵌入匹配。

在示例的 `demo/` 目录预览启动参数：

```bash
bash run.sh --config configs/train_8dcu.yaml --dry-run
bash run.sh --config configs/finetune_dft_mag_density_smoke.yaml --dry-run
```

选择相应配置并将 `--dry-run` 换为 `--submit` 提交 Slurm。微调示例只运行一个训练批和一个验证批。输出位于示例目录的 `outputs/`，默认检查点监控 `loss_val`。以下为生成接口。

CrystalGenerator 使用配套的晶体模型权重与采样配置。条件类型由具体模型支持范围决定，GemNetTDenoiser 负责周期图中的内部更新。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.mattergen.generator import CrystalGenerator
from onescience.models.mattergen.denoiser import GemNetTDenoiser

print("onescience.models.mattergen.generator.CrystalGenerator", inspect.signature(CrystalGenerator))
print("onescience.models.mattergen.generator.CrystalGenerator.generate", inspect.signature(CrystalGenerator.generate))
print("onescience.models.mattergen.denoiser.GemNetTDenoiser", inspect.signature(GemNetTDenoiser))
print("onescience.models.mattergen.denoiser.GemNetTDenoiser.forward", inspect.signature(GemNetTDenoiser.forward))
PY
```

# input_schema

模型及采样配置要声明支持的性质条件。周期结构的晶胞、元素和坐标由匹配的晶体表示与采样配置组织。

# runtime_interfaces

CrystalGenerator.generate 接收条件并返回生成结构集合。GemNetTDenoiser 和 adapter 由生成器或模型配置组装。

- `models.mattergen.generator.CrystalGenerator` 的调用边界为 `generate(self, batch_size: int | None=None, num_batches: int | None=None, target_compositions_dict: list[dict[str, float]] | None=None, output_dir: str='outputs')`。`src/onescience/models/mattergen/generator.py:181`
- `models.mattergen.denoiser.GemNetTDenoiser` 的调用边界为 `forward(self, x: ChemGraph, t: torch.Tensor)`。`src/onescience/models/mattergen/denoiser.py:170`

# main_functions

生成器加载检查点和采样设定，去噪模型更新周期图；条件适配器把支持的性质嵌入接入去噪器。

# execution_resources

需要 PyTorch、Hydra/配置依赖、兼容的图与等变扩展和模型权重。采样批量、迭代步和晶胞原子数影响资源。

# operation_limits

权重未配置的条件不能仅通过加入字段获得有效控制。生成结果应独立验证周期最短距离、结构和目标性质。

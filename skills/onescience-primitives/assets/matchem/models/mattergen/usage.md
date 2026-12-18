# launch

**训练入口**：使用已安装包的 `onescience.models.mattergen.diffusion.run.main`。先在目标环境确认模块来源和签名，无需定位源码仓库：

```python
import inspect
from onescience.models.mattergen.diffusion.run import main

print(inspect.getfile(main), inspect.signature(main))
```

已有可信的完整训练配置时，可在调用方执行：

```python
from omegaconf import OmegaConf
from onescience.models.mattergen.diffusion.config import Config
from onescience.models.mattergen.diffusion.run import main

def train(config_path):
    cfg = OmegaConf.merge(OmegaConf.structured(Config), OmegaConf.load(config_path))
    return main(cfg)
```

**生成入口**：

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

**MP-20 无条件训练起始配置**。包内 `Config` 的三个组件默认都是空字典，`checkpoint_path=None`、`auto_resume=False`。下面是显式组合的单设备试跑值，不是包默认值或正式训练配方。将本段 YAML 作为上方 `train(config_path)` 的输入，不依赖源码树。

必填环境变量：`MP20_CACHE` 指向含 `train/`、`val/` 的预处理缓存根目录；`GEMNET_SCALE` 指向匹配版本的 `gemnet-dT.json`。可用 `importlib.resources.files("onescience.models.mattergen.common.gemnet").joinpath("gemnet-dT.json")` 检查安装包是否包含该资源；缺失时需另行提供，不能用模型权重代替。

```yaml
auto_resume: false
checkpoint_path: null
trainer:
  _target_: pytorch_lightning.Trainer
  accelerator: auto
  devices: 1
  max_epochs: 1
  limit_train_batches: 1
  limit_val_batches: 1
  num_sanity_val_steps: 0
  logger: false
data_module:
  _target_: onescience.datapipes.materials.mattergen.datamodule.CrystDataModule
  batch_size: {train: 1, val: 1, test: 1}
  num_workers: {train: 0, val: 0, test: 0}
  train_dataset: &dataset
    _target_: onescience.datapipes.materials.mattergen.dataset.CrystalDataset.from_cache_path
    cache_path: ${oc.env:MP20_CACHE}/train
    properties: []
    transforms:
      - _target_: onescience.datapipes.materials.mattergen.transform.symmetrize_lattice
        _partial_: true
      - _target_: onescience.datapipes.materials.mattergen.transform.set_chemical_system_string
        _partial_: true
    dataset_transforms:
      - _target_: onescience.datapipes.materials.mattergen.dataset_transform.filter_sparse_properties
        _partial_: true
  val_dataset:
    <<: *dataset
    cache_path: ${oc.env:MP20_CACHE}/val
lightning_module:
  _target_: onescience.models.mattergen.diffusion.lightning_module.DiffusionLightningModule
  optimizer_partial:
    _target_: torch.optim.Adam
    _partial_: true
    lr: 0.0001
  diffusion_module:
    _target_: onescience.models.mattergen.diffusion.diffusion_module.DiffusionModule
    loss_fn:
      _target_: onescience.models.mattergen.common.loss.MaterialsLoss
      reduce: sum
      include_pos: true
      include_cell: true
      include_atomic_numbers: true
      d3pm_hybrid_lambda: 0.01
      weights: {cell: 1.0, pos: 0.1, atomic_numbers: 1.0}
    pre_corruption_fn:
      _target_: onescience.modules.embedding.mattergen_property_embeddings.SetEmbeddingType
      p_unconditional: 0.2
      dropout_fields_iid: false
    model:
      _target_: onescience.models.mattergen.denoiser.GemNetTDenoiser
      hidden_dim: 512
      denoise_atom_types: true
      atom_type_diffusion: mask
      property_embeddings_adapt: {}
      property_embeddings: {}
      gemnet:
        _target_: onescience.models.mattergen.common.gemnet.gemnet.GemNetT
        num_targets: 1
        latent_dim: 512
        atom_embedding:
          _target_: onescience.modules.layer.mattergen.embedding_block.AtomEmbedding
          emb_size: 512
          with_mask_type: true
        emb_size_atom: 512
        emb_size_edge: 512
        max_neighbors: 50
        max_cell_images_per_dim: 5
        cutoff: 7.0
        num_blocks: 4
        regress_stress: true
        otf_graph: true
        scale_file: ${oc.env:GEMNET_SCALE}
    corruption:
      _target_: onescience.models.mattergen.diffusion.corruption.multi_corruption.MultiCorruption
      sdes:
        pos:
          _target_: onescience.models.mattergen.common.diffusion.corruption.NumAtomsVarianceAdjustedWrappedVESDE
          wrapping_boundary: 1.0
          sigma_max: 5.0
          limit_info_key: num_atoms
        cell:
          _target_: onescience.models.mattergen.common.diffusion.corruption.LatticeVPSDE.from_vpsde_config
          vpsde_config:
            beta_min: 0.1
            beta_max: 20
            limit_density: 0.05771451654022283
            limit_var_scaling_constant: 0.25
      discrete_corruptions:
        atomic_numbers:
          _target_: onescience.models.mattergen.diffusion.corruption.d3pm_corruption.D3PMCorruption
          offset: 1
          d3pm:
            _target_: onescience.models.mattergen.diffusion.d3pm.d3pm.MaskDiffusion
            dim: 101
            schedule:
              _target_: onescience.models.mattergen.diffusion.d3pm.d3pm.create_discrete_diffusion_schedule
              kind: standard
              num_steps: 1000
```

正式训练前移除两项 `limit_*_batches`，设置轮数、批量与输出目录。更换数据集时重新核对原子数密度 `limit_density`（单位：原子/Å³）；增加条件属性时需同步调整嵌入与 `latent_dim`。

训练需要已完成组合的配置，含 `trainer`、`data_module` 和 `lightning_module` 三个可实例化的配置块（含相应 `_target_`）。数据路径与划分由数据模块指定。空的 `Config()`、仅含覆盖参数的 YAML 或权重目录均不能替代完整训练配置。

模型及采样配置要声明支持的性质条件。周期结构的晶胞、元素和坐标由匹配的晶体表示与采样配置组织。

# runtime_interfaces

`main(config, save_config=True, seed=None)` 调用 Lightning 的 `trainer.fit`，返回 `(trainer, pl_module)`。`checkpoint_path` 指定续训检查点，不能同时开启 `auto_resume`。

属性微调初始化使用 `onescience.utils.mattergen.finetune.init_adapter_lightningmodule_from_pretrained(adapter_cfg, lightning_module_cfg)`。本地基座由 `adapter_cfg.model_path` 指定；初始化不执行训练。

CrystalGenerator.generate 接收条件并返回生成结构集合。GemNetTDenoiser 和 adapter 由生成器或模型配置组装。

- `models.mattergen.generator.CrystalGenerator` 的调用边界为 `generate(self, batch_size: int | None=None, num_batches: int | None=None, target_compositions_dict: list[dict[str, float]] | None=None, output_dir: str='outputs')`。`src/onescience/models/mattergen/generator.py:181`
- `models.mattergen.denoiser.GemNetTDenoiser` 的调用边界为 `forward(self, x: ChemGraph, t: torch.Tensor)`。`src/onescience/models/mattergen/denoiser.py:170`

# main_functions

生成器加载检查点和采样设定，去噪模型更新周期图；条件适配器把支持的性质嵌入接入去噪器。

# execution_resources

训练需 PyTorch Lightning、Hydra、OmegaConf 和所选数据与模型依赖。设备及检查点保存策略由 `trainer` 配置决定。生成和微调另需兼容的预训练权重。

# operation_limits

若安装包缺少上述模块，记录实际版本和导入异常；若缺少配置或数据，明确列出缺项。下载模型权重不会补齐训练实现。

权重未配置的条件不能仅通过加入字段获得有效控制。生成结果应独立验证周期最短距离、结构和目标性质。

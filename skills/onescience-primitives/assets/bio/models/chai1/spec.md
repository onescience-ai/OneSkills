# architecture_overview

Chai-1 包装组合分子结构模型的分阶段导出组件，并用结构候选对象承载输出。

用于审查已生成的结构候选对象，追踪导出组件版本和结果字段。

ModuleWrapper 包装 TorchScript，组件各自提供与裁剪大小对应的前向方法。设备管理位于包装层，候选收集与排序由 StructureCandidates 管理。排序时同一候选维同时索引文件、排序记录及置信度张量，保留产物之间的对应。

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

# architecture_structure

模型包装层组织分阶段导出组件，结果通过 StructureCandidates 表示。

# input_schema

与组件导出版本配套的模型结构表征。

# output_schema

StructureCandidates 表示候选结构及其内部排序信息。

- cif_paths 与 ranking_data 各自按候选排列，构造器检查两者长度与 PAE 的候选维一致。
- pae、pde 形状为 (候选数, token 数, token 数)，plddt 形状为 (候选数, token 数)。msa_coverage_plot_path 是可选产物路径。
- sorted() 按 aggregate_score 降序生成新对象，并同步重排文件路径、排序记录和置信度。见 src/onescience/models/chai1/chai1.py:288。

# shape_transformations

分阶段内部表征最终整理为结构候选对象，候选与排序字段分别解释。

# key_dependencies

相关源码可见外部导入 `einops`、`numpy`、`torch`、`tqdm`。

OneScience 内部导入包括 `onescience.datapipes.chai1`、`onescience.metrics.chai1`、`onescience.models.chai1`、`onescience.utils.chai1`。

# common_modification_points

扩展输出适配时根据候选对象定义解析字段，保留版本和原始候选的对应关系。

按结构候选对象解释结果，复核候选对应的模型版本与排序依据。

# implementation_risks

导出组件与模型发行版本配套。结构候选的排序信号属于模型内部估计。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.models.chai1`。

- `src/onescience/models/chai1/chai1.py`

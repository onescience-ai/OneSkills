# architecture_overview

CorrDiff 将粗网格条件场到细网格预测拆成确定性背景和随机残差。regression 成员使用 RegressionUNet，先把粗场插值到 feature_size，再用卷积块更新特征，最后插值到 output_size。diffusion 成员使用 ResidualDenoiser，它把带噪残差与条件场沿通道轴拼接，并用噪声尺度的 MLP 调节特征。

前向 mode 在 mean、denoise 与 sample 三条路径间分派。mean 适合评估确定性背景。sample 在得到背景后沿噪声调度更新残差，返回背景与残差之和。回归、去噪与采样可分别对照源码入口。

# parameter_scale

构造器控制条件与输出通道、基础宽度和粗细网格尺寸。

- `RegressionUNet` 的构造或函数参数包括 `in_channels=12`、`out_channels=4`、`base_channels=16`、`feature_size=56`、`output_size=448`。`src/onescience/models/corrdiff/corrdiff.py:28`
- `ResidualDenoiser` 的构造或函数参数包括 `condition_channels=16`、`out_channels=4`、`base_channels=16`、`feature_size=56`。`src/onescience/models/corrdiff/corrdiff.py:51`
- `CorrDiff` 的构造或函数参数包括 `in_channels=12`、`out_channels=4`、`base_channels=16`、`feature_size=56`、`output_size=448`、`sigma_data=0.5`。`src/onescience/models/corrdiff/corrdiff.py:79`

# architecture_structure

RegressionUNet 计算细网格均值。ResidualDenoiser 在条件场与噪声约束下修正均值。

- `RegressionUNet` 的构造成员包括 `net`（`nn.Sequential`）。`src/onescience/models/corrdiff/corrdiff.py:28`
- `ResidualDenoiser` 的构造成员包括 `noise_mlp`（`nn.Sequential`）、`input`（`ConvBlock`）、`body`（`nn.Sequential`）。`src/onescience/models/corrdiff/corrdiff.py:51`
- `CorrDiff` 的构造成员包括 `regression`（`RegressionUNet`）、`diffusion`（`ResidualDenoiser`）。`src/onescience/models/corrdiff/corrdiff.py:79`

# input_schema

粗网格条件场 coarse。去噪分支还使用噪声场、条件信息与噪声尺度。

- `RegressionUNet.forward` 的形参包括 `coarse`。`src/onescience/models/corrdiff/corrdiff.py:43`
- `ResidualDenoiser.forward` 的形参包括 `noisy`、`condition`、`c_noise`。`src/onescience/models/corrdiff/corrdiff.py:68`
- `CorrDiff.sample` 的形参包括 `coarse`、`steps`、`sigma_min`、`sigma_max`、`rho`、`solver`。`src/onescience/models/corrdiff/corrdiff.py:115`
- `CorrDiff.forward` 的形参包括 `coarse`、`mode`、`mean`、`noisy`、`sigma`。`src/onescience/models/corrdiff/corrdiff.py:134`

# output_schema

回归分支给出细网格均值，采样分支给出均值加随机残差的细网格成员。

- `RegressionUNet.forward` 的源码返回分支包括 `F.interpolate(x, (self.output_size, self.output_size), mode='bilinear', align_corners=False)`。`src/onescience/models/corrdiff/corrdiff.py:43`
- `ResidualDenoiser.forward` 的源码返回分支包括 `F.interpolate(x, size, mode='bilinear', align_corners=False)`。`src/onescience/models/corrdiff/corrdiff.py:68`
- `CorrDiff.sample` 的源码返回分支包括 `mean + x`。`src/onescience/models/corrdiff/corrdiff.py:115`
- `CorrDiff.forward` 的源码返回分支包括 `self.mean(coarse)`、`self.denoise(noisy, coarse, mean, sigma)`、`self.sample(coarse, **sample_options)`。`src/onescience/models/corrdiff/corrdiff.py:134`

# shape_transformations

粗分辨率条件经回归分支恢复细分辨率。扩散分支生成与该均值网格对齐的残差。

- `RegressionUNet.forward` 中 `x` 取 `F.interpolate(coarse, (self.feature_size, self.feature_size), mode='bilinear', align_corners=False)`，返回 `F.interpolate(x, (self.output_size, self.output_size), mode='bilinear', align_corners=False)`。`src/onescience/models/corrdiff/corrdiff.py:43`
- `ResidualDenoiser.forward` 中 `x` 取 `torch.cat((noisy, condition), dim=1)`，`x` 取 `F.interpolate(x, (self.feature_size, self.feature_size), mode='bilinear', align_corners=False)`，返回 `F.interpolate(x, size, mode='bilinear', align_corners=False)`。`src/onescience/models/corrdiff/corrdiff.py:68`
- `CorrDiff.sample` 中 `sigma` 取 `current.expand(coarse.shape[0])`，`next_sigma` 取 `following.expand(coarse.shape[0])`。`src/onescience/models/corrdiff/corrdiff.py:115`

# key_dependencies

相关源码可见外部导入 `torch`。

# common_modification_points

更改输出变量时同时校对回归 out_channels 与条件拼接宽度。更改细网格分辨率时检查均值和残差的共同坐标。

- `RegressionUNet.forward` 调用的对象成员包括 `net`。`src/onescience/models/corrdiff/corrdiff.py:43`
- `ResidualDenoiser.forward` 调用的对象成员包括 `input`、`noise_mlp`、`body`。`src/onescience/models/corrdiff/corrdiff.py:68`
- `CorrDiff.sample` 调用的对象成员包括 `mean`、`karras_schedule`、`denoise`。`src/onescience/models/corrdiff/corrdiff.py:115`

# implementation_risks

条件场与目标细网格的通道和空间范围须一致。验证回归误差和多成员离散度时分别记录采样设定。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.corrdiff`。

- `src/onescience/models/corrdiff/corrdiff.py`

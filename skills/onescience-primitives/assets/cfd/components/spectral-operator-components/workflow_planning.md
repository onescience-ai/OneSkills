# description

频谱卷积、因式分解 Fourier、小波核及群谱算子。

# when_to_use

规则场使用 Fourier 类算子，小波层或群谱层需要对应的尺度和对称表示。

# inputs

规则网格特征和截断模态；群谱、小波分支另用自己的表示组织。

`MultiWaveletTransform1D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`

# outputs

在频域或小波域混合后恢复的特征。

`MultiWaveletTransform1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 选择与边界相符的变换，在已知频率基准上检查模态截断和逆变换形状。
3. 用低频单模态输入核对保留频带，再用不同空间轴长度检验截断后的逆变换尺寸。

# constraints

核对维度、实数频谱组织、保留模态数和边界条件。

# next_phase_recommendation

频带参数跟随具体实现的轴顺序。训练网格分辨率变化时需要核对模态范围和坐标尺度。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`MultiWaveletTransform1D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`

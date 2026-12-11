# pyhealth 的 AI4S 训练接口

## 范围与接口

按患者及预测时点定义训练样本，先划分原始患者，再在训练数据拟合 processor/词表/关联图。保存任务、编码、时间窗口、缓存身份和 Trainer checkpoint，检查删失和标签可获得性。

## 训练交接

交接患者/就诊标识、任务及预测时点、训练集拟合的 processor/词表、缓存版本和模型配置。运行前核对特征在预测时点可获得，评估按独立患者进行；checkpoint 的恢复范围以目标 Trainer 实现为准。

## 来源与状态

从 [Scientific Agent Skills 的 pyhealth](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/pyhealth/SKILL.md) 提炼训练相关知识。仅提炼知识，未附执行资产；实际接口与目标环境兼容性仍需验证。

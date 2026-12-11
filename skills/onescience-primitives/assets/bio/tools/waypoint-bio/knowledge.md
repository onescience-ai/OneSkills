# waypoint-bio 的 AI4S 训练接口

## 范围与接口

微生物组训练保存 taxonomy/词表、丰度输入、checkpoint 和数据转换来源，使用当前 waypoint CLI 的预训练、微调及 Compass 原生入口。基准、样本和模型版本必须一致，不能把嵌入推理当微调完成。

## 训练交接

交接实际 CLI/版本、taxonomy/词表、丰度布局、划分、任务配置和权重来源。原生预训练、微调与 Compass 入口分别核验，保存训练输出与独立样本评估证据，不把推理产物当作参数更新证据。

## 来源与状态

从 [Scientific Agent Skills 的 waypoint-bio](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/waypoint-bio/SKILL.md) 提炼训练相关知识。仅提炼知识，未附执行资产；实际接口与目标环境兼容性仍需验证。

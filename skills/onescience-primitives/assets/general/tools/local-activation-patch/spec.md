# Local activation patch tool

显式激活研究工具，使用范围、输入和限制见 [knowledge.md](knowledge.md)。两个脚本应按原相对路径一起物化；文件入口通过显式 --runtime-scripts 引用当前安装的 Runtime 支持库。本工具不注册 skill、不自主调度、不训练模型。

# execution_assets

```yaml
execution_assets:
  - path: scripts/local_activation_patch.py
    kind: python_cli
    media_type: text/x-python
    sha256: 8ebc349b46c38e10e05dca9cdf9a283ca672f68c701b04c35643345de3ba963a
  - path: scripts/run_step.py
    kind: python_cli
    media_type: text/x-python
    sha256: 57d09291a4d0fc5f62a9f8dcbdf38eddd1168c96657f766f4706dcff7a537f04
```

# Ch03 最小循环与契约回放

从仓库根目录运行以下命令。每行输出一项案例的终态、事件顺序和本地草稿写入计数。

```sh
uv run --python 3.12 --frozen --extra test python examples/ch03/minimal_loop.py
```

`agent_contracts.json` 描述 [附录 C](../../docs/zh/appendix_c_schemas.md) 的 `SCH-CORE-01` 六类对象在本地样例所需的最小字段。两种输入适配分别接收结构化候选和序列化候选，并比较规范化后的完整事件序列。冻结输入和期望结果见 `replay_cases.json`，编号对应[表 3.10](../../docs/zh/part1/ch03_agent_architecture.md#tab-3-10)。

C03-07 保留尚未查明的写入结果。草稿写入计数只统计样例中已知创建的草稿。C03-10 在策略允许后、写操作派发前注入取消，预期不产生新的草稿。两个适配器使用固定响应，运行无需 API，实际模型端点的替换实验须单独登记。代码与夹具适用仓库 MIT 许可。

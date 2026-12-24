---
name: onnx
description: Use when inspecting, parsing, or reasoning about .onnx model files — input/output shapes and dtypes, opset version, operator mix, parameter count, graph structure, dynamic dimensions, subgraphs, external weights, or model validation.
---

# ONNX — 模型结构解析

把 .onnx 翻译成文本再回答；结论落到张量名、节点号或实际数值上。

## 工具

本目录的 `onnx_describe.py` 输出四段：模型元信息 / 模型输入输出 / 权重（initializer）/ 计算图节点（拓扑序 + 属性）。

先确认 python 能 `import onnx`：

```bash
python3 -c "import onnx" || ls <project>/.venv/bin/python 2>/dev/null
```

找不到再 `pip install onnx`。

## 流程

1. 结果重定向到文件，不直接刷屏：

   ```bash
   python3 onnx_describe.py model.onnx > /tmp/opencode/model_structure.txt
   ```

2. 首行出现 `[警告] 形状推断失败` → 中间张量 shape 可能缺失，结论里注明。
3. 按问题取段（`rg` / `sed -n` / `head`），不整份读。
4. 脚本没覆盖的用下面配方。
5. 回答里引用张量名 / `#编号` / 数值，不复述整张节点表。

## 输出速查

| 区段 | 给什么 |
|---|---|
| 模型元信息 | IR version、Opset（`domain:version`）、Producer |
| 模型输入 / 输出 | 名字、dtype、shape；`dim_param` 或 `?` = 动态维 |
| 权重/常量 | initializer 个数、总参数量、**仅前 15 个** shape |
| 计算图节点 | `#序号 op_type in=[...] -> out=[...] [属性]`，拓扑序 |

## 配方（脚本没覆盖的）

以下都先 `import onnx, collections`，`m = onnx.load("<model.onnx>")`，`g = m.graph`。

算子直方图：

```python
collections.Counter(n.op_type for n in g.node).most_common()
```

全部 initializer（含 dtype，不受前 15 个限制）：

```python
for i in g.initializer:
    print(i.name, onnx.TensorProto.DataType.Name(i.data_type), list(i.dims))
```

按张量名找 producer / consumer：

```python
t = "<tensor>"
for k, n in enumerate(g.node):
    if t in n.output: print("producer", k, n.op_type)
    if t in n.input:  print("consumer", k, n.op_type)
```

动态维 / 符号维：

```python
for v in list(g.input) + list(g.output):
    print(v.name, [d.dim_param or d.dim_value for d in v.type.tensor_type.shape.dim])
```

子图（If / Loop / Scan 的节点不在 `g.node` 里）：

```python
for n in g.node:
    for a in n.attribute:
        if a.type == onnx.AttributeProto.GRAPH:
            print(n.op_type, a.name, collections.Counter(x.op_type for x in a.g.node))
```

只看图结构、不加载权重（大模型快很多）：

```python
m = onnx.load("<model.onnx>", load_external_data=False)
```

校验模型：`onnx.checker.check_model("<model.onnx>")`；带外部权重时先 load 成对象再传。

## 常见坑

- 脚本只打印前 15 个 initializer，且不打 dtype、不递归子图。
- 节点输入里的空字符串 `''` 表示可选输入缺席。
- 节点输入可能来自 initializer 或模型输入，不一定有上游节点。
- 参数量按 initializer 元素和算；`Constant` / `ConstantOfShape` 里的常量不算。
- `shape_inference` 对自定义算子、动态控制流可能失败或补不全。
- 几千个节点时输出几百 KB，只读相关段。

## 不要做

- 不要 `print(model)` 或直接 dump 原始 protobuf。
- 不要凭 op_type 或节点名猜结构；每条结论有实际输出支撑。
- 不要把整份节点表贴给用户，只给结论和相关行。

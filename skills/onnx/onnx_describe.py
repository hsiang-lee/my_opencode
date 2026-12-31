#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 .onnx 二进制模型“翻译”成 AI/人 都能读的文本结构说明。
用法: python onnx_describe.py your_model.onnx  > model_structure.txt
然后把 model_structure.txt 交给 AI 分析即可。
"""
import os
import sys
import onnx
from onnx import shape_inference


def fmt_value_info(vi):
    """格式化输入/输出/中间张量的名字与形状"""
    name = vi.name
    elem = onnx.TensorProto.DataType.Name(vi.type.tensor_type.elem_type)
    dims = []
    for d in vi.type.tensor_type.shape.dim:
        if d.HasField("dim_value"):
            dims.append(str(d.dim_value))
        elif d.HasField("dim_param"):
            dims.append(d.dim_param)
        else:
            dims.append("?")
    return f"{name}  dtype={elem}  shape=[{', '.join(dims)}]"


def main(path):
    model = onnx.load(path)
    # 做一次形状推断，把中间张量的 shape 补全（很多模型不存中间shape）
    try:
        model = shape_inference.infer_shapes(model)
    except Exception as e:
        print(f"[警告] 形状推断失败，中间张量shape可能缺失: {e}\n")

    g = model.graph

    print("=" * 70)
    print("模型元信息")
    print("=" * 70)
    print(f"IR version : {model.ir_version}")
    opset_str = ", ".join(f"{o.domain or 'ai.onnx'}:{o.version}" for o in model.opset_import)
    print(f"Opset      : {opset_str}")
    print(f"Producer   : {model.producer_name} {model.producer_version}")

    print("\n" + "=" * 70)
    print(f"模型输入 ({len(g.input)} 个)")
    print("=" * 70)
    for vi in g.input:
        print("  " + fmt_value_info(vi))

    print("\n" + "=" * 70)
    print(f"模型输出 ({len(g.output)} 个)")
    print("=" * 70)
    for vi in g.output:
        print("  " + fmt_value_info(vi))

    # 统计权重
    init_map = {init.name: init for init in g.initializer}
    total_params = 0
    for init in g.initializer:
        n = 1
        for d in init.dims:
            n *= d
        total_params += n
    print("\n" + "=" * 70)
    print(f"权重/常量 (initializer) {len(g.initializer)} 个, 约 {total_params/1e6:.2f}M 参数")
    print("=" * 70)
    for name, init in list(init_map.items())[:15]:
        print(f"  {name}  shape={list(init.dims)}")
    if len(init_map) > 15:
        print(f"  ... 其余 {len(init_map)-15} 个略")

    print("\n" + "=" * 70)
    print(f"计算图节点 ({len(g.node)} 个, 按拓扑顺序)")
    print("=" * 70)
    for i, node in enumerate(g.node):
        # 把属性也打印出来（卷积核、步长等超参都在这里）
        attrs = []
        for a in node.attribute:
            if a.type == onnx.AttributeProto.INTS:
                attrs.append(f"{a.name}={list(a.ints)}")
            elif a.type == onnx.AttributeProto.INT:
                attrs.append(f"{a.name}={a.i}")
            elif a.type == onnx.AttributeProto.FLOAT:
                attrs.append(f"{a.name}={a.f}")
            elif a.type == onnx.AttributeProto.STRING:
                attrs.append(f"{a.name}={a.s}")
            else:
                attrs.append(f"{a.name}=<{onnx.AttributeProto.AttributeType.Name(a.type)}>")
        attr_str = ("   [" + ", ".join(attrs) + "]") if attrs else ""
        print(f"  #{i:03d} {node.op_type:16s} in={list(node.input)} -> out={list(node.output)}{attr_str}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python onnx_describe.py your_model.onnx")
        sys.exit(1)
    path = sys.argv[1]
    if not os.path.isfile(path):
        print(f"错误: 文件不存在: {path}")
        sys.exit(1)
    main(path)

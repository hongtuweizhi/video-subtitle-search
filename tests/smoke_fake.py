# -*- coding: utf-8 -*-
"""smoke_fake.py — 生成合成字幕缓存，验证 search_subs.py 全链路（非真实视频数据）。"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent / ".video-subs"
vid = "BVTEST00001"
d = root / vid
d.mkdir(parents=True, exist_ok=True)

cues = [
    (0.0, 4.0, "大家好，今天我们来讲神经网络的基础。"),
    (4.0, 8.0, "首先来看一下损失函数和梯度下降。"),
    (8.0, 13.0, "训练时学习率是最重要的超参数，学习率太大会震荡，太小会收敛慢。"),
    (13.0, 18.0, "我们可以用 warmup 预热，先小学习率再慢慢升上去。"),
    (18.0, 24.0, "优化器方面，Adam 结合了动量和自适应学习率，通常是最稳妥的选择。"),
    (24.0, 30.0, "当然 SGD 加动量在视觉任务上泛化有时更好。"),
    (30.0, 36.0, "最后总结：调参先调学习率，再调 batch size。"),
]

(d / "meta.json").write_text(json.dumps({
    "id": vid, "title": "【测试】神经网络调参入门(合成数据)",
    "uploader": "smoke_test", "duration": 36.0, "lang": "zh-Hans",
    "webpage_url": "https://www.bilibili.com/video/" + vid,
    "source_query": "synthetic", "fetched_at": "smoke-test",
    "n_cues": len(cues),
}, ensure_ascii=False, indent=1), encoding="utf-8")

with (d / "subs.jsonl").open("w", encoding="utf-8") as f:
    for a, b, t in cues:
        f.write(json.dumps({"start": a, "end": b, "text": t}, ensure_ascii=False) + "\n")

print("合成缓存已生成:", d)

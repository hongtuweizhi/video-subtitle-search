# Localizing Moments in Video with Natural Language（论文档案）

- **arXiv**: https://arxiv.org/abs/1708.01641（ICCV 2017）
- **作者**: Lisa Anne Hendricks, Oliver Wang, Eli Shechtman, Josef Sivic, Trevor Darrell, Bryan Russell
- **引用**: ~1647（时刻检索任务的开山之作）
- **数据集**: DiDeMo（http://people.eecs.berkeley.edu/~lisaanne/didemo.html）

## 主要思考

1. **任务起源**：首次系统提出"用自然语言描述在**未剪辑**视频中定位特定时间段（moment）"。此前整视频检索（text-to-video）只能回答"视频里有什么"，不能回答"**什么时候**发生"——这个动机陈述至今仍是字幕/时刻检索的立项理由。
2. **DiDeMo 数据集**：因为已有视频数据集没有"局部片段↔指代描述"配对，作者收集了 10K+ 未剪辑个人视频（Flickr 视频，多样视觉场景），每个视频配局部化片段和对应文本描述。
3. **MCN 模型**：Moment Context Network——在时间维上整合局部（候选片段）与全局（整视频）视觉特征来定位语言查询，优于多个基线。

## 总结

**一句话**：2017 年的源头论文——"整视频检索答不了'何时'"由此成为时刻检索的标准动机。
**对我们的启发**：①写立项文档时这是第一引用：**用户问"这段内容在哪"时，只有时刻级检索能回答**；②"局部+全局"结合的思想映射到我们：全局=整视频字幕全文（回答是什么），局部=时间戳命中片段（回答何时、在哪）；③DiDeMo 是自然视频（非剧集），说明该任务不限于影视，同样适用于教程/讲座/评测视频。

# Beyond Caption-Based Queries for Video Moment Retrieval（论文档案）

- **arXiv**: https://arxiv.org/abs/2603.02363（CVPR 2026）
- **作者**: David Pujol-Perich, Albert Clapés, Dima Damen, Sergio Escalera, Michael Wray
- **基准**: 基于 HD-EPIC、YouCook2、ActivityNet-Captions 改造的三个新基准
- **代码/模型/数据**: 项目主页公开

## 主要思考

1. **直指真实搜索场景的落差**：现有 VMR 模型（尤其 DETR 架构）在"**caption 式查询**"（完整、规范、描述性的句子）上训练，但用户真实输入是"**搜索式查询**"（短、欠约束、口语化）——测试时性能显著退化。
2. **两个泛化缺口**：①**语言缺口（language gap）**：搜索查询的 linguistic under-specification（信息不足、指代含糊）；②**多时刻缺口（multi-moment gap）**：真实搜索常常一个查询对应**多个**时刻，而训练数据都是单时刻对齐。
3. **病理诊断**："active decoder-query collapse"——DETR 解码器中活跃查询塌缩是处理多时刻实例失败的主因。修复方式是增加活跃解码器查询数量。
4. **修复收益**：搜索查询 mAP 提升最高 14.82%，多时刻搜索查询最高 21.83%。

## 总结

**一句话**：CVPR 2026 的新发现——学术模型在"真实搜索词"面前会崩，因为真实查询短、模糊、多实例。
**对我们的启发**：①**用户搜的是"神经网络 学习率"这种碎片词，不是完整描述句**——我们的关键词匹配天然适配碎片词（比端到端 VMR 更抗语言缺口），这是关键词路线对学术模型的实际优势；②**必须支持多命中输出**（一个查询命中 N 处都返回，按分数排序，不截断成单答案）；③SKILL.md 指导 agent：用户查询含糊时先搜宽再让 LLM 收窄（先 OR 后 AND）。

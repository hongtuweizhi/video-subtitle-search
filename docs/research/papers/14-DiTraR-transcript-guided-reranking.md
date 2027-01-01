# DiTraR: Diverse Scorers and Transcript-Guided Re-ranking for Video Corpus Moment Retrieval（论文档案）

- **arXiv**: https://arxiv.org/abs/2611.27931（2026-11-20 提交，最新）
- **作者**: Mohammad Alijanpour Shalmani, Alale Rezvani Boroujeni, Ali Amini
- **领域**: cs.CV / cs.IR（视频库时刻检索）

## 主要思考

1. **任务定义**：Video Corpus Moment Retrieval——"在一个大的带字幕未剪辑视频集合中，找到自然语言查询所描述的视频与时间区间"。与 TVR 同脉，强调 corpus 级（多视频）。
2. **核心发现（对我们最有价值）**：强语料级打分器的 top 排名错误**主要来自"选错了视频"，而不是"边界不准"**；且仅重新加权打分器已有的证据无法修复——**检索瓶颈在视频选择层，不在区间定位层**。
3. **三个组件**：①witness-interval scorer：把查询分解为探针，对每个候选区间精确打分；②multi-scorer energy ensemble：独立训练的多个打分器的能量平均后做一次穷举搜索；③**transcript verifier：冻结的语言模型读取排名最高视频的带时间戳对话，对时刻重排序（不改变边界）**。
4. **互补增益**：ensemble 提升"视觉内容"类查询，verifier 提升"对话内容"类查询，两者增益基本可叠加。TVR 验证集 R@1：IoU@0.5 达 24.36，IoU@0.7 达 13.55。
5. **工程纪律**：所有超参在开发集冻结、仅一次评估——防测试集过拟合。

## 总结

**一句话**：2026 年最新工作，证明"冻结 LLM 读带时间戳转录稿做重排序"是视频检索的有效组件——正是我们 agent 工作流的学术印证。
**对我们的启发**：①**transcript verifier ≈ 我们 skill 的天然工作流**：脚本做关键词粗筛，agent（LLM）精读带时间戳的命中片段做重排/验证/总结——零训练实现 DiTraR 的 verifier 思想；②"错在选视频不在定边界"启示我们：标题/元数据与首条命中共同决定候选视频排序；③SKILL.md 可写明：命中多条时先给 LLM 全部片段再综合，不要只看第一条。

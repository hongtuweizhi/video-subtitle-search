# TVR: A Large-Scale Dataset for Video-Subtitle Moment Retrieval（论文档案）

- **arXiv**: https://arxiv.org/abs/2001.09099（ECCV 2020）
- **作者**: Jie Lei, Licheng Yu, Tamara L. Berg, Mohit Bansal（UNC Chapel Hill）
- **引用**: ~482
- **代码**: https://github.com/jayleicn/TVRetrieval
- **官网**: http://tvr.cs.unc.edu

## 主要思考

1. **任务定义的奠基之作**：提出 **Video-Subtitle Moment Retrieval**——给定自然语言查询，在**带字幕的大量未剪辑视频**里同时定位"哪个视频 + 哪个时间段"。这是"用字幕搜索视频内容"的学术正名。
2. **关键洞察——查询类型三分**：每条查询标注为 `video-only`（如"霍华德把盘子放到咖啡桌上"——只有画面能答）、`subtitle-only`（如"两人谈论谋杀时间线"——只有对话能答）、`video+subtitle`（混合）。**统计上相当一部分问题只有字幕文本才能回答**——这就是我们字幕搜索路线的学术依据。
3. **数据规模**：109K 条人工标注"查询↔紧凑时间窗"对，覆盖 6 部美剧 21.8K 视频，平均时刻长 9.1 秒。数据质量靠资格测试+标注后验证双保险。
4. **XML 模型**：Cross-modal Moment Localization 网络——浅层做视频级快速检索（粗筛），深层做时刻级精确定位，用 Convolutional Start-End detector（ConvSE）一次前向直接回归起止。"先粗筛后精定位"的层次化思想。
5. **附带 TVC**：另收集 262K 条字幕描述构成视频描述数据集。

## 总结

**一句话**："字幕文本→视频时刻"检索任务的奠基数据集与模型，证明字幕是视频检索不可替代的锚点。
**对我们的启发**：①立项引用首选——它证明**大量查询只有字幕文本能回答**（sub-only 查询类）；②"先视频级粗筛、再时刻级精定位"映射到我们：先标题/元数据粗筛视频，再字幕关键词精定位时间戳；③查询类型三分提醒我们：**纯视觉问题字幕答不了**，SKILL.md 里要如实告知用户"这个内容可能只在画面里"。**空白（机会）**：TVR 需要训练专用模型，我们用"现成AI字幕 + LLM"零训练达到可用检索。

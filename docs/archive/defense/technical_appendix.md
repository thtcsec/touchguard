# WP4B · 技术附录

主张 ID 对应[证据索引](evidence_index.md)，其中列明文件、JSON/CSV 定位、执行提交和验证记录。这里汇总备答数据。P01–P07 仍是拟用编号。

## 样本单位

| 研究或验证 | 单位和分母 | 证据 |
|---|---|---|
| 历史目录留出识别 | 332 段接触，24 个 RCT catalog | TG-02、TG-04 |
| 几何消融 | 1,485 段开发接触，97 个目录 | TG-07 |
| 机械消融 | 1,351 段匹配的开发接触，97 个目录 | TG-08 |
| 历史 Sparsh 复采测试与筛选 | 147 对历史测试记录；另有 159 对验证记录用于筛选 | TG-09、TG-10 |
| Competitive integration | 771 帧、48 次接触、24 个开发目录 | TG-11 |
| 机械集成验证 | 44 次合格接触中的 704 张图像校验，24 个合格目录 | TG-11 |
| VidTouch pilot | 7 个留出 Fabric ID，每个一个评分视频 | TG-12 |

帧、接触、接触对和 Fabric ID 分属不同计数单位。模型指标与软件验证计数分开陈述。

## 附录专用结果

| 主张 | 结果与限制 |
|---|---|
| TG-03 | 较早序列划分：51.66%，362 接触，catalog 可跨分组。目录留出 CPU frame-mean：33.43%，95% 目录聚类区间 25.60–41.99%。多数类：37.65%，与后者使用相同 332 段接触。 |
| TG-06 | 固定成本规则接受 73/332，覆盖率 21.99%，接受样本错误率 35.62%。验证选择规则接受 109/332，覆盖率 32.83%，风险 45.87%。覆盖率不同。相对全部暂缓的效用增益区间均跨零。 |
| TG-11 | 两个真实数据集成检查验证软件链路、数据关联及重现性。分母如上，不汇总为识别样本数。 |
| TG-12 | VidTouch 指标文件为 DESCRIPTIVE PILOT，研究报告评估为 UNDERPOWERED。两分类 3/7，等于训练多数类的点准确率。Fabric 分层区间 14.29–57.14%。预训练重叠仍未排除。 |

## 协议与复核

- **分类和校准。** 冻结 RCT 目录清单，训练拟合与验证选择分离。温度在验证拟合。macro-F1 按类别等权。主张 TG-04 采用最终研究配对区间 **−8.616 到 +18.438 个百分点**。用历史重复和保存行复算记录佐证；WP4B 没有重跑。 [最终协议](../../final_research_protocol.md) · [复现记录](../../../reports/final-research/verification.json)
- **分组消融。** 几何对比表现增量使用 1,000 次目录聚类抽样。机械比较使用 2,000 次配对目录组重采样，实用门槛为 +3 个 macro-F1 点。新旧力特征比较仍使用同一匹配队列。机械传感器 1 排除 128/496；Small Items 只有两个开发目录，Sparsh 的三种主比较变体在其 28 段合格接触上 recall 为零。 [几何重复记录](../../../reports/competitive-upgrade/failure/verification.json) · [机械结果](../../../reports/mechanical-ablation/results.md) · [机械复现记录](../../../reports/mechanical-ablation/reproduction.json)
- **历史复采。** 同传感器的不同位置形成已记录对，按目录估计不确定性。成本 0.05 是归一化假设。融合可能救回和损害。模型筛选标签和单个接触预测分开。 [回放协议](../../competitive_upgrade_protocol.md#integration-and-offline-replay) · [账本](../../../reports/competitive-upgrade/history/utility.json)
- **软件操作。** WP3 本机检查了真实 CPU 推理、记录回放和断开服务后的 file HTML fallback。附录不将软件功能结果解释为科学效度。物理部署未评估，答辩设备复验留给 WP5。 [WP3 运行记录](demo_verification_wp3.md)

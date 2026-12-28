# TouchGuard

[12 月 19 日答辩材料](docs/defense/Final-19Dec.md) · [答辩幻灯片](docs/defense/TouchGuard-Final-Defense.pptx) · [英文讲稿](docs/defense/Final-Notes-EN.md) · [英文问答](docs/defense/Final-QA-EN.md)

**离线触觉决策支持：预测、弃权，或建议复采。**

TouchGuard 是面向公开 [RCT](https://faerber-lab.github.io/RCT/) 视觉触觉数据集的研究型软件包。它在**已录制**的接触上，帮助判断材料类别预测是否可用、何时应弃权，以及何时值得请求另一次接触——不是现场机器人控制。

[English](README.md)

## 问题是什么

视觉触觉传感器能记录丰富的接触图像，但单次接触常常存在歧义。在样品初筛等场景中，一次错误却自信的标签，可能比明确的“不确定——再试一次”更糟。

TouchGuard 研究一套可审计的决策流程：

| 决策 | 含义 |
|---|---|
| **预测（Predict）** | 质量与置信度检查通过时，返回材料类别预测。 |
| **弃权（Abstain）** | 接触不可用或模型低于冻结阈值时，不给出标签。 |
| **复采（Reacquire）** | 当前证据不足时，建议另一次接触（主要依据录制接触对研究）。 |

## 为什么难

- 不同材料的接触在表征空间中可能高度重叠。
- 若不做严格划分，catalog / 标本泄漏会抬高准确率。
- 弃权与复采改变覆盖率与成本；更高的准确率数字本身不等于可靠性证明。
- 现场演示、已保存的研究预测与离线回放容易混淆，必须分开标注。

## 系统如何工作

```text
已录制的 RCT 接触帧
            │
            ├─► CPU 路径（演示默认）：frame_mean 特征 + 冻结门控
            ├─► Sparsh 路径（研究）：冻结 encoder probe + 已保存证据
            └─► 回放工具：录制接触对 / 预算策略筛选
            │
            ▼
     预测 / 弃权 / 复采
            │
            ▼
   本地演示 UI（127.0.0.1）+ 报告
```

| 层级 | 作用 |
|---|---|
| `src/touchguard/` | CLI、推理、研究脚本、本地演示服务 |
| `reports/` | 锁定指标、概率与精简汇总 |
| `docs/` | 协议、结果与宣称边界 |
| `data/`（本地） | RCT 压缩包 / 解压数据与检查点（**不在** Git 中） |

实体机器人部署**尚未评估**。工业样品初筛与人工复核仅作为**拟议应用场景**。

## 研究实际证明了什么

在先前已检查的 **catalog-blocked（目录阻断）** RCT holdout（**332** 个接触，**24** 个 hold-out catalog）上：

| 结果 | 数值 |
|---|---|
| 冻结 **Sparsh** logistic probe | 准确率 **42.47%**（141/332），macro-F1 **0.3556** |
| 匹配多数类基线 | **37.65%** |
| 相对多数类的配对 catalog-bootstrap 95% 区间 | **−8.616 ~ +18.438** 个百分点（**跨零**） |

**解读：** 这是测得的研究结果，**不能**据此宣称优于匹配多数类。

其他锁定结论（细节见链接文档）：

- 温度缩放改善了 NLL/ECE，但未改善最大概率错误排序。
- 几何辅助失败检测：**NO_GO**。共行程机械融合：**NO_GO**。
- 回顾性 Sparsh 复采回放：救援 **7**、伤害 **5**（仅录制对）。
- 效用策略验证：各预算上限均为 **NO_CANDIDATE**（表示无一策略通过筛选——不是“复采永远无用”）。
- 现场 CPU 演示默认使用 **`frame_mean`**，不是 Sparsh。已保存的 Sparsh 输出必须标注为研究证据。

主要证据：[`docs/final_research_results.md`](docs/final_research_results.md) · [`reports/final-research/metrics.json`](reports/final-research/metrics.json) · [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md)

## 演示与快速开始

建议 Python 3.11+（记录运行使用 3.11）。Windows PowerShell 示例：

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m touchguard serve-demo
```

打开 http://127.0.0.1:8501/（检查器）与 http://127.0.0.1:8501/replay（离线回放）。

本地 UI 绑定 `127.0.0.1`，不调用云 API。完整类别推理需要所有者本地的 RCT 解压数据与冻结 CPU 检查点（已被 gitignore）。缺少这些资源时，仍可对合成测试夹具运行软件测试。

**演示中的证据标签**

| 标签 | 含义 |
|---|---|
| LIVE CPU INFERENCE ON RECORDED DATA | 对已录制帧做 CPU `frame_mean` 现场推理 |
| SAVED SPARSH RESEARCH EVIDENCE | 已保存的 Sparsh 研究预测 |
| OFFLINE RECORDED REPLAY | 来自指定模型 ledger 的历史结果 |

本仓库未附带经验证的 UI 截图；请运行本地演示查看界面。

## 局限与非宣称

- 不是已部署产品、产线系统或安全认证。
- 不是机构或企业的官方产品发布。
- 不宣称 Sparsh 在锁定 holdout 上优于多数类。
- 不把 CPU 演示数字当作 Sparsh 研究结果。
- 未评估机器人上的前瞻实体复采。
- 软件测试检验实现行为，不是科学有效性结果。
- 原始 RCT 帧（约 9.23 GB 压缩包）与模型检查点**不会**通过 Git 再分发。

## 深入阅读

| 主题 | 文档 |
|---|---|
| 最终研究叙述 | [`docs/final_research_results.md`](docs/final_research_results.md) |
| 所有者审定宣称 | [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md) |
| 竞争升级 / 几何 / VidTouch | [`docs/competitive_upgrade_report.md`](docs/competitive_upgrade_report.md) |
| 复现命令 | [`docs/competitive_upgrade_reproduce.md`](docs/competitive_upgrade_reproduce.md) · [`docs/final_research_results.md`](docs/final_research_results.md#reproduction) |
| 演示数据溯源 | [`docs/defense/demo_data_provenance.md`](docs/defense/demo_data_provenance.md) |
| 数据审计 | [`docs/data_audit.md`](docs/data_audit.md) |
| 历史基线（早期划分 / demo） | [`docs/category_feasibility_report.md`](docs/category_feasibility_report.md) · [`docs/feasibility_report.md`](docs/feasibility_report.md) |

## 数据、署名、许可与引用

**数据与上游项目**

- RCT 项目页：https://faerber-lab.github.io/RCT/
- RCT 代码：https://github.com/faerber-lab/RCT（**Apache-2.0**）
- RCT 论文：https://arxiv.org/abs/2606.31694
- 数据集：Figshare `rct_dataset.zip`（id `65037834`），约 **9.23 GB**，MD5 `96ea9966d9e203fd8f1acbbf029985f6`，**CC BY 4.0**
- Sparsh encoder / 权重：上游 **CC BY-NC 4.0**（本地使用；本仓库不附带）

TouchGuard 不重新分发 RCT 帧或 Sparsh 检查点。

**软件许可**

本仓库目前**没有** TouchGuard 软件许可证文件。上游许可仅适用于其自身产物。公开开源发布前，建议为 TouchGuard 原创代码明确许可证（见 `docs/maintenance/wp12_public_readiness_audit.md`）。

**引用**

引用 RCT 时请遵循原作者推荐方式。引用 TouchGuard 结果时，请写明划分协议、模型（CPU `frame_mean` 与 Sparsh）、样本量与不确定性区间，且不要把历史基线与上述 catalog-blocked Sparsh 数字混用。

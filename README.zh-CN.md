# TouchGuard

**再接触一次，值得吗？** TouchGuard 利用触觉图像识别材料，逐对统计第二次接触纠正了多少错误，又引入了多少新错误。

[English](README.md)

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="RCT recorded contacts" src="https://img.shields.io/badge/RCT-recorded_contacts-12695B">
  <a href="https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition"><img alt="Competition snapshot v1.0.0" src="https://img.shields.io/badge/competition-v1.0.0-263E4A"></a>
</p>

## TouchGuard Studio v2.0.0

[下载 Studio](https://github.com/thtcsec/touchguard/releases/download/v2.0.0/TouchGuard-Studio-v2.0.0.zip) · [使用说明与本地 API](STUDIO.md)

Windows 用户安装 Python 3.11 后，解压并双击 **Start-TouchGuard.cmd**。首次运行将安装 NumPy 和 Pillow。可查看示例，或导入同一次按压的 1–48 张 DIGIT 触觉图像。界面显示决策、图像质量和类别得分，可关联第二次接触并分别导出 HTML 或 JSON 报告。

![TouchGuard Studio 决策与类别得分](docs/studio.png)

在 362 次 RCT 测试接触中，CPU 模型识别正确 187 次。在接受的 321 次中，172 次正确，149 次错误。得分未经校准。普通照片与未见材料不在验证范围内。

## v2.0.0-alpha.1 · 历史研究预览版

在 159 对接触记录中，采用双窗口均值的 RBF 分类器通过第二次接触纠正了 **10** 次错误，同时引入 **7** 次错误。假设每次复采的成本为 0.05，至少需要净纠正 8 次才能抵消成本。实际净纠正 3 次，净收益为 **−3.11 个百分点**（按材料目录重采样的 95% 区间为 −8.33 至 +1.79）。

| RCT 验证集 | 正确数 / 351 | 宏平均 F1 | 159 对中的纠正 / 新增错误 |
|---|---:|---:|---:|
| 双窗口均值 | 142 | 28.06% | 10 / 7 |
| 均值与有符号差值 | 146 | 23.38% | 9 / 11 |
| 仅深压窗口 | 145 | 29.43% | 未评估 |

时序模型总体多判对 4 次，但未能正确识别任何工艺品或小件物品。在 Touch-Ex 的 8 个测试物体上，它正确识别了 90 次交互中的 49 次，始终预测塑料或橡胶则答对了 66 次。保留原基线。RCT 结果来自此前已分析的验证集。

![单次识别、复采收益与跨数据集评估](reports/v2-alpha1/unseen.png)

[预发布版本](https://github.com/thtcsec/touchguard/releases/tag/v2.0.0-alpha.1) · [核验数据](reports/v2-alpha1) · [决策成本](docs/v2-contact-value.md) · [首次接触](docs/v2-first-contact.md) · [跨目录与迁移实验](docs/v2-unseen.md)

## 🥉 第四届清华大学-歌尔创新提案大赛三等奖

2026 年，71 号团队凭《TouchGuard：触觉材料识别与复采决策》获得三等奖。

<p align="center">
  <a href="https://www.mse.tsinghua.edu.cn/"><img src="docs/images/organizers/tsinghua-mse.png" height="72" align="middle" alt="School of Materials Science and Engineering, Tsinghua University"></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.goertek.com/en/"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/organizers/goertek-white.png"><img src="docs/images/organizers/goertek.png" height="30" align="middle" alt="Goertek"></picture></a>
</p>

<p align="center"><a href="https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition">获奖名单与冻结版本</a> · <a href="docs/defense/TouchGuard-Final-Defense.pptx">PowerPoint</a> · <a href="docs/defense/Final-Notes-EN.md">英文讲稿</a> · <a href="docs/defense/Final-QA-EN.md">答辩问答</a></p>

[标识来源](docs/images/organizers/README.md)。标识仅用于说明赛事相关机构，TouchGuard 为参赛团队独立完成的研究项目。

## 竞赛存档 · 147 对留出样本

两个样品都属于塑料／橡胶类。第一次接触时，模型把其中一个误判为纸／纸板，融合两次预测后纠正了错误。另一个样品的结果恰好相反，模型最初判断正确，融合后却误判为纸／纸板。

| 两次预测取平均后的结果 | 接触对数 |
|---|---:|
| 纠正错误 | 7 |
| 引入错误 | 5 |
| 保持正确 | 57 |
| 仍然错误 | 78 |
| **合计** | **147** |

**追加 147 次接触，净增 2 次正确预测。** 假设一次误判的损失为 1，每次复采成本为 0.05，全部复采的成本为 7.35。至少需要净增 8 次正确预测才能获益。净效用估计为 −3.64 个百分点，95% 区间为 −7.67 至 +0.56 个百分点。真实成本仍需实测。在所测试的三种预算上限下，均无策略通过验证集筛选。

[逐对回放汇总](reports/competitive-upgrade/history/utility.json) · [仅限验证集的加权融合实验](docs/defense/Final-19Dec.md#validation-only-follow-up)

## 研究方法

- **材料识别。** 冻结的 Sparsh 编码器与逻辑回归分类器预测七类材料。训练集和测试集按目录编号隔离，同一目录下可有多次接触。
- **人工复核。** 本地 CPU 模型展示预测、图像质量和接受或暂缓判断的理由。Sparsh 研究结果单独列出。
- **复采评估。** 策略只能使用第一次接触时已有的信息。离线回放统计融合第二次接触的效果，并计入每次请求的成本。

此前已查看过的测试集包含 24 个留出目录、332 次接触。Sparsh 答对 141 次（42.47%），多数类基线答对 125 次（37.65%）。按目录聚类的准确率差值配对 95% 区间为 −8.62 至 +18.44 个百分点，尚不能确认准确率优势。

![目录特征分离度及覆盖率变化时的已接受样本错误率](reports/final-research/evidence.png)

有 5 个目录的所有样本均识别错误。右图展示覆盖率变化时已接受样本的错误率。[完整分析与局限](docs/final_research_results.md)

## 快速开始

推荐 Python 3.11。在 PowerShell 中运行以下命令即可利用仓库内的概率表复现验证集对比，无需下载原始数据。

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.unseen_audit reports/v2-alpha1
.\.venv\Scripts\python -m touchguard.contact-value
.\.venv\Scripts\python -m touchguard.fusion_audit
.\.venv\Scripts\python -m pytest -q
```

可与[保存的验证结果](docs/defense/fusion_validation.json)核对。部分集成测试需要本地资源。运行 `.\.venv\Scripts\python -m touchguard serve-demo` 后可打开[本地检查页面](http://127.0.0.1:8501/)或[接触对回放](http://127.0.0.1:8501/replay)。完整推理需要解压后的 RCT 数据与对应的 CPU 模型。

## 复现与答辩资料

| 目标 | 入口 |
|---|---|
| 恢复参赛版本 | [v1.0.0-competition](https://github.com/thtcsec/touchguard/tree/v1.0.0-competition)，提交 `b0de5be` |
| 查看分组与假设 | [数据审查](docs/data_audit.md)及[冻结协议](docs/final_research_protocol.md) |
| 复现实验 | [最终研究](docs/final_research_results.md#reproduction)及[补充对比](docs/competitive_upgrade_reproduce.md) |
| 查阅答辩资料 | [最终答辩](docs/defense/Final-19Dec.md)及[历史文档](docs/archive/README.md) |

实验基于历史记录。独立实物样品、机器人实际复采和生产线表现仍待验证。材料初筛与人工复核是拟议应用场景。

## 数据与许可

[RCT 项目](https://faerber-lab.github.io/RCT/)提供[论文](https://arxiv.org/abs/2606.31694)、[代码](https://github.com/faerber-lab/RCT)和数据集。项目记录中的数据集许可为 CC BY 4.0，RCT 代码为 Apache-2.0，[Sparsh](https://github.com/facebookresearch/sparsh) 为 CC BY-NC 4.0。详见[编码器说明](docs/sprint_pretrained.md)。Studio 包含本项目 CPU 分类器的数值参数。原始数据包和第三方模型权重留在本地。TouchGuard 尚未单独授予软件许可。引用结果时请注明划分协议、模型、样本量和不确定性区间。

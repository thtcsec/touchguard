# TouchGuard

**再接触一次，值得吗？** TouchGuard 利用触觉图像识别材料，逐对统计第二次接触纠正了多少错误，又引入了多少新错误。

[English](README.md)

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="RCT recorded contacts" src="https://img.shields.io/badge/RCT-recorded_contacts-12695B">
  <img alt="ONNX Runtime CPU" src="https://img.shields.io/badge/ONNX_Runtime-CPU-51558a">
  <a href="https://github.com/thtcsec/touchguard/releases/tag/v2.1.0"><img alt="Studio 2.1.0" src="https://img.shields.io/badge/Studio-v2.1.0-16735c"></a>
</p>

## 🥉 第四届清华大学-歌尔创新提案大赛三等奖

2026 年，71 号团队凭《TouchGuard：触觉材料识别与复采决策》获得三等奖。

<p align="center">
  <a href="https://www.mse.tsinghua.edu.cn/"><img src="docs/images/organizers/tsinghua-mse.png" height="72" align="middle" alt="School of Materials Science and Engineering, Tsinghua University"></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.goertek.com/en/"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/organizers/goertek-white.png"><img src="docs/images/organizers/goertek.png" height="30" align="middle" alt="Goertek"></picture></a>
</p>

<p align="center"><a href="https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition">获奖名单与冻结版本</a> · <a href="docs/defense/TouchGuard-Final-Defense.pptx">PowerPoint</a> · <a href="docs/defense/Final-Notes-EN.md">英文讲稿</a> · <a href="docs/defense/Final-QA-EN.md">答辩问答</a></p>

## TouchGuard Studio v2.1.0

[**下载含模型的 Studio**](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) · [操作说明与 API](STUDIO.md) · [评估报告](docs/studio-v21.md)

在本地 CPU 上分析 DIGIT 触觉图像。可选择 12 种模型，查看预测、暂缓判断或重新采集的依据，并为每次接触导出报告。

![Studio 触觉接触分析与材料类别得分](docs/studio.png)

## 首次接触表现

使用发布版 CPU 引擎逐次分析 362 次 RCT 接触。一次接触通常包含多帧图像。接受样本准确率仅统计系统给出标签的样本，覆盖率为这类样本占全部接触的比例。

| 模型 | 正确数 | 准确率 | 宏平均 F1 | 接受样本准确率 | 覆盖率 |
|---|---:|---:|---:|---:|---:|
| v2.0 CPU | 187/362 | 51.66% | 47.25% | 53.58% | 88.67% |
| Sparsh · hard examples | 223/362 | 61.60% | 55.48% | 61.81% | 70.17% |
| CNN ensemble | 240/362 | 66.30% | 60.04% | 74.60% | 68.51% |
| Four-model ensemble | 242/362 | 66.85% | 55.96% | 77.42% | 68.51% |

**测试集中的 117 个材料编号全部在训练集中出现过。** 另一项按材料编号分组的五折验证中，七种配置里的最佳结果为 50.74%（922/1,817）。该配置使用不同的特征组合。微调后的 CNN 尚未在未见材料编号上评估。[CPU 数据](reports/v2.1/cpu.json) · [方法与局限](docs/studio-v21.md)

## 工作流程

1. 检查所有输入帧的质量。新模型从一次按压中抽取四帧，分析纹理与形变。
2. 对七类材料评分。质量差时建议重新采集，低于阈值时暂缓输出标签。得分未经概率校准。
3. 根据预期收益与成本安排复采。第二次按压可独立查看或合并评分，也可限制标签变更。复采可能引入错误。

## 快速开始

将 [Studio 压缩包](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) 解压至新目录。在装有 Python 3.11 的 Windows 上双击 **Start-TouchGuard.cmd**。首次运行需联网安装依赖，之后可离线使用。仅下载源码时默认提供原始基线模型。

单帧触觉图像可选 **CNN ensemble**。使用 **Sparsh** 或 **Four-model ensemble** 时，请选择同一次按压中的不同帧。普通相机照片不适用。

## 研究与实验

<details>
<summary>Alpha 1–7 · 实验方法、数据与复现步骤</summary>

[度量学习](reports/v2-alpha2-evidence) · [空间复采](reports/v2-alpha3-evidence) · [位置复验](REPLAY.md) · [融合限制](REPLAY5.md) · [迁移与排序](REPLAY6.md) · [批次策略](REVIEW7.md)

### v2.0.0-alpha.1 · 历史研究预览版

在 159 对接触记录中，采用双窗口均值的 RBF 分类器通过第二次接触纠正了 **10** 次错误，同时引入 **7** 次错误。假设每次复采的成本为 0.05，至少需要净纠正 8 次才能抵消成本。实际净纠正 3 次，净收益为 **−3.11 个百分点**（按材料目录重采样的 95% 区间为 −8.33 至 +1.79）。

| RCT 验证集 | 正确数 / 351 | 宏平均 F1 | 159 对中的纠正 / 新增错误 |
|---|---:|---:|---:|
| 双窗口均值 | 142 | 28.06% | 10 / 7 |
| 均值与有符号差值 | 146 | 23.38% | 9 / 11 |
| 仅深压窗口 | 145 | 29.43% | 未评估 |

时序模型总体多判对 4 次，但未能正确识别任何工艺品或小件物品。在 Touch-Ex 的 8 个测试物体上，它正确识别了 90 次交互中的 49 次，始终预测塑料或橡胶则答对了 66 次。保留原基线。RCT 结果来自此前已分析的验证集。

![单次识别、复采收益与跨数据集评估](reports/v2-alpha1/unseen.png)

[预发布版本](https://github.com/thtcsec/touchguard/releases/tag/v2.0.0-alpha.1) · [核验数据](reports/v2-alpha1) · [决策成本](docs/v2-contact-value.md) · [首次接触](docs/v2-first-contact.md) · [跨目录与迁移实验](docs/v2-unseen.md)

## 研究方法

- **材料识别。** 冻结的 Sparsh 编码器与逻辑回归分类器预测七类材料。训练集和测试集按目录编号隔离，同一目录下可有多次接触。
- **人工复核。** 本地 CPU 模型展示预测、图像质量和接受或暂缓判断的理由。Sparsh 研究结果单独列出。
- **复采评估。** 策略只能使用第一次接触时已有的信息。离线回放统计融合第二次接触的效果，并计入每次请求的成本。

此前已查看过的测试集包含 24 个留出目录、332 次接触。Sparsh 答对 141 次（42.47%），多数类基线答对 125 次（37.65%）。按目录聚类的准确率差值配对 95% 区间为 −8.62 至 +18.44 个百分点，尚不能确认准确率优势。

![目录特征分离度及覆盖率变化时的已接受样本错误率](reports/final-research/evidence.png)

有 5 个目录的所有样本均识别错误。右图展示覆盖率变化时已接受样本的错误率。[完整分析与局限](docs/final_research_results.md)

### 复现原始实验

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

</details>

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

## 复现与答辩资料

| 目标 | 入口 |
|---|---|
| 恢复参赛版本 | [v1.0.0-competition](https://github.com/thtcsec/touchguard/tree/v1.0.0-competition)，提交 `b0de5be` |
| 查看分组与假设 | [数据审查](docs/data_audit.md)及[冻结协议](docs/final_research_protocol.md) |
| 复现实验 | [最终研究](docs/final_research_results.md#reproduction)及[补充对比](docs/competitive_upgrade_reproduce.md) |
| 查阅答辩资料 | [最终答辩](docs/defense/Final-19Dec.md)及[历史文档](docs/archive/README.md) |

实验基于历史记录。独立实物样品、机器人实际复采和生产线表现仍待验证。材料初筛与人工复核是拟议应用场景。

## 数据与许可

[RCT](https://github.com/faerber-lab/RCT) 数据采用 CC BY 4.0 许可。Studio 附带转换后的 [Sparsh](https://huggingface.co/facebook/sparsh-dino-small) 编码器，适用 **CC BY-NC 4.0**。详见[模型来源与条款](MODEL-NOTICES.md)。压缩包不含原始数据集。TouchGuard 尚未单独授予软件许可。

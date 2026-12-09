# TouchGuard

TouchGuard 是面向公开 RCT 触觉数据集的离线研究与软件可行性工程包，目标是在**已录制**的视觉触觉接触上支持 **预测 / 弃权 / 复采（predict / abstain / reacquire）** 决策流程。本仓库**不是**已部署的工业产线系统，也**尚未评估**实体机器人部署。工业样本筛查与人工复核仅作为**拟议应用场景**描述。

英文说明见 [`README.md`](README.md)。

## 1. 项目简介

TouchGuard 在公共 RCT 接触序列上构建可审计的识别与路由软件原型，并完成了以 Sparsh 表征为主的目录阻断（catalog-blocked）研究。实时 CPU 演示默认使用 `frame_mean` 特征头，与 Sparsh 研究证据严格分离标注。

**当前研究要点（332 个测试接触，24 个 hold-out catalog）：**

| 项目 | 数值 / 结论 |
|---|---|
| 冻结 Sparsh logistic probe 准确率 | **42.47%**（141/332），macro-F1 **0.3556** |
| 匹配多数类基线 | **37.65%** |
| 相对多数类的配对 catalog-bootstrap 95% 区间 | **−8.616 ~ +18.438** 个百分点（跨零） |
| 是否证明优于多数类 | **否** |
| 几何辅助失败检测 | **NO_GO** |
| 共行程机械融合 | **NO_GO** |
| 回顾性 Sparsh 复采回放 | 救援 **7**、伤害 **5**（仅录制对；无前瞻实体复采） |
| 历史效用策略验证 | 各预算上限均为 **NO_CANDIDATE** |
| 物理部署 | **未评估** |
| 现场 CPU 演示 | 默认 **`frame_mean`**，不是 Sparsh |

## 2. 研究问题与目标

- 在公开 RCT 材料类别标签上，评估可复现的触觉类别识别与弃权/复采决策软件流程是否可行。
- 在目录阻断划分下比较 CPU `frame_mean`、Sparsh probe 与匹配多数类基线，并报告不确定性。
- 检验几何失败检测、共行程融合与基于录制接触对的复采效用，但不把回顾性结果宣称为现场策略成功。
- 提供本地演示与 operator decision receipt，便于答辩与审计，而非产线交付。

## 3. 系统架构

```
录制 RCT 帧 / 本地演示子集
        │
        ├─ CPU 路径：frame_mean + 冻结 logistic / gate（演示默认）
        ├─ Sparsh 路径：本地 encoder + 冻结 research probe（研究证据；非默认现场推理）
        └─ 回放 / budgeted 工具：录制对 ledger、策略筛选
        │
        ▼
predict / abstain / reacquire 决策 + 报告与演示 UI（127.0.0.1）
```

主要代码位于 `src/touchguard/`。配置见 `configs/default.yaml`。防御材料与宣称边界见 `docs/defense/`。

## 4. 数据集与数据来源

本仓库**不包含** 9.23 GB 原始 RCT 压缩包或完整抽取帧。

| 来源 | 说明 |
|---|---|
| RCT 项目页 | https://faerber-lab.github.io/RCT/ |
| RCT 代码 | https://github.com/faerber-lab/RCT（**Apache-2.0**） |
| 论文 | https://arxiv.org/abs/2606.31694 |
| 数据集 | Figshare `rct_dataset.zip`（id `65037834`），约 **9.23 GB**，公布 MD5 `96ea9966d9e203fd8f1acbbf029985f6`，数据集许可 **CC BY 4.0** |

预期本地布局（gitignored）：

```
data/raw/rct_dataset.zip
data/rct/rct_dataset/          # 解压后的官方结构，含 material_categories.json
data/demo/                     # 可选小型公开子集（非完整类别任务）
```

Sparsh 权重与依赖遵循上游 **CC BY-NC 4.0** 条款，需本地准备，不可因本仓库公开源码而默认可再分发。VidTouch 外部试点为独立描述性、功效不足（underpowered）的 pilot，细节见竞争升级报告。

## 5. 模型与实验设计

- **历史 demo 阶段**：公开单材料子集上的接触位置分类（非类别识别主结论）。
- **早期类别实验**：重复文件连通分量划分下的 7 类结果（历史基线；不可与后续 332 接触目录阻断结果直接互换）。
- **Finalist / competitive / final research**：目录阻断 hold-out；CPU `frame_mean` 与 Sparsh logistic probe；温度标定；弃权；录制对回放；几何与机械消融。
- 验证集控制模型、标定与策略选择；测试比较按协议保留探索性边界。
- Catalog ID 作为标本代理；未检测的别名与物理标本同一性仍未完全解决。

## 6. 实验结果

### 6.1 当前主结果（catalog-blocked Sparsh）

- Sparsh：42.47% 准确率，macro-F1 0.3556。
- 匹配多数类：37.65%。
- 点估计相对多数类约 +4.82 个百分点，但配对 95% 区间跨零，**不能**宣称优于多数类。
- 温度缩放：NLL 1.734→1.494，ECE 0.237→0.078；最大概率错误检测 AUROC 0.624→0.601（标定改善，错误排序未改善）。

详见 [`docs/final_research_results.md`](docs/final_research_results.md) 与 [`reports/final-research/metrics.json`](reports/final-research/metrics.json)。

### 6.2 锁定的否定 / 筛选结论

- 几何辅助失败检测：**NO_GO**。
- 共行程融合：**NO_GO**。
- 历史效用策略验证：在 25% / 50% / 75% 请求上限下均为 **NO_CANDIDATE**（表示无一策略通过验证筛选，**不是**断言复采永远无用）。
- 回顾性 Sparsh 回放：救援 7、伤害 5；在假设归一化成本 0.05 时 always-two 净效用约 −3.64 个百分点（区间仍含不确定性）。1.36 个百分点量级估计与 0.0136 盈亏平衡成本均**依赖假设**。

### 6.3 历史基线（保留，勿与主结果混淆）

- 早期 sequence-overlapping 类别准确率约 51.7%：不同划分协议。
- 目录阻断 CPU `frame_mean` 约 33.43%（与 Sparsh 同 cohort 的对照层）。
- 公开子集接触位置 demo：接近或低于机会水平。

## 7. 可靠性与复采决策

软件门控（质量检查 + 置信度弃权）属于可行性工具，**不是**已证明的工业可靠性方法。复采证据来自**已录制**接触对回放，不是现场执行的实体动作。`NO_CANDIDATE` 描述策略筛选结果，不给单个接触贴“不可复采”标签。

## 8. 软件演示

本地 stdlib HTTP 服务绑定 `127.0.0.1`（默认端口 8501）：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard serve-demo
```

打开 http://127.0.0.1:8501/ 与 http://127.0.0.1:8501/replay 。

证据模式必须区分：

| 标签 | 含义 |
|---|---|
| **LIVE CPU INFERENCE ON RECORDED DATA** | 对已录制帧做 CPU `frame_mean` 现场推理 |
| **SAVED SPARSH RESEARCH EVIDENCE** | 展示已保存的 Sparsh 研究预测（不是现场 CPU Sparsh 推理） |
| **OFFLINE RECORDED REPLAY** | 基于命名模型 ledger 的历史回放 |

## 9. 环境配置与运行方法

Windows PowerShell（记录运行使用 Python 3.11）：

```powershell
cd <this-repo>
python -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
```

测试（合成夹具，不读 RCT 帧）：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
```

公开小子集 CLI 示例：

```powershell
.\.venv\Scripts\python -m touchguard download-demo --out data/demo
.\.venv\Scripts\python -m touchguard inspect --root data/demo --out reports/inspect.json
.\.venv\Scripts\python -m touchguard run-all --root data/demo --work reports
```

完整类别实验需先校验官方 zip 大小与 MD5，再按英文 README 中的 `verify-archive` / `run-category` 流程执行。非浏览器客户端可能被 WAF 拦截；请从官方条目页下载。

## 10. 复现实验

- Finalist / CPU 路径：见英文 README「Finalist experiment」与 `docs/finalist_protocol.md`。
- Sparsh / final research：需本地 encoder、缓存与兼容环境；命令见 `docs/final_research_results.md`「Reproduction」与 `docs/competitive_upgrade_reproduce.md`。
- 原始数据、训练二进制与私有提交文件保持本地；拟合模型与大缓存通常被 `.gitignore` 排除。
- GPU 主要用于 Sparsh 嵌入抽取；CPU `frame_mean` 路径可不依赖 GPU。

## 11. 当前能力与局限

**已具备：** 可审计的离线识别/弃权/复采软件流程；目录阻断 Sparsh 与 CPU 对照证据；本地演示与防御文档包。

**局限：**

- 未证明优于匹配多数类。
- 未评估实体机器人或产线部署。
- 复采为回顾性录制证据。
- 现场演示默认不是 Sparsh。
- VidTouch 仅为 underpowered 描述性 pilot。
- 本仓库未声明软件许可证；第三方数据/权重许可不可自动继承为可再分发授权。

## 12. 后续研究计划

优先方向应围绕更强的标本级划分与不确定性量化、复采策略的前瞻验证、以及在许可允许前提下的外部数据扩展。具体路线以 `docs/defense/` 与竞争升级报告中的边界为准，不以答辩幻灯片单独定义科学结论。

## 13. 许可证与引用方式

- **本仓库 TouchGuard 代码**：当前**未**附加软件许可证声明。
- **RCT 数据集**：CC BY 4.0（按其条款署名与使用）。
- **RCT 代码**：Apache-2.0。
- **Sparsh 项目与权重**：CC BY-NC 4.0（非商业等限制以其上游为准）。
- **VidTouch**：按其发布页许可（试点使用的 revision 记录在竞争升级文档中）。

引用 RCT 原作时请使用作者提供的论文与项目信息。引用 TouchGuard 实验结果时请同时给出划分协议、模型名称（CPU vs Sparsh）、样本量与置信/配对区间，并避免把历史基线与最终目录阻断结果混用。

更完整的英文技术细节、命令与历史分层说明见 [`README.md`](README.md)。所有者审定的宣称与排除项见 [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md)。

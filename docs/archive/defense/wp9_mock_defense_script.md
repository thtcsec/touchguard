# WP9 · Mock defense script

**Purpose:** Team-leader mock delivery for 2026-12-19.  
**Deck:** `TouchGuard-Final-Defense.pptx`  
**Sources:** `wp8c_rehearsal_plan.md` · `speaker_notes_zh.md` · `demo_timing.md`  
**Status:** Script only. **No timed spoken rehearsal was performed in WP9.**

Total budget: **480 seconds**.

---

## 1. Concise opening (within P01)

各位老师好，我们是 **71 号团队**。项目是 **TouchGuard：触觉材料识别与复采决策**。  
拟议应用是材料样品初筛与人工复核——这是**提出的场景，不是已完成的工业部署**。

---

## 2–4. Slide-by-slide script (transitions · science · timing)

### P01 · 0:00–0:45 · 开场

| | |
|---|---|
| **科学要点** | 注册题目不变；拟议应用；输入是 RCT 已记录完整源帧。 |
| **口播** | 拟议应用：不仅预测类别，还评估接受、暂缓或再采集。右边是 RCT 记录完整源帧。我们用记录把预测、暂缓理由和复采评估放进可复查流程。 |
| **过渡** | “先看系统如何从一次记录接触走到可复查决定。” |

### P02 · 0:45–1:35 · 架构

| | |
|---|---|
| **科学要点** | 主路径 = 记录输入 → CPU `frame_mean` → Accept/Abstain → 人工复核；Sparsh = 独立研究支路。 |
| **口播** | 主路径：记录触觉输入 → CPU 预测与风险 → Accept / Abstain → 人工复核。输入是已记录帧，**无现场传感器**。研究支路用冻结 Sparsh，与 CPU **不是同一模型**。 |
| **过渡** | “识别结果先看 Sparsh 的历史留出测试。” |

### P03 · 1:35–3:00 · 识别

| | |
|---|---|
| **科学要点** | Sparsh 141/332 = 42.47%，macro-F1 0.3556；相对多数类 +4.82 pp；95% [−8.616, +18.438] 跨零。 |
| **口播** | 历史测试 332 段接触、24 个留出目录。冻结 Sparsh 准确率 **42.47%**。相对同批多数类点估计高 **4.82** 个百分点，配对 95% 区间从 **−8.616 到 +18.438**，跨零，**尚不能确认优于多数类**。本页是 Sparsh，**不是** CPU 演示模型。 |
| **若超时** | 只保留 42.47%、+4.82、区间跨零、非 CPU。 |
| **过渡** | “校准是否改善，不等于错误排序是否改善。” |

### P04 · 3:00–4:10 · 校准与消融

| | |
|---|---|
| **科学要点** | NLL/ECE 改善；错误 AUROC 变差；几何与机械 NO_GO。 |
| **口播** | 温度只在验证集拟合。NLL **1.734→1.494**，ECE **0.237→0.078**；最大类别概率错误检测 AUROC **0.624→0.601**。**校准改善，错误排序没有改善。** 几何错误检测与机械响应融合两项开发集消融均为 **NO_GO**。 |
| **过渡** | “第二次接触可能纠错，也可能引入错误。” |

### P05 · 4:10–5:25 · 复采

| | |
|---|---|
| **科学要点** | 7/5/57/78；净效用 −3.64；点估计 +1.36；盈亏平衡 ≈0.0136；区间跨零；NO_CANDIDATE。 |
| **口播** | Sparsh 历史 **147** 对：纠错 **7**、损害 **5**、保持正确 **57**、仍然错误 **78**。假设额外成本 **0.05** 时净效用 **−3.64** 个百分点；点估计净正确提升约 **1.36** pp、盈亏平衡约 **0.0136** 是假设下的描述性数字。95% 区间 **[−7.67, +0.56]**。验证筛选三个预算均为 **NO_CANDIDATE**——这是策略筛选结果，**不是**证明复采永远无用。 |
| **若超时** | 保留 7/5/−3.64/区间/NO_CANDIDATE；可跳过盈亏平衡。 |
| **过渡** | “用软件演示看一次具体决定。” |

### P06 · 5:25–7:15 · 演示（详见 §5）

| | |
|---|---|
| **科学要点** | 记录帧上的新鲜 CPU 推理；74.18% 为单次接触风险；0/16 ≠ 可靠；Sparsh 纠错/损害为保存研究。 |
| **过渡** | “回到证据边界和拟议路线。” |

### P07 · 7:15–8:00 · 结论

| | |
|---|---|
| **科学要点** | 科学结论不变；路线为拟议；应用边界清晰。 |
| **口播** | 识别仍有空间；复采有纠错也有损害；**实体部署未经评估**。拟议路线：软件可行性已完成；受控物理验证、工业初筛试点、部署决策均待证据。应用边界是样品初筛与人工复核，**不是成分分析**。 |

---

## 4. Concise closing

谢谢各位老师。我们愿意回答问题。

---

## 5. Exact P06 demo narration and click sequence

**预选：** `0700000__p4__s1` · 预算 **50%** · Inspect 折叠。

| 时间 | 点击 | 期望界面 | 口播 |
|---|---|---|---|
| 5:25–5:34 | **Run local inference** | Live · recorded tactile input · `frame_mean` | “输入是 RCT 记录帧。现在用本机 CPU frame_mean **重新计算**。” |
| 5:34–5:46 | **Inspect decision** | Plastic/Rubber · **ABSTAIN** | “这是 **LIVE CPU INFERENCE ON RECORDED DATA**。排第一是塑料/橡胶，系统选择暂缓。” |
| 5:46–5:59 | 指向风险与 0/16 | 估计误分类风险 **74.18%**（界面可显示 74.2%）· 成本 **0.6** · **0 / 16** | “**74.18% 是这一次接触的估计误分类风险，不是总体错误率。** 0/16 只表示未触发严重画质筛查，不等于输入完全可靠或分类正确。” |
| 5:59–6:15 | Human review → **Save review record** | 本机 JSON / Ctrl+J | “标记人工复核并保存记录。” |
| 6:15–6:25 | **Saved replay** | Offline / saved CPU replay | “现在进入保存回放。下面单独看 Sparsh 研究证据。” |
| 6:25–6:43 | Sparsh rescue | SAVED SPARSH · rescue IDs | “这是 **Sparsh 历史账本**：首次纸/纸板，融合后塑料/橡胶。” |
| 6:43–7:01 | Sparsh harm | harm IDs；强调非 CPU | “另一条首次正确，融合后变错。两条都来自 Sparsh，**不是**刚才 CPU 的现场输出。” |
| 7:01–7:15 | 回 PPT | — | “回放用的是以前的记录。NO_CANDIDATE 是验证筛选结论。” |

可选（时间够）：ACCEPT 例 `0700170__p3__s2` 存在于演示下拉；主路径仍用 ABSTAIN。

---

## 6. Recovery narration if live inference fails

| 情况 | 动作 | 口播 |
|---|---|---|
| >5 秒无 live / 报错 | 切备用 A（收据离线 HTML） | “现场计算暂不可用。现在是 **OFFLINE RECORDED REPLAY**：已记录输入和保存的 CPU 预测。” |
| 收据文件未确认 | 留在屏幕收据 | “收据已显示，本次未能确认文件保存。我用屏幕上的记录继续。” |
| 备用 A 失败 | 切备用 B | 同上；跳过收据导出 |
| 两页都失败 | **Hard stop 演示** | “演示跳过；证据见已记录结果。” → 直接 P07 |

Hard stop 条件：从失败起 **15 秒内**无法进入任一可用离线页，则放弃软件演示，不继续排障。

---

## 7. Strict 480-second timing plan

| Slide | Window | Seconds | Late cut |
|---|---|---:|---|
| P01 | 0:00–0:45 | 45 | Skip optional operator questions |
| P02 | 0:45–1:35 | 50 | Skip quality-vs-risk expansion |
| P03 | 1:35–3:00 | 85 | Keep 42.47% / +4.82 / interval / 非 CPU |
| P04 | 3:00–4:10 | 70 | Keep NLL·ECE / AUROC / 两个 NO_GO |
| P05 | 4:10–5:25 | 75 | Keep 7·5 / −3.64 / interval / NO_CANDIDATE |
| P06 | 5:25–7:15 | 110 | Skip ACCEPT optional; keep ABSTAIN + Sparsh 两条 |
| P07 | 7:15–8:00 | 45 | Skip KPI list |
| **Total** | | **480** | |

Clock rule: at each slide boundary, if behind, speak only the late-cut essentials and advance.

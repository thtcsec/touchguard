# WP8C · Eight-minute rehearsal plan

**Status:** Planning document only. **No timed spoken rehearsal was performed in WP8C.**  
**Deck:** `docs/defense/TouchGuard-Final-Defense.pptx`  
**Script source:** PPTX speaker notes + `speaker_notes_zh.md`  
**Demo runbook:** `demo_timing.md` · recovery: `wp6_demo_recovery_card.md`

Total budget: **480 seconds**.

## Global rules

- One clear message per slide; do not add new claims.
- Distinguish at all times: **LIVE CPU ON RECORDED DATA** · **SAVED SPARSH RESEARCH** · **OFFLINE RECORDED REPLAY**.
- If late: speak only the **Must say** lines; skip **Optional**.
- If early: do not invent industrial deployment stories; use Q&A appendix material only if asked.

---

## P01 · 0:00–0:45 (45 s)

**Objective:** Introduce the registered project and state the proposed application without claiming deployment.

| | Content |
|---|---|
| **Must say** | 团队 71；项目 **TouchGuard：触觉材料识别与复采决策**。拟议应用是材料样品初筛与人工复核。这是拟议场景，不是已完成部署。右边是 RCT 已记录完整源帧。 |
| **Optional** | 展开“接受 / 暂缓 / 再采集”的操作员问题。 |
| **Transition** | “先看系统如何从一次记录接触走到可复查决定。” → P02 |

## P02 · 0:45–1:35 (50 s)

**Objective:** Show the CPU demo path and separate Sparsh research branch.

| | Content |
|---|---|
| **Must say** | 主路径：记录输入 → CPU 预测与风险 → Accept/Abstain → 人工复核。输入是已记录帧，无现场传感器。Sparsh 是另一模型的研究支路。 |
| **Optional** | 强调画质筛查与分类风险分列。 |
| **Transition** | “识别结果先看 Sparsh 的历史留出测试。” → P03 |

## P03 · 1:35–3:00 (85 s)

**Objective:** Report Sparsh recognition with uncertainty; keep CPU out of these numbers.

| | Content |
|---|---|
| **Must say** | 332 接触 / 24 目录；Sparsh 42.47%（141/332），macro-F1 0.3556。相对多数类 +4.82 pp；95% 区间 −8.616 到 +18.438，跨零，尚不能确认优于多数类。这是 Sparsh，不是 CPU 演示模型。 |
| **Optional** | 目录是分组代理；测试集此前已查看。 |
| **If late** | Keep 42.47%、+4.82、区间跨零、非 CPU。 Drop macro-F1 spoken expansion. |
| **Transition** | “校准是否改善，不等于错误排序是否改善。” → P04 |

## P04 · 3:00–4:10 (70 s)

**Objective:** Separate calibration gain from error-ranking non-improvement; state two NO_GO ablations.

| | Content |
|---|---|
| **Must say** | NLL 1.734→1.494，ECE 0.237→0.078；错误检测 AUROC 0.624→0.601。校准改善，错误排序没有改善。几何 / 机械两项开发集消融均为 NO_GO。 |
| **Optional** | 温度只在验证集拟合；机械特征来自日志幅值与相对位移。 |
| **Transition** | “第二次接触可能纠错，也可能引入错误。” → P05 |

## P05 · 4:10–5:25 (75 s)

**Objective:** Show rescue and harm; keep cost/utility assumption-dependent; explain NO_CANDIDATE without overclaim.

| | Content |
|---|---|
| **Must say** | Sparsh 147 对：纠错 7、损害 5、保持正确 57、仍然错误 78。成本 0.05 时净效用 −3.64 pp；点估计 +1.36 pp 与盈亏平衡 ≈0.0136 是假设下的描述性数字。95% 区间 [−7.67, +0.56]。验证筛选 NO_CANDIDATE。 |
| **Optional** | “NO_CANDIDATE 不是证明复采永远无用，而是在既定成本与预算下未选出策略。” |
| **If late** | Keep 7/5/−3.64/区间/NO_CANDIDATE. Drop break-even spoken line. |
| **Transition** | “用软件演示看一次具体决定。” → P06 |

## P06 · 5:25–7:15 (110 s)

**Objective:** Run the recorded-input CPU demo, save a review record, then show Sparsh saved rescue/harm.

### Exact interaction sequence and expected screen states

| Time | Action | Expected screen state |
|---|---|---|
| Pre | Live tab open; select `0700000__p4__s1`, cap **50%** | Recorded case selected; Inspect folded |
| 5:25–5:34 | **Run local inference** | Mode → `Live software inference · recorded tactile input` / LIVE CPU ON RECORDED DATA · `frame_mean` |
| 5:34–5:59 | **Inspect decision** | Plastic/Rubber · **ABSTAIN** · estimated error **74.18%** (UI may show 74.2%) · abstain cost **0.6** · severe-screen **0 / 16** · backend reason about estimated error vs cost |
| 5:59–6:15 | Human review + **Save review record** | Checkbox on; local `touchguard-decision-receipt.v1.json` appears (Ctrl+J) |
| 6:15–6:25 | **Saved replay** | Mode → offline/saved CPU replay label |
| 6:25–7:01 | Open Sparsh research rescue/harm | Heading **SAVED SPARSH RESEARCH EVIDENCE**; rescue and harm source IDs; CPU transition for same episodes is neutral |
| 7:01–7:15 | Return to deck | — |

**Must say:** recorded RCT input; fresh CPU compute; 74.18% is **this contact**; 0/16 ≠ fully reliable; Sparsh examples are **saved research**, not live CPU.

**Optional:** ACCEPT example `0700170__p3__s2` exists in the demo dropdown (verified fresh CPU on recorded frames in WP8B.1). Do not replace the ABSTAIN walkthrough.

**Transition:** “回到证据边界和拟议路线。” → P07

### Recovery if live/replay fails

| Failure | Action | Must say |
|---|---|---|
| Live >5 s or error | Open offline receipt HTML | “现场计算暂不可用。现在是离线回放：保存的 CPU 预测。” |
| Receipt download unverified | Stay on on-screen receipt | “收据已显示，本次未能确认文件保存。” |
| Both offline pages fail | Skip software demo | “演示跳过；证据见已记录结果。” |

Full card: [wp6_demo_recovery_card.md](wp6_demo_recovery_card.md)

## P07 · 7:15–8:00 (45 s)

**Objective:** Restate scientific limits and mark the industrial roadmap as future work.

| | Content |
|---|---|
| **Must say** | 识别仍有空间；复采有纠错也有损害；实体部署未经评估。拟议路线：软件可行性已完成；受控物理验证、工业初筛试点、部署决策均待证据。应用边界是样品初筛与人工复核，不是成分分析。谢谢各位老师。 |
| **Optional** | KPI watch-list without target values. |
| **Transition** | Stop. Wait for questions. |

---

## Phrases that must be spoken carefully

| Risky overstatement | Careful wording |
|---|---|
| “我们已经在歌尔产线部署” | “拟议应用场景是样品初筛与人工复核，**不是已完成部署**。” |
| “准确率 42.47%，已经超过多数类” | “点估计 +4.82 pp，但 95% 区间跨零，**尚不能确认优于多数类**。” |
| “校准好了，所以能发现错误” | “NLL/ECE 改善；最大类别概率错误排序 **没有改善**。” |
| “复采没有用 / NO_CANDIDATE 证明无用” | “历史回放有纠错也有损害；NO_CANDIDATE 是**验证筛选**结果。” |
| “模型错误率 74%” | “**这一次接触**的估计误分类风险 74.18%。” |
| “0/16 说明输入可靠、分类正确” | “0/16 只表示未触发严重画质筛查，**不等于分类正确**。” |
| “1.36% / 0.0136 是工业阈值” | “历史样本的**描述性点估计**与假设成本下的盈亏平衡，**不验证可部署策略**。” |
| “Sparsh 纠错是刚才 CPU 算出来的” | “纠错/损害来自 **Sparsh 保存研究账本**。” |

## After-rehearsal log (to be filled by humans)

| Run | Date | Elapsed | Live/fallback | Issues |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

Mark a spoken rehearsal **PASS** only after a stopwatch run on the intended delivery machine.

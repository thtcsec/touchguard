# WP9 · Adversarial judge Q&A

**Source of truth:** `approved_claims.md` · `evidence_index.md` · `adversarial_review.md` · `judge_questions.md`  
**Rule:** Answers stay inside approved evidence. Do not invent stronger industrial or statistical claims.

Spoken answers target **20–40 seconds**.

---

## A. Research validity and generalization

### Q1. Why doesn’t 42.47% establish superiority over majority?

**Answer:** Sparsh 点估计比同批多数类高 4.82 个百分点，但按目录聚类的配对 95% 区间是 −8.616 到 +18.438，跨零。所以现有证据不能确认优势。  
**Evidence:** TG-04 · `reports/final-research/metrics.json` `test.incumbent.paired_vs_majority`  
**Must NOT claim:** “显著优于多数类” / “已经证明泛化更好”。  
**If challenged:** “点估计为正，区间宽且跨零；要建立优势需要更强或独立确认证据，目前没有。”

### Q2. Can you treat this historical test set as confirmatory validation?

**Answer:** 不能。该历史测试集此前已查看。我们报告的是有边界的历史比较；训练/验证选择有锁定，但这批测试数据不是全新封存确认集。  
**Evidence:** TG-02 · TG-04 · split audit / final protocol  
**Must NOT claim:** “全新封存测试证明泛化”。  
**If challenged:** “确认性验证需要未经本次流程查看的独立队列；我们没有那样声称。”

### Q3. What does the current CPU demo actually demonstrate?

**Answer:** 演示是在已记录 RCT 帧上，用本机 CPU `frame_mean` 做新鲜软件推理，并给出 Accept/Abstain 理由与可保存复核记录。它不证明产线吞吐，也不等于 Sparsh 的 42.47%。  
**Evidence:** TG-13 · `sprint_demo.py` · WP3/WP5 prep-host checks  
**Must NOT claim:** “现场传感器实时采集” / “42.47% 是 CPU 分数”。  
**If challenged:** “模式标签写的是 recorded input；Sparsh 数字在独立研究账本。”

---

## B. Dataset leakage and catalog independence

### Q4. Do catalog IDs guarantee physical specimen independence?

**Answer:** 不能。Catalog ID 是数据集分组代理。我们检查了 ID 分离和已审计重复关联，但不能独立证明两个目录一定是不同物理试样，也不能排除未识别别名。  
**Evidence:** TG-02 · `split_audit.json` · owner caveats  
**Must NOT claim:** “每个目录=经确认的独立试样”。  
**If challenged:** “物理身份核验不在现有档案证据里；我们只声称分组约束与审计范围。”

### Q5. Did you prevent leakage across train/val/test?

**Answer:** 目录留出协议按 catalog 分组，并把已识别的重复关联放在一起。这降低了已知泄漏路径，但不等于消除所有可能的变换副本。  
**Evidence:** TG-02 · `split_duplicate_aware.csv` · protocol lock  
**Must NOT claim:** “零泄漏、绝对干净”。  
**If challenged:** “未检测到的别名仍是开放风险；所以结果带历史/探索性边界。”

### Q6. Why is the older 51.66% higher than 42.47%?

**Answer:** 51.66% 来自较早、可能目录跨集合重叠的序列划分；42.47% 是冻结 Sparsh 的目录留出研究。两者协议不同，不能配对比较高低。  
**Evidence:** TG-03 (appendix) · TG-04  
**Must NOT claim:** “后来变差说明失败”或把两者当同口径进步曲线。  
**If challenged:** “请看评估口径：接触集合与泄漏控制不同。”

---

## C. Model performance and calibration

### Q7. Why doesn’t temperature scaling improve error detection?

**Answer:** 温度缩放改善了概率校准：NLL 1.734→1.494，ECE 0.237→0.078。但用最大类别概率做错误排序时，AUROC 从 0.624→0.601，变差。校准和错误检测是两个问题。  
**Evidence:** TG-05 · reliability metrics in `metrics.json`  
**Must NOT claim:** “校准后更能拦住错误”。  
**If challenged:** “ECE 下降只说明概率更对齐；它不自动提高错误排序能力。”

### Q8. Why was the geometry-assisted failure detector rejected?

**Answer:** 在开发集锁定比较中，相对最强内层置信度基线，错误 AUROC 变化 −0.0047，区间跨零，未达到预设实用门槛，判决 **NO_GO**。结论限于该比较。  
**Evidence:** TG-07 · `competitive-upgrade/failure/metrics.json`  
**Must NOT claim:** “几何特征永远无用”。  
**If challenged:** “NO_GO 否定的是本次登记方案，不是整个模态。”

### Q9. Why was common-travel mechanical fusion rejected?

**Answer:** 在匹配开发接触上，相对冻结 Sparsh 的七类 macro-F1 变化约 −0.02 个百分点，未过 +3.00 点门槛，**NO_GO**。特征是日志力幅值与相对机器人位移，不是已校准硬度。  
**Evidence:** TG-08 · mechanical metrics / protocol  
**Must NOT claim:** “测出了材料硬度”或“机械信号普遍无效”。  
**If challenged:** “缺少验证的物理力单位和压入零点；结论是系统响应融合未达标。”

---

## D. Reacquisition and industrial utility

### Q10. What does NO_CANDIDATE actually mean?

**Answer:** 它描述验证阶段的策略筛选：在 25%/50%/75% 预算与既定成本假设下，没有选出可支持的按需复采策略。它不是单次接触的材料类别标签。  
**Evidence:** TG-10 · selection lock routing · utility `operational_status`  
**Must NOT claim:** “当前这块材料被标成 NO_CANDIDATE 类别”。  
**If challenged:** “接触级输出仍是类别与 Accept/Abstain；NO_CANDIDATE 是策略层状态。”

### Q11. Why don’t 7 rescues and 5 harms prove reacquisition is useful?

**Answer:** 它们说明第二次记录**可能**纠错也**可能**引入错误。净正确只多 2/147≈1.36 pp；在成本 0.05 时净效用 −3.64 pp，区间跨零。验证筛选也未选出策略。  
**Evidence:** TG-09 · TG-10 · `history/utility.json`  
**Must NOT claim:** “复采已被证明有工业价值”或“复采永远无用”。  
**If challenged:** “有收益样本不等于策略可部署；筛选与区间才是决策证据。”

### Q12. Why is the 0.0136 break-even cost assumption-dependent?

**Answer:** 0.0136 来自点估计净正确提升 2/147，除以“每次额外接触”的归一化损失单位。真实工厂成本未测；换成本假设，效用符号会变。  
**Evidence:** TG-09 · sensitivity / utility definition  
**Must NOT claim:** “工业盈亏平衡阈值已标定”。  
**If challenged:** “这是分析情景参数，不是测得的人民币或节拍成本。”

---

## E. Practical deployment and Goertek relevance

### Q13. Have you deployed this on a Goertek line or robot?

**Answer:** 没有。拟议应用是样品初筛与人工复核。现有证据是记录数据研究与准备机软件演示；实体机器人/产线部署**未经评估**。  
**Evidence:** TG-01 · TG-13 · competitive report physical-deployment row  
**Must NOT claim:** 任何已完成歌尔产线集成或硬件联调成果。  
**If challenged:** “路线图里受控物理验证与试点仍是拟议步骤。”

### Q14. What remains unvalidated before industrial deployment?

**Answer:** 至少包括：独立物理试样确认、实测接触成本、受控物理复采、答辩机/投影环境、口述计时、以及试点上的 Macro-F1、selective risk、coverage、latency、人工复核率等——且我们**不预设目标值**。  
**Evidence:** WP6 checklist · WP8C readiness · P07 roadmap  
**Must NOT claim:** “软件通过就等于可上线”。  
**If challenged:** “软件可行性只是路线第 1 步；第 2–4 步待证据。”

### Q15. If live inference fails today, what are you still claiming?

**Answer:** 我们改用离线回放，并明确那是保存预测。科学结论仍来自锁定研究账本；演示失败不改变 NO_GO / NO_CANDIDATE / 区间跨零这些结果，也不制造部署成功。  
**Evidence:** TG-13 · WP3/WP5 fallback · recovery card  
**Must NOT claim:** “离线页等于现场推理刚刚算完”。  
**If challenged:** “标签会说 OFFLINE RECORDED REPLAY；我们按标签解释。”

---

## Quick drill set (4 minutes)

Priority order if time is short: **Q1, Q4, Q7, Q10, Q11, Q13**.

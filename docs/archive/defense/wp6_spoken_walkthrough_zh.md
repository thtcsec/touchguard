# WP6 · P06 中文口播与操作

**目标：50 秒（允许 45–55 秒）。** 从指向已记录输入的第一句话开始，到保存结果核对完毕。以下是排练节拍，尚未实测口播。P06 是拟用编号。本段可占原 P06 的前 50 秒，后续 Sparsh 历史案例按原流程另行标明来源。[P06 总流程](demo_timing.md) · [八分钟安排](presentation_outline.md) · [原中文讲稿](speaker_notes_zh.md)

**上台前：** 用守护启动器打开 live 页，预选 `0700000__p4__s1` 和 **50%**，保持 **Inspect decision** 折叠。另开增强离线 HTML 标签，预选同一序列和上限。现场推理前页面可显示保存结果。确认 live 标签后才讲现场结果。

| 累计时间 | 手上操作 | 逐字口播 | 应出现的状态 | 失败时 |
|---|---|---|---|---|
| 0–9 秒 | 指向 **Recorded tactile input**，按 **Run local inference**。 | “这段触觉图像来自 RCT 的记录。现在用本机 CPU 的帧均值模型重新计算。” | 显示 **Live software inference · recorded tactile input**。 | 5 秒未进入 live 模式，或出现 **Local inference unavailable**，直接打开预开的离线标签并用下方话术。 |
| 9–21 秒 | 展开 **Inspect decision**，先指向来源行，再指向类别和动作。 | “这是 CPU 的现场输出。塑料或橡胶排第一，但系统选择暂缓。” | **LIVE CPU INFERENCE ON RECORDED DATA · frame_mean**；**Plastic Rubber**；**ABSTAIN**。 | 若看不到来源，检查是否仍在 replay 或 Sparsh 视图。无法确认时切离线，不从旧画面念 live 数值。 |
| 21–34 秒 | 指向 **Severe-screen result**、**Estimated classification error** 和 **Assumed abstention cost**，停在后端理由上。 | “十六帧里没有一帧触发严重画质标记。后端仍然暂缓，因为估计误判风险超过了假设的暂缓成本。” | **0 of 16 frames flagged**；74.2%（显示取整）；0.6 loss units；后端原文 **Estimated classification error exceeds the assumed abstention cost.** | 若字段缺失或来源不符，停止念数字。切到已核验的增强回放并标明是保存值。 |
| 34–42 秒 | 勾选 **Human review requested**，保持 **ABSTAIN** 可见。 | “我给这条记录标记人工复核。原来的暂缓决定保留。” | 勾选成功；系统动作仍为 **ABSTAIN**。 | 控件不可用时确认是否进入 **SAVED SPARSH RESEARCH EVIDENCE**。若是，按 **Return to CPU decision**；仍不可用就跳过标记。 |
| 42–50 秒 | 点击 **Save review record**，核对 Edge 下载提示或 **Ctrl+J** 里的新 JSON。 | “这份本地记录保存了序列、模型来源、决策和人工复核标记。” | 新的 `touchguard-decision-receipt.v1.json`，或浏览器为同名文件加编号。 | 下载未确认时改说：“收据已显示，但本次未能确认文件保存。我用屏幕上的记录继续说明。” |

**切换离线时说：** “现场计算暂不可用。现在是离线回放，显示的是保存的 CPU 预测和决定。”确认收据显示 **OFFLINE RECORDED REPLAY · CPU saved predictions**。若只能打开原 WP5 备用页，照常展示回放并跳过收据和 JSON。

**50 秒结束后再切换 Sparsh：** “下面是 Sparsh 的研究记录，来源与刚才的 CPU 输出不同。”进入 **Saved research evidence · recorded Sparsh replay** 查看历史 rescue 和 harm。两案例在 CPU ledger 中均为 neutral。 [证据索引](evidence_index.md#model-and-episode-trace-for-p06)

0/16 是严重画质筛查的结果。0.6 是假设损失单位。上述讲法对应现有推理与新的记录功能，未提供精度增益、工业成本或现场实体复采的证据。 [实现与已执行检查](operator_decision_receipt_implementation.md#executed-checks) · [故障卡](wp6_demo_recovery_card.md)

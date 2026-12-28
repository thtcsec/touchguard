# WP4B / WP8C · P06 演示顺序

**前提：** [WP3 在准备机通过](demo_verification_wp3.md) · [WP5 本地发布](release_audit_wp5.md#demo-recovery-and-local-release-files) · [WP6 故障卡](wp6_demo_recovery_card.md)。  
答辩设备与口述彩排仍见 [WP6 硬件清单](wp6_hardware_validation.md)（venue **PENDING**）。

## 台前准备

1. 用 `.cache/wp5-20261208/Start-TouchGuard-Live.ps1` 打开主路径（默认 `http://127.0.0.1:18511`）。
2. 预开备用 A：`.cache/operator-receipt/TouchGuard-Offline-Replay-Receipt.html`。
3. 预开备用 B：`.cache/wp5-20261208/TouchGuard-Offline-Replay.html`。
4. 预选 `0700000__p4__s1`、**50%**；Inspect decision 先折叠。
5. 不要打开页面中的外部数据源链接。

## 正常路径 · 5:25–7:15

| 时间 | 操作 | 必说 |
|---|---|---|
| 5:25–5:34 | 点 **Run local inference**，等 live 标签 | “输入是 RCT 记录帧。现在用本机 CPU frame_mean **重新计算**。” |
| 5:34–5:46 | 确认 **Live software inference · recorded tactile input**；展开 **Inspect decision** | “这是 **LIVE CPU INFERENCE ON RECORDED DATA**。Plastic/Rubber，系统选择 **ABSTAIN**。” |
| 5:46–5:59 | 指向 0/16、74.18%、理由 | “0/16 只表示未触发严重画质筛查。**74.18% 是这一次接触的估计误分类风险，不是总体错误率。** 它超过假设暂缓成本 0.6。” |
| 5:59–6:15 | 勾 **Human review requested** → **Save review record**；确认本机 JSON | “标记人工复核并保存记录。”若未确认文件：用故障卡措辞。 |
| 6:15–6:25 | 点 **Saved replay** | “现在是保存回放。下面单独看 **SAVED SPARSH RESEARCH EVIDENCE**。” |
| 6:25–6:43 | Sparsh rescue：`0700000__p4__s1` → `0700000__p1__s1` | “这是 **Sparsh 历史账本**：首次纸/纸板，融合后塑料/橡胶。” |
| 6:43–7:01 | Sparsh harm：`0700330__p3__s3` → `0700330__p4__s3` | “另一条首次正确，融合后变错。两条都来自 Sparsh，不是 CPU 现场输出。” |
| 7:01–7:15 | 收束 | “回放是已有记录。NO_CANDIDATE 是验证策略筛选结论，不是说复采永远无用。” |

可选（时间够才说）：演示另含可复现 ACCEPT 例 `0700170__p3__s2`；主演示仍用 ABSTAIN。

## 失败切换

| 情况 | 动作 | 必说 |
|---|---|---|
| 5 秒未进入 live / 报错 | 切备用 A | “现场计算暂不可用。现在是 **OFFLINE RECORDED REPLAY**：已记录输入和保存的 CPU 预测。” |
| 备用 A 不可用 | 切备用 B；跳过收据 | 同上，并说明无收据导出 |
| 两页都不可用 | 跳过软件演示，口头引用 TG-09 / 截图 | “演示跳过；证据见已记录结果。” |

[50 秒口播](wp6_spoken_walkthrough_zh.md) · [排练计划](wp8c_rehearsal_plan.md)

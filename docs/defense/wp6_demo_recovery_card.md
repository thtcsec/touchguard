# TouchGuard · P06 演示故障卡

**开场前**　预开三个标签。主路径用守护启动器打开 `http://127.0.0.1:18511`。备份页用本机文件，均可离线打开。

| 顺序 | 路径（相对 defense worktree） |
|---|---|
| 主路径 | `.cache/wp5-20261208/Start-TouchGuard-Live.ps1` |
| 备用 A · 回放＋收据 | `.cache/operator-receipt/TouchGuard-Offline-Replay-Receipt.html` |
| 备用 B · 原 WP5 回放 | `.cache/wp5-20261208/TouchGuard-Offline-Replay.html` |

**主路径**　选 `0700000__p4__s1` 和 **50%** → **Run local inference** → 等 live 标签 → **Inspect decision**。CPU `frame_mean` 显示 **Plastic/Rubber · ABSTAIN · 0/16**。后端理由是估计误判风险超过假设的暂缓成本。勾 **Human review requested** → **Save review record** → 确认新文件。

**现场推理失败**　报错或等待超过 **5 秒**，直接切备用 A。确认 **OFFLINE RECORDED REPLAY · CPU saved predictions**，再查看收据。A 打不开就切备用 B，跳过收据和导出。两页都打不开则跳过演示，继续说明已有证据。

> “现场计算暂不可用。现在展示的是已记录的输入和保存的 CPU 预测。”

**下载失败**　先按 **Ctrl+J** 核对刚生成的 `touchguard-decision-receipt.v1.json`，包括浏览器自动加编号的同名文件。若找不到，且当前仍是同一有效 CPU 收据，重试一次。仍未确认就留在收据页继续。

> “收据已显示，但本次未能确认文件保存。我用屏幕上的记录继续说明。”

**来源速查**

- **CPU**：现场从记录帧重新计算，或查看 CPU 保存的回放。必须显示对应模式。
- **Sparsh**：单独的保存研究输出。两个历史案例的 **rescue / harm** 属于 Sparsh；在 CPU ledger 中均为 **neutral**。
- **人工复核**：操作员的标记。**0/16** 只表示未触发严重画质筛查。暂缓成本是分析假设。

[50 秒口播](wp6_spoken_walkthrough_zh.md) · [案例证据](evidence_index.md#model-and-episode-trace-for-p06)

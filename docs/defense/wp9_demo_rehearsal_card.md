# WP9 · P06 Demo Rehearsal Card（一页）

**主例：** `0700000__p4__s1` · **50%** · 期望 **Plastic/Rubber · ABSTAIN · 0/16 · ~74.18%**  
**Hard stop：** 失败后 **15 秒内**进不了可用离线页 → 跳过演示，口述已有证据。

---

## 开场前清单

| # | 检查 |
|---|---|
| 1 | 启动器：`.cache/wp5-20261208/Start-TouchGuard-Live.ps1` → `127.0.0.1:18511` |
| 2 | 备用 A：`.cache/operator-receipt/TouchGuard-Offline-Replay-Receipt.html` |
| 3 | 备用 B：`.cache/wp5-20261208/TouchGuard-Offline-Replay.html` |
| 4 | Owner RCT / manifest / `model.joblib` 可访问 |
| 5 | 预选序列与 50%；Inspect 折叠；无外链 |

---

## 点击顺序与期望状态

| 步 | 操作 | 期望 UI |
|---|---|---|
| 1 | **Run local inference** | `Live software inference · recorded tactile input` / **LIVE CPU ON RECORDED DATA** · `frame_mean` |
| 2 | **Inspect decision** | Plastic/Rubber · **ABSTAIN** · 估计误差 **74.18%**(可显示 74.2%) · 成本 **0.6** · **0 / 16** · 理由：估计误差超过暂缓成本 |
| 3 | 勾 **Human review requested** | 勾选保留 |
| 4 | **Save review record** | 下载/出现 `touchguard-decision-receipt.v1.json`（Ctrl+J） |
| 5 | **Saved replay** | **OFFLINE RECORDED REPLAY · CPU saved predictions** |
| 6 | Sparsh 面板 · rescue | **SAVED SPARSH RESEARCH EVIDENCE** · `0700000__p4__s1`→`0700000__p1__s1` |
| 7 | Sparsh 面板 · harm | `0700330__p3__s3`→`0700330__p4__s3` · 强调非 CPU |

可选：ACCEPT `0700170__p3__s2`（勿替换主路径）。

---

## 归因速查

| 模式 | 含义 |
|---|---|
| **CPU live** | 记录帧上**新鲜** `frame_mean` 推理 |
| **CPU replay** | **保存**的 CPU 预测 |
| **Sparsh** | **保存**研究账本；rescue/harm 属 Sparsh；同 ID 在 CPU 为 **neutral** |
| **0/16** | 仅严重画质筛查；≠分类正确 |
| **74.18%** | **单次接触**估计风险；≠总体错误率 |

---

## 收据 / JSON

打开导出文件，快速确认：`schema_version=1` · `operator_review_requested=true` · `input.sequence_id=0700000__p4__s1` · cap `0.5` · `decision` ABSTAIN · CPU model/selection 哈希存在。  
Live：可有帧文件名/哈希。Replay：episode ID；逐帧哈希可为 null。

下载未确认 → 说：“收据已显示，本次未能确认文件保存。”继续屏幕内容。

---

## 失败恢复

| 故障 | 动作 | 必说 |
|---|---|---|
| Live >5 s / 报错 | 切备用 A | “现场计算暂不可用。现在是离线回放：保存的 CPU 预测。” |
| 备用 A 失败 | 切备用 B | 同上；跳过收据 |
| 两页失败 / 15 s 无恢复 | **停止演示** | “演示跳过；证据见已记录结果。” |

**禁止：** 把离线页说成“刚刚现场算完”；用 CPU 第二接触按钮讲 Sparsh rescue/harm。

# WP4B · P06 已验证的演示顺序

**前提：** [WP3 在当前 Windows 主机通过](demo_verification_wp3.md)。P06 是拟用编号。操作顺序锁定用于排练，最终页码和答辩设备复验待完成。结果来源为[证据索引](evidence_index.md#model-and-episode-trace-for-p06)，主张为 TG-09、TG-13。

## 台前准备

预开本地 loopback 页面和一个离线 HTML 标签页。使用原有 CPU 模型和相同 RCT 输入。启动和备用文件见 [WP5 本地发布审计](release_audit_wp5.md#demo-recovery-and-local-release-files)。打开 devtools 或技术追踪仅用于预检，答辩画面保留模式标签。不要打开网页中的外部数据源链接。保留以下本机 fallback 文件：

`.cache/wp5-20261208/TouchGuard-Offline-Replay.html`

## 正常路径 · 5:25–7:15

| 时间 | 操作 | 提示语 |
|---|---|---|
| 5:25–5:43 | 在 50% 预算选 `0700000__p4__s1`，点 **Run local inference**，等模式变为 “Live software inference · recorded tactile input” 后再念结果。 | “这是 **LIVE CPU INFERENCE ON RECORDED DATA**。输入是已有的 RCT 记录帧，预测是此刻由本机 CPU frame-mean 模型计算。” |
| 5:43–6:02 | 指出 CPU 的 Plastic/Rubber 和 ABSTAIN，展示短追踪。 | “类别可显示，系统仍可暂缓接受。这里的模型指纹对应 CPU。” |
| 6:02–6:17 | 点 **Saved replay**，确认离线回放标签。指出独立的 **Saved Sparsh research comparison** 面板。 | “这是保存的结果。下面换到 **SAVED SPARSH RESEARCH EVIDENCE**，它有独立的模型和 ledger。” |
| 6:17–6:39 | 打开 **Saved research evidence · recorded Sparsh replay** 下的 **Recorded rescue and harm · source IDs**。讲 rescue `0700000__p4__s1` → `0700000__p1__s1`。 | “在 Sparsh 的这条历史回放中，首次误判为 Paper/Cardboard，融合后正确识别为 Plastic/Rubber。” |
| 6:39–7:01 | 在同一 Sparsh 面板讲 harm `0700330__p3__s3` → `0700330__p4__s3`，指向来源哈希。 | “另一条记录的首次 Plastic/Rubber 判断正确，但融合后改成 Paper/Cardboard，结果变错。” |
| 7:01–7:15 | 回到结果边界。 | “这两个是 **OFFLINE RECORDED REPLAY** 的历史案例。NO_CANDIDATE 是验证阶段的策略筛选结论。” |

两个示例在 CPU ledger 中均为 neutral。CPU 的 **Reveal second press** 使用 CPU ledger，可作为技术附录的另一个入口。正常路径直接到 Sparsh 独立面板。

## 失败切换

如本地服务器无法启动、页面报错，或点击后 5 秒仍未进入 live 模式，切换到预开的独立 HTML。不要继续朗读先前界面上的输出。开场说明：“本次现场推理不可用，现在切换到 **OFFLINE RECORDED REPLAY**，画面展示的是已记录输入和已保存的预测。”确认 **Run local inference** 隐藏。可以展示 CPU 的保存结果，再打开 Sparsh 历史面板讲同样两条记录。若备用浏览器文件也无法打开，口头引用 TG-09 的四类转移和区间，并明确跳过演示。

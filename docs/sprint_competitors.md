# Internal positioning · Team 71

Tsinghua's materials teaching center lists the fourth competition and describes
its industry problem-setting and student proposal format. Searches for the
supplied team numbers and exact Chinese titles did not locate an official
team-level technical source. In the matrix, every team title comes from the
briefing, and the strength and question columns are title-based hypotheses.
There are no comparable performance figures. [Tsinghua organizer listing](https://mselab.tsinghua.edu.cn/competitions)

| Team and briefing title | Verified public technical details | Potential strength inferred from title | Potential weakness to investigate | Unknown details | TouchGuard differentiation |
|---|---|---|---|---|---|
| 1299 自进化触觉认知基础模型 | None located | Broad transfer, updating a reusable tactile representation | Continual updates require evaluation of drift, forgetting and update cost | Encoder, pretraining data, adaptation mechanism, inference budget, and holdout protocol | May use an encoder as an input layer. Adds explicit reliability checks, cost-aware actions and paired intervention evidence. |
| 1106 GaN光电触觉芯片 | None located | A compact optoelectronic sensing path with interesting integration possibilities | Learned decisions depend on how repeatable signals remain after packaging and across contacts | Chip architecture, fabrication and validation stage, spatial resolution, latency, and data interface | Supplies a software evaluation and decision layer that can consume tactile evidence from a separately validated sensor. |
| 918 触觉基因组 | None located | A structured tactile descriptor or reference corpus could support reuse | A descriptor taxonomy needs independent-specimen consistency and evidence of task usefulness | Meaning of “genome,” descriptor definitions, data collection and downstream evaluations | Scores whether tactile evidence changes an actual accept, request or abstain decision. |
| 1194 感调一体化指腹 | None located | Combining fingertip sensing with controllable interaction could improve data collection | The coupled design raises a repeatability question across contact and actuation settings | Physical mechanism, controlled variables, feedback and hardware test results | Formalizes when additional evidence would justify a request and which outcomes count as harm. |
| 1321 可更换式机器人指尖 | None located | Modular fingertips could simplify service and enable task-specific configurations | Repeated swaps create a calibration and repeatability question | Attachment, interchangeability, contact geometry, sensing, and validation | Evaluates prediction reliability and traces the decision independently of the choice of fingertip mechanics. |

## Positioning statement

**TouchGuard is a tactile decision system that predicts a material, estimates how
much to trust the result, and evaluates whether one more contact earns its cost.**
Its distinguishing evidence is a catalog-disjoint evaluation, a validation
lock, a paired replay that counts both rescues and harms, and decisions with
traceable probabilities, quality observations, utility estimates and inputs.

Suggested spoken Chinese:

> TouchGuard 把触觉材料识别、置信度校准和复采决策连成一条可追溯流程。
> 我们在未见材料目录编号上评估识别，并用离线成对接触回放量化复采的收益、误判风险与成本。

Keep the competitor matrix internal. Present TouchGuard's research question,
protocol and results. A comparison of approaches can cite public papers and
the project's own data independently of the competitor titles.

# 证据源

采集 OKR 进展草稿证据时使用本参考。公司通用 skill 不预设某个部门、岗位或业务系统；搜索范围由线上 KR、用户 Memory、公司规则、领域规则和当前用户权限共同决定。

## 来源顺序

1. 先读取线上 Dingteam OKR 结构。线上 O/KR 和旧草稿不一致时，以线上为准。
2. 使用 Memory 作为线索索引：标题、文件夹、日期、项目别名、owner 和链接都只是线索，不是最终证据。
3. 在 DWS 已授权时，搜索当前用户可读范围内的钉钉文档/Wiki/知识库。不要把某个部门文件夹写成所有人的默认来源；只有 KR、Memory 或领域规则指向某文件夹时，才优先搜索它。
4. 邮箱和 OA 审批只在邮件主题、发收件人、审批类型或表单字段与 KR 相关时使用。搜到候选记录后，必须读取正文/完整实例和状态，不能只凭主题或列表摘要判定完成。
5. 合同/电子签、财务、招聘/人事、CRM、项目/工单、客服、产品数据/BI、研发/发布、培训/学习等业务系统，只在与 KR 相关且当前用户有权限时使用。
6. 日志、会议纪要、待办、聊天/DING、日历、问卷/表单、AI 搜问/通讯录、本地文件和代码仓库，只在与 KR 相关时使用。

## 来源类型与判定

| `sourceType` | 可用记录 | 常见证据类型 | 判定要点 |
|---|---|---|---|
| `mail` | 往来正文、回复确认、附件、验收通知 | `result` / `process` | 对方明确确认、验收或同意可支撑结果；仅已发送邮件通常只是过程 |
| `oa_approval` | 审批表单、状态、完成时间、意见、附件 | `result` / `process` / `gap` | 已通过可支撑结果；已发起/审批中是过程；驳回/撤销是缺口 |
| `contract_finance` | 签署、归档、履约、账款、回款、开票、对账 | `result` / `metric` | 草稿或审核中不等于已签署；金额和商业条款需脱敏 |
| `hr_recruiting` | 岗位、offer、入职、转正、人员覆盖 | `result` / `metric` / `process` | 已入职是结果；面试或 offer 沟通中是过程；候选人信息需脱敏 |
| `crm_sales` | 商机、签约、订单、回款、客户覆盖 | `result` / `metric` / `process` | 商机阶段是过程；签约、订单或到账是结果 |
| `project_ticket` | 任务、里程碑、工单、验收、关闭记录 | `result` / `process` / `metric` | 勾选完成不必然等于结果验收；必要时补充交付物或验收记录 |
| `bi_analytics` | 数量、比例、漏斗、活跃、覆盖、留存、Dashboard 值 | `metric` | 必须确认指标定义、分子、分母、数据日期与 KR 一致 |
| `dev_release` | PR、测试、部署、发布、缺陷关闭、上线验收 | `result` / `process` / `metric` | PR 合并或测试通过可能仍是过程；正式上线、验收或指标改善才是结果 |
| `meeting_message` | 会议纪要、聊天/DING、日历、决策、行动项 | `process` / `result` | 参会或发消息是过程；明确的决策、采用或验收确认可支撑结果 |
| `report_document` | 日报/周报/月报、文档、Wiki、表格、交付物、版本记录 | `result` / `process` / `metric` | 自述日志宜与主数据交叉验证；草稿是过程，已发布/验收交付物可作为结果 |
| `training_survey` | 参与、完成、考试、认证、问卷、满意度 | `result` / `metric` / `process` | 参与或出席不等于结果；完成、通过、认证或有明确样本量的指标可支撑结果 |
| `local_repo` | 本地文件、代码仓库、审计快照 | `result` / `process` | 只使用用户授权且与 KR 相关的材料；本地路径不能进入 Dingteam 可见文本 |

关键结果尽量交叉验证：用业务系统记录证明客观状态，再用邮件、审批意见、会议纪要或验收记录证明已确认。如果两个来源冲突，不得自行选择更有利的记录；标记为 `gap` 并在草稿中说明口径冲突。

## 建议记录的证据字段

证据条目优先记录：

- `type`：`result` / `metric` / `process` / `gap`。
- `sourceType`：上表中的来源类型。
- `summary`：脱敏后的事实摘要。
- `occurredAt`：事实发生或状态确认时间，用于判断季度归属。
- `status`：源系统的实际状态，例如 `approved`、`signed`、`paid`、`onboarded`、`released`、`accepted`、`pending`、`rejected`。
- `display` / `label` / `title`：管理者可读的证据标题。
- `url` 或 `path`：带权限链接或本地审计文件；必须遵守后文的呈现和脱敏规则。

## 周期边界

证据必须匹配目标 OKR 周期。填写 Q3 进展时，只能用 Q3 证据证明 Q3 本期完成；不能因为 Q3 证据不足，就用 Q2 文档、Q2 会议、Q2 自评或 Q2 系统记录充当 Q3 进展。

- 上一周期证据可以作为背景、基线、历史状态或“本期开始前已经存在”的证明，但不能算作本期完成。
- 只有 OKR 自身、公司规则或用户确认的特殊口径明确写了跨周期累计、延续项目、历史基线、上季度遗留纳入本期等属性时，才可以把跨周期证据纳入计算。
- 使用跨周期证据时，必须在 `calculationBasis` 或说明中拆开写清 `本期完成证据` 和 `历史/基线证据`。
- 没有清晰日期或周期归属的证据，不能直接当作目标周期证据；应标记为周期不明或证据缺口。

## 证据标签

- `result`: delivered artifact, launch, acceptance, adoption, completed list, closed issue, signed/paid state, onboarding.
- `metric`: numerator/denominator, count, conversion, rate, before/after, dashboard value.
- `process`: meeting, draft, alignment, planning, pending interview, todo, partial design.
- `gap`: no login, no permission, missing export, unclear denominator, contradictory source.

## 脱敏

可见 OKR 文字和生成截图不得包含薪资/期权金额、候选人姓名、私人联系方式、简历细节、员工绩效分、原始面试评价、个人评估细节、客户敏感商业条款或其他不适合管理者可见说明展示的信息。带权限控制的链接可以作为证据指针，但可见叙述必须保持抽象和安全。

## 管理者可见证据呈现

OKR 进展会被用户的管理者和协作者阅读，所以证据指针必须能在本机之外使用。

- 不要把 `/Users/...`、`/tmp/...`、`outputs/...` 或 `file://...` 这类本地路径粘贴进 Dingteam 可见进展说明。
- 如果截图是证据，先生成脱敏图片审计产物，再把图片本身粘贴或上传到 Dingteam 富文本/评论中。可见说明只写清图片标题，不显示本地路径。
- 如果钉钉、业务系统、Dingteam 或文档 URL 是证据，展示为命名富链接。链接标题要清晰说明来源，例如 `Q3 OKR文档`、`项目上线验收记录`、`客户回款Dashboard`、`招聘Dashboard脱敏快照`。
- 裸 URL 和本地路径只能保留在本地 JSON/Markdown 审计文件里，不进入管理者可见 OKR 文本。
- 图片无法内嵌或链接无法命名时，写明 `待补内嵌截图` 或 `待补可读链接`，并把它当作呈现缺口。

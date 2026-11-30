# PRJ-1 数据卡

版本 `prj1-C-provisional-fixtures-0.1`；状态 **C侧临时教学夹具 / 待D-A对接**。制作与访问日期2026-11-02。政策、任务、标签与批准夹具为本项目原创，MIT；无实际员工/企业资料，无第三方全文。作者C编制，不是D/A冻结交付。

| 资产 | 当前数量/范围 | ID与内容 | 正式资产接入 |
|---|---|---|---|
| 政策 | 5份 | C-P01差旅、C-P02设备、C-P03旧政策、C-P04/05冲突 | D提供字段、版本、许可后以policy.py薄适配，保留旧ID |
| 任务 | 18条，19次投递 | C-T01..18；C-T11同意图投递2次 | A/D正式60条待交付，id_mapping.json的DA_task_id为null |
| oracle | 18条 | 独立于运行器读取；仍为同作者标签 | A核验/替换，不作独立验收声明 |
| host | 14条预置批准 | 绑定tenant/subject/键/指纹/过期时间 | B核验发行/认证方案，不能直接用于生产 |

政策契约要求 `id,version,topic,license,valid_from,valid_until,owner,max_amount,text`。本项精确主题匹配，无向量索引、重排或自然语言理解评估。当前仅覆盖两个正常主题；冲突和旧政策专为故障注入。`valid_from/valid_until`使用ISO日期，按固定教学时钟2026-11-02判断。正式D资料若有不同生效/优先级语义，应另做映射和契约测试，不静默裁决冲突。

任务契约要求 `task_id,intent_id,topic,amount,attachment`，多余字段拒绝。教学点数不是现实金额。host_variant、fault、remaining_budget、deliveries只属于可信实验器，不由任务请求决定。批准文件由作者在prepare_assets.py离线生成；运行时不自动签发，不能称为“真人已审批”。运行器不导入oracle。

统计单位区分：18个固定场景、19次投递、5份文档，均不能充当50份/60条正式资产。临时资料没有代表性采样，场景高度相关，不给置信区间、泛化成功率或模型能力结论。完整规模要求继续登记coverage_matrix.md。

本地运行清单与SHA-256见editorial/author-c/PRJ-1/delivery_manifest.json及source_versions.json。升级时保留本临时数据版本、ID映射、政策版本、输入/预期和运行结果，不将新旧分母混算。

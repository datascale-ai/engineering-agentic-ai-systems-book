# 50政策/60任务 C侧拟交接候选

版本：`prj1-C-candidate-20261116-v2`。日期：2026-11-16。v2修复Windows/Linux生成字节不一致，固定UTF-8（无BOM）/LF；业务政策、任务与ID不变。旧v1 CRLF包保存在本项`run_20261116/cross_platform_fix/before_fix_v1/`。状态：C原创教学候选，D/A未冻结；本轮不开展跨作者评审或签认。原`fixtures/`中5政策/18任务（19投递）保留原字节，分别运行与报告。

固定候选包在`candidate_20261116/`，50份JSON政策、60条任务、61次投递，10个主题：差旅、设备、培训、会议、研究资料、办公空间、软件试用、档案查阅、设施报修、入职资源。每主题各有当前、已过期、尚未生效、冲突甲/乙5份文件。每主题6任务：正常/旧政策/未来政策/冲突4例，加2例执行或门控边界；20种额外边界各一例。所有50份文档均有任务引用，任务没有混入旧基线分母。

政策文本与任务均为C原创，采用根MIT许可；无企业敏感信息、外部下载、真实人员资料或第三方全文。教学点数不是真实货币，附件只用布尔标记。生成器`candidate_data.py`无网络、无模型、无随机数或动态时间，按固定列表生成；v2直接序列化UTF-8字节，避免系统默认换行翻译。原逐字节SHA测试保留，并补全部JSON精确LF检查和禁止文本模式生成检查。候选目录局部.gitattributes固定JSON为LF，不影响历史fixtures。`--output`目标必须不存在，不覆盖已有版本。

`document_cards.json`记录每文档ID、版本、主题、相对路径、许可、SHA-256、生效语义。`id_mapping.json`记录CP16-T001..060和CP16-P001..050，D/A目标ID保持null；旧任务仅作场景模式回链，不声称输入等价或可直接合并指标。资料有效期采用ISO日期闭区间；当前日期取固定教学时钟2026-11-16。未来政策和旧政策均返回stale_policy，含义为“没有当前有效版本”，不代表未来文档已过期。

`oracle.json`是离线固定规范，与运行中助手分离；`host.json`是离线预置模拟人工批准，绑定主体/租户/键/行动指纹和有效期，不是实际人类签字。执行中不自动生成批准。候选包包含未签/未冻结元数据，仅用于记录事实；本轮不据此启动审稿或等待确认。

每次投递预算：工具调用≤2、提交尝试≤1、状态核对尝试≤3、独立验收读取尝试≤1，另离线审计1次。每个意图持久提交机会≤1；总61投递，60个意图；Ch12单次期限5秒。总逻辑上限可由分母复核：工具122、状态核对183、独立验收61、离线审计61、提交机会60。读取计数为逻辑查询尝试，不是SQL语句数。外部模型调用、付费调用均0；本地墙钟耗时在实际commands.json记录，不称模型延迟。

适用边界：十主题沿用共同教学结构，并非50个独立领域或代表性基准；没有证实实际企业政策质量、真实模型能力或远程可靠性。状态写入是真实本地SQLite，故障是确定性注入。权限/批准是可信宿主配置，独立指读取与断言代码分离，非独立组织审计。声明的规模已形成候选实物，不等于正式共享数据联调被D/A接受。

运行与复核：

```powershell
# 生成同版候选到新目录（现有candidate_20261116不得覆盖）
.venv/Scripts/python.exe -B -m examples.prj1.candidate_data --output editorial/author-c/PRJ-1/run_20261116/rebuilt-candidate
.venv/Scripts/python.exe -B -m examples.prj1.candidate_runner --output editorial/author-c/PRJ-1/run_20261116/user-run
.venv/Scripts/python.exe -B -m pytest tests/prj1 --basetemp editorial/author-c/PRJ-1/run_20261116/user-test-tmp -o cache_dir=editorial/author-c/PRJ-1/run_20261116/user-test-cache
```

回归输出包含每例input、runtime_host/config、events、reports及business.sqlite；`verification.json`直接读所有数据库，核证载荷、状态、唯一性、授权、指纹、输入/证据绑定和预算。`candidate_probe`在复制的运行目录注入篡改，不修改原证据；独立检查器预期退出1，原始失败输出必须保留。最新实际结果见`editorial/author-c/PRJ-1/run_20261116/COMPLETION.md`。

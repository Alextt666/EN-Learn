"""Seed modules from the study plan.

- `seed_if_empty`: first run, creates the module roadmap and all chunks.
- `seed_missing_chunks`: fills modules that exist but have zero chunks
  (databases seeded before a module's content was written).
"""

from .db import db, now_iso
import json

from .materials import MATERIAL_SCRIPTS, QUIZZES

MODULES = [
    {
        "code": "G1",
        "domain": "通用职场",
        "title": "自我介绍与介绍岗位/项目",
        "week_no": 1,
        "goal": "能用自己的真实经历在 60 秒内说清“我是谁、我做什么、我的项目在做什么”，并在对方追问时补充细节",
        "material_title": "你的 60 秒英文自我介绍（范本音频）",
        "material_note": "按你的简历写的范本：前端工程师 / 魔剪桌面编辑器 / AI 创作产品；先盲听，再跟读模仿，最后替换成你自己的数字。",
        "roleplay_prompt": "面试官或新同事问你“简单介绍一下你自己”——用上 3 个以上本周语块，60 秒内说清你是谁、做什么、代表项目。",
        "speaking_prompt": "用 60 秒介绍你自己和你的代表项目（魔剪桌面编辑器）",
        "writing_prompt": "给新合作的同事发一条英文 IM：自我介绍 + 你负责的项目 + 一句“有需要随时找我”。",
        "chunks": [
            ("I'm a frontend engineer with about six years of experience.", "我是有大约六年经验的前端工程师", "开场一句话定位"),
            ("I'm currently at Lingyizhihe, also known as Chuangliang, working on Magic Cut.", "我目前在零一智合（创量）做魔剪", "公司名后补一句解释，听的人更好记"),
            ("I mostly work on Electron desktop apps and AI-powered creation tools.", "我主要做 Electron 桌面应用和 AI 创作工具", "说核心方向"),
            ("Magic Cut is a desktop video editor for short dramas and ad creatives.", "魔剪是一款面向短剧和广告素材的桌面视频编辑器", "引到代表项目"),
            ("It's an Electron app that helps creators edit, preview and export videos in batches.", "这是一个帮创作者批量编辑、预览和导出视频的 Electron 应用", "一句话讲清项目价值"),
            ("My role is to build the core editing interactions and keep the timeline smooth.", "我负责核心编辑交互，并保证时间轴流畅", "职责 + 亮点"),
            ("The tricky part is keeping performance and memory under control with hundreds of assets.", "难点在于素材有几百个时，要把性能和内存控制住", "展示专业度，也是好话题"),
            ("I also write supporting Go and PHP services, so I can debug across the client and the backend.", "我也写配套的 Go/PHP 接口，能跨客户端和服务端排查问题", "差异化优势"),
            ("I'm also working on AI features like video generation and speech-to-text workflows.", "我也在做视频生成、语音识别这类 AI 功能", "引到 AI 方向"),
            ("Happy to go into more detail if that's useful.", "需要的话我可以展开讲", "收尾并把球抛回去"),
            ("Could you tell me a bit about your team and what you're working on?", "能介绍一下你们团队在做什么吗", "反问，延续对话"),
        ],
    },
    {
        "code": "G2",
        "domain": "通用职场",
        "title": "会议表态、进度同步与约时间",
        "week_no": 2,
        "goal": "能在站会/例会里简洁表态、同步进度、提出阻塞并约到时间",
        "material_title": "魔剪站会：进度同步与阻塞（范本音频）",
        "material_note": "围绕时间轴重构、批量导出和 Windows 文件锁；留意进度、阻塞、约时间三类表达。",
        "roleplay_prompt": "站会：向团队同步进展、提出一个阻塞并请求协助。",
        "speaking_prompt": "用 60 秒汇报本周进展和一个阻塞",
        "writing_prompt": "给团队发一条进度同步 IM：完成什么、卡在哪、需要谁配合。",
                "chunks": [
            ("Quick update from my side.", "我这边快速同步一下", "站会开场"),
            ("I've finished the timeline refactor, and I'm now working on batch export.", "我完成了时间轴重构，现在在做批量导出", "进度句式"),
            ("I'm blocked on the Windows file lock issue until the native team replies.", "Windows 文件锁问题卡住了，要等原生团队回复", "提阻塞"),
            ("Could you help me unblock the MCE export test environment?", "能帮我协调一下 MCE 导出测试环境吗", "请求协助"),
            ("I'm on track to finish by Thursday.", "我预计周四前能完成", "给时间点"),
            ("That's a fair point, but I see it a bit differently.", "有道理，但我看法略有不同", "礼貌表态"),
            ("I'd like to add one thing here.", "我想补充一点", "插话"),
            ("Let's take the memory issue offline.", "内存问题我们线下再聊", "避免跑题"),
            ("Does Thursday at three work for you?", "周四三点你方便吗", "约时间"),
            ("Let me follow up with you after the meeting.", "会后我找你跟进", "收尾"),
        ],
    },
    {
        "code": "S1",
        "domain": "软件工程",
        "title": "需求澄清与提问",
        "week_no": 3,
        "goal": "能复述需求、识别歧义、提出高质量澄清问题",
        "material_title": "需求澄清：批量导出多集（范本音频）",
        "material_note": "产品经理提了一个模糊的批量导出需求；留意复述、澄清范围、确认验收标准。",
        "roleplay_prompt": "产品经理给了一个模糊需求，你逐条确认范围、验收标准和优先级。",
        "speaking_prompt": "用 60 秒复述一个需求并提 3 个澄清问题",
        "writing_prompt": "写一封需求澄清邮件，列出 3 个待确认问题。",
                "chunks": [
            ("Just to make sure I understand correctly, you're saying we need batch export for multiple episodes.", "我确认一下，你的意思是需要多集批量导出", "复述确认"),
            ("Could you clarify what you mean by 'one-click batch'?", "能解释一下你说的“一键批量”具体指什么吗", "澄清歧义"),
            ("What's the scope of this — does it include preview and export, or just export?", "范围是什么——包括预览和导出，还是只导出", "确认范围"),
            ("What does success look like for this?", "怎么算做成？验收标准是什么？", "验收标准"),
            ("Is this a must-have for launch, or can it wait for the next version?", "这是上线必须的，还是可以放到下个版本？", "确认优先级"),
            ("What problem are we trying to solve here?", "我们要解决的核心问题是什么？", "回到本质"),
            ("Do we have any existing data or docs on this?", "这个有现成的数据或文档吗？", "找依据"),
            ("Let me play that back to you.", "我复述一遍给你听", "确认理解"),
            ("I'll write up the open questions and share them.", "我把待确认的问题整理出来发大家", "收尾"),
            ("Who else should be in the loop on this?", "这个还需要同步给谁？", "确认干系人"),
        ],
    },
    {
        "code": "S2",
        "domain": "软件工程",
        "title": "技术方案与取舍",
        "week_no": 4,
        "goal": "能用优缺点、代价、风险的语言讨论方案选型",
        "material_title": "技术方案评审：导出放主进程还是独立进程（范本音频）",
        "material_note": "对比主进程导出、独立进程导出和 Web 版；留意 trade-off、downside、risk 表达。",
        "roleplay_prompt": "评审会上被问“为什么不选另一个方案”，用取舍语言回应。",
        "speaking_prompt": "用 60 秒说明两个方案的取舍",
        "writing_prompt": "写 3 句方案对比：优点 / 代价 / 建议。",
                "chunks": [
            ("There are two options here, and each has trade-offs.", "这里有两个方案，各有取舍", "开场"),
            ("The upside is ___ , but the downside is ___ .", "好处是 ___，代价是 ___", "核心句式"),
            ("Running it in a separate process is safer, but it adds IPC overhead.", "放到独立进程更安全，但会增加进程间通信开销", "对比"),
            ("A web version is easier to update, but it can't access local files as freely.", "Web 版更新更容易，但访问本地文件没这么自由", "对比"),
            ("The main risk is memory pressure during large exports.", "主要风险是大批量导出时的内存压力", "说风险"),
            ("My recommendation would be ___ , because ___ .", "我建议 ___，因为 ___", "给建议"),
            ("I'd go with a worker pool unless the project size stays small.", "我倾向用 worker 池，除非项目规模一直很小", "有条件推荐"),
            ("What's the cost of getting this wrong?", "做错了代价有多大？", "评估风险"),
            ("Could we start with a prototype and revisit later?", "能不能先做个原型，以后再评估？", "渐进方案"),
            ("Let's validate that assumption before we commit.", "定之前先验证这个假设", "收尾"),
        ],
    },
    {
        "code": "S3",
        "domain": "软件工程",
        "title": "Bug 汇报、排期与延期沟通",
        "week_no": 5,
        "goal": "能清晰汇报问题、影响范围和排期风险",
        "material_title": "Bug 汇报：中文文件名导出失败（范本音频）",
        "material_note": "现象—影响—当前处理—ETA—延期选项；留意 root cause、push the release。",
        "roleplay_prompt": "向负责人汇报线上问题：现象、影响范围、当前处理、预计恢复时间。",
        "speaking_prompt": "用 60 秒汇报一个 Bug 和延期风险",
        "writing_prompt": "写一条事故进展更新：现状、影响、下一步、ETA。",
                "chunks": [
            ("We're seeing an issue where export fails when the file name contains Chinese characters.", "我们遇到一个问题：文件名含中文时导出失败", "描述现象"),
            ("It affects about ___ % of Windows users.", "影响大约 ___% 的 Windows 用户", "影响范围"),
            ("It started after the last desktop release.", "是在上一次桌面端发布之后开始的", "时间线"),
            ("I've reproduced it on Windows 11.", "我在 Windows 11 上复现了", "复现"),
            ("We're looking into it right now.", "我们正在排查", "当前处理"),
            ("We'll have an update in thirty minutes.", "我们 30 分钟后给更新", "给更新节奏"),
            ("We expect to have it fixed by ___ .", "预计 ___ 前修复", "ETA"),
            ("The root cause was a file lock left by the download task.", "根因是下载任务留下的文件锁", "复盘"),
            ("This will push the release by about one day.", "这会让发布推迟大约一天", "延期沟通"),
            ("We can hit the date if we drop the new preset feature.", "如果砍掉新的预设功能，我们能按期交付", "给选项"),
        ],
    },
    {
        "code": "A1",
        "domain": "AI",
        "title": "模型能力与局限",
        "week_no": 6,
        "goal": "能用非夸张的语言讨论模型能力、局限与适用场景",
        "material_title": "AI 能力边界：高光识别模型（范本音频）",
        "material_note": "高光识别、ASR、视频生成的能力和局限；留意 good at / struggles with / human in the loop。",
        "roleplay_prompt": "向非技术同事解释模型能做什么、不能做什么、需要什么保障。",
        "speaking_prompt": "用 60 秒说明一个模型的适用边界",
        "writing_prompt": "写一段模型选型建议：场景、能力、局限、建议。",
                "chunks": [
            ("The model is good at ___ , but it struggles with ___ .", "这个模型擅长 ___，但不擅长 ___", "说边界"),
            ("The highlight model works well on dialogue scenes, but breaks down on fast cuts.", "高光识别模型对对话场景效果好，但快切镜头会失效", "条件边界"),
            ("It can generate a first draft, but it can't guarantee brand safety on its own.", "它能生成初稿，但不能独立保证品牌安全", "能力范围"),
            ("I wouldn't rely on it for ___ without a check.", "___ 这种场景我不会不加校验就依赖它", "风险提示"),
            ("It tends to miss context when the subtitle is short.", "字幕短的时候它往往会漏掉上下文", "典型失效"),
            ("In our tests, it got about ___ % of highlights right.", "测试里它选对的高光点大约占 ___%", "用数据说话"),
            ("That's still a research problem, not a product feature.", "这还是研究问题，不是能直接上的产品功能", "管理预期"),
            ("For simple cuts, a rule-based approach might be enough.", "简单剪辑用规则方案可能就够了", "降级方案"),
            ("We'd need a human in the loop for final review.", "最终审核需要人工把关", "保障措施"),
            ("Let me show you a quick example from the last episode.", "我拿上一集举个简单的例子", "演示"),
        ],
    },
    {
        "code": "A2",
        "domain": "AI",
        "title": "数据、评测指标与部署成本",
        "week_no": 7,
        "goal": "能讨论数据质量、评测指标、上线门槛、部署与推理成本",
        "material_title": "评测与成本：高光识别模型（范本音频）",
        "material_note": "指标、标注数据量、上线门槛、延迟与单次成本；留意 latency、launch bar、bottleneck。",
        "roleplay_prompt": "讨论评测方案：指标、数据集、上线门槛、推理成本。",
        "speaking_prompt": "用 60 秒说明评测指标和成本考虑",
        "writing_prompt": "写 3 句评测结论：指标、结果、是否达标。",
                "chunks": [
            ("We're tracking ___ and ___ as our main metrics.", "我们主要看 ___ 和 ___ 两个指标", "说指标"),
            ("The benchmark score improved by ___ points.", "基准分数提升了 ___ 分", "结果"),
            ("That looks good on paper, but it doesn't reflect real usage.", "纸面上不错，但不反映真实使用", "警惕离线指标"),
            ("We need a labeled dataset of at least ___ examples.", "至少需要 ___ 条标注数据", "数据量"),
            ("Let's set a launch bar of ___ % accuracy on the eval set.", "把上线门槛定在评测集 ___% 准确率", "上线门槛"),
            ("Latency is around ___ seconds per video.", "单个视频的耗时大约 ___ 秒", "延迟"),
            ("The cost works out to about ___ per thousand calls.", "成本大约是每千次调用 ___", "成本"),
            ("Can we cache the results to cut costs?", "能不能缓存结果来降成本？", "降本"),
            ("The data quality is the bottleneck here.", "瓶颈在数据质量上", "指出瓶颈"),
            ("We should re-run the eval before we ship.", "上线前要重跑一次评测", "流程"),
        ],
    },
    {
        "code": "H1",
        "domain": "硬件",
        "title": "规格书、打样与样品确认",
        "week_no": 8,
        "goal": "能确认规格、提出技术问题、明确交付物",
        "material_title": "硬件规格 / 打样沟通相关英文视频或会议片段（1–2 分钟）",
        "material_note": "留意 spec、sample、dimension、power consumption、deliverable 等表达。",
        "roleplay_prompt": "和供应商或硬件同事确认规格书：尺寸、功耗、接口、交付物。",
        "speaking_prompt": "用 60 秒确认一份规格并提问",
        "writing_prompt": "写邮件确认规格要点和待确认项。",
        "chunks": [
            ("Let me confirm the specs before we move forward.", "推进之前我先确认一下规格", "开场"),
            ("The dimensions are ___ by ___ by ___ millimeters.", "尺寸是 ___ × ___ × ___ 毫米", "尺寸"),
            ("Power consumption should stay under ___ watts.", "功耗要控制在 ___ 瓦以内", "功耗"),
            ("It needs to support ___ and ___ interfaces.", "需要支持 ___ 和 ___ 接口", "接口"),
            ("Could you send us the latest spec sheet?", "能发一下最新的规格书吗？", "要文档"),
            ("What's included in the first sample?", "首批样品包含什么？", "交付物"),
            ("Can you confirm the lead time for the sample?", "能确认一下样品的交期吗？", "打样周期"),
            ("We need the sample by ___ to stay on schedule.", "为了不拖进度，___ 前要拿到样品", "时间要求"),
            ("Please flag any deviations from the spec.", "和规格有出入的地方请标出来", "偏差"),
            ("Once the sample passes testing, we'll move to mass production.", "样品测试通过后我们就转量产", "下一步"),
        ],
    },
    {
        "code": "H2",
        "domain": "硬件",
        "title": "供应商沟通、测试问题与量产异常",
        "week_no": 9,
        "goal": "能描述测试/量产问题并推动对方给出原因和纠正措施",
        "material_title": "供应商沟通 / 质量异常处理英文片段（1–2 分钟）",
        "material_note": "留意 root cause、corrective action、batch、deadline 等表达。",
        "roleplay_prompt": "量产出现异常：描述现象、数量、影响，要求对方给原因和纠正措施。",
        "speaking_prompt": "用 60 秒描述一个异常和需要对方做的事",
        "writing_prompt": "写一封异常通报：现象、影响、要求、期限。",
        "chunks": [
            ("We found an issue during testing on ___ units.", "测试中发现 ___ 台有问题", "现象 + 数量"),
            ("About ___ % of the batch failed the ___ test.", "这批大约 ___% 没通过 ___ 测试", "不良率"),
            ("This doesn't meet our acceptance criteria.", "这不符合我们的验收标准", "定性"),
            ("What's the root cause of this issue?", "这个问题的根因是什么？", "追原因"),
            ("What corrective actions are you taking?", "你们在采取什么纠正措施？", "要措施"),
            ("Please send us an 8D report by ___ .", "请在 ___ 前发 8D 报告", "要求 + 期限"),
            ("We need to hold the shipment until this is resolved.", "问题解决前我们要暂缓出货", "施压"),
            ("Can you replace the defective units?", "不良品能更换吗？", "换货"),
            ("Let's schedule a call to walk through the findings.", "我们约个会过一遍发现的问题", "约会议"),
            ("We need a clear timeline for the fix.", "修复需要一个明确的时间表", "要时间表"),
        ],
    },
    {
        "code": "N1",
        "domain": "商务谈判",
        "title": "价格与折扣",
        "week_no": 10,
        "goal": "能守住价格、回应压价、用条件换让步",
        "material_title": "价格谈判 / 销售对话英文片段（1–2 分钟）",
        "material_note": "留意“If you can…, we can…”这类条件交换句型。",
        "roleplay_prompt": "对方要求降价 15%，你守住价格并提出条件交换。",
        "speaking_prompt": "用 60 秒回应一次压价并守住立场",
        "writing_prompt": "写一封报价跟进邮件：重申价值、条件、有效期。",
        "chunks": [
            ("I appreciate the interest, but we can't go that low.", "理解你的兴趣，但这个价我们做不了", "守住价格"),
            ("That's below our cost, to be honest.", "说实话，那已经低于我们的成本了", "底线"),
            ("How did you arrive at that number?", "这个数字你们是怎么算出来的？", "反问"),
            ("If you can commit to ___ , we can offer ___ .", "如果你们能承诺 ___，我们可以给 ___", "条件交换"),
            ("We can offer a discount if you increase the order volume.", "如果增加订单量，我们可以给折扣", "量换价"),
            ("That's the best we can do on price.", "价格上这已经是我们的极限了", "封口"),
            ("Instead of cutting the price, we could add ___ .", "与其降价，不如我们加送 ___", "换筹码"),
            ("Let me check with my team and get back to you.", "我跟团队确认一下再回复你", "缓冲"),
            ("Our offer is valid until ___ .", "我们的报价有效期到 ___", "期限"),
            ("I think we're close — let's find a middle ground.", "我觉得快谈拢了，找个中间点吧", "收尾"),
        ],
    },
    {
        "code": "N2",
        "domain": "商务谈判",
        "title": "交期与付款条件",
        "week_no": 11,
        "goal": "能谈交期、账期、付款节点并做交换",
        "material_title": "合同 / 订单条款谈判英文片段（1–2 分钟）",
        "material_note": "留意 lead time、payment terms、deposit、milestone 等表达。",
        "roleplay_prompt": "对方要求提前交期或延长账期，你提出交换条件。",
        "speaking_prompt": "用 60 秒提出交期/付款条件的交换",
        "writing_prompt": "写邮件确认交期与付款条件。",
        "chunks": [
            ("What's your required delivery date?", "你们要求什么时候交货？", "问需求"),
            ("Our standard lead time is ___ weeks.", "我们标准交期是 ___ 周", "给标准"),
            ("We can shorten it to ___ weeks if we expedite.", "加急的话可以缩短到 ___ 周", "给选项"),
            ("The earliest we can ship is ___ .", "最早 ___ 能发货", "交期底线"),
            ("Our standard payment terms are ___ days net.", "我们标准账期是 ___ 天", "付款条件"),
            ("We'd need a ___ % deposit upfront.", "需要预付 ___% 定金", "定金"),
            ("If you can pay ___ % upfront, we can hold the price.", "如果预付 ___%，我们可以维持价格", "交换"),
            ("Can we split the payment into milestones?", "能不能按里程碑分期付款？", "分期"),
            ("What if we pay earlier in exchange for a longer warranty?", "如果我们提前付款，能换更长的质保吗？", "交换"),
            ("Let's put the agreed terms in writing.", "把谈好的条件写下来", "落纸面"),
        ],
    },
    {
        "code": "N3",
        "domain": "商务谈判",
        "title": "合同条款与异议处理",
        "week_no": 13,
        "goal": "能提出条款异议、解释风险、给替代措辞",
        "material_title": "合同条款讨论英文片段（1–2 分钟）",
        "material_note": "留意 liability、indemnity、warranty、we'd propose 等表达。",
        "roleplay_prompt": "对方提出苛刻条款（责任上限、违约、验收标准），你提出修改。",
        "speaking_prompt": "用 60 秒说明你对一条合同条款的异议",
        "writing_prompt": "写 3 句条款修改意见：原文、风险、建议措辞。",
        "chunks": [
            ("We have some concerns about clause ___ .", "我们对第 ___ 条有顾虑", "提异议"),
            ("Could you walk us through this clause?", "能给我们解释一下这条吗？", "要求解释"),
            ("As written, this puts too much risk on our side.", "按现在的写法，风险过多压在我们这边", "说风险"),
            ("We'd propose changing it to ___ .", "我们建议改成 ___", "给替代措辞"),
            ("Can we cap our liability at ___ ?", "能把我们的责任上限设为 ___ 吗？", "责任上限"),
            ("We need a clearer definition of ___ .", "___ 需要一个更清晰的定义", "定义"),
            ("That's a deal-breaker for us.", "这条对我们来说没法接受", "红线"),
            ("What's your flexibility on this point?", "这点上你们有多大余地？", "探底"),
            ("Our legal team will need to review this.", "我们的法务需要审一下", "缓冲"),
            ("Let's mark this as open and come back to it.", "这条先标为待定，回头再谈", "搁置"),
        ],
    },
    {
        "code": "N4",
        "domain": "商务谈判",
        "title": "让步交换、条件挂钩与收尾",
        "week_no": 14,
        "goal": "能条件挂钩、控制让步节奏、总结收尾并写纪要",
        "material_title": "完整谈判对话或谈判教学片段（1–2 分钟）",
        "material_note": "留意“in exchange for / on the condition that / let me recap”等表达。",
        "roleplay_prompt": "综合谈判：在价格、交期、付款之间做让步交换并收尾。",
        "speaking_prompt": "用 60 秒总结一次谈判结果和下一步",
        "writing_prompt": "写会议纪要：达成共识、未决事项、下一步负责人和时间。",
        "chunks": [
            ("We can accept that, provided that ___ .", "我们可以接受，前提是 ___", "条件挂钩"),
            ("In exchange for ___ , we'd need ___ .", "作为 ___ 的交换，我们需要 ___", "交换"),
            ("We're willing to move on ___ , but not on ___ .", "___ 我们可以让，但 ___ 不行", "划边界"),
            ("That's our final offer.", "这是我们的最终报价", "封口"),
            ("Let me make sure I have this right.", "我确认一下我理解得对不对", "总结前"),
            ("So we've agreed on ___ , ___ and ___ .", "那么我们达成了 ___、___ 和 ___", "总结共识"),
            ("The remaining open item is ___ .", "剩下的未决项是 ___", "未决"),
            ("Who will own ___ , and by when?", "___ 由谁负责，什么时候完成？", "行动项"),
            ("I'll send over a summary by end of day.", "我今天下班前把纪要发出来", "纪要"),
            ("It's been a productive discussion — thanks for your flexibility.", "谈得很有成效，感谢你们的灵活配合", "收尾"),
        ],
    },
]


def _insert_chunks(conn, module_id: int, chunks, now: str) -> None:
    for pos, (en, zh, tip) in enumerate(chunks):
        conn.execute(
            "INSERT INTO chunks(module_id, position, en, zh, tip, created_at) VALUES(?,?,?,?,?,?)",
            (module_id, pos, en, zh, tip, now),
        )


def seed_if_empty() -> None:
    with db() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM modules").fetchone()["n"]
        if count:
            return
        now = now_iso()
        for idx, mod in enumerate(MODULES):
            status = "active" if idx == 0 else "planned"
            cur = conn.execute(
                """INSERT INTO modules(code, domain, title, goal, week_no, status,
                       material_title, material_note, material_text, quiz_json,
                       speaking_prompt, writing_prompt, roleplay_prompt, created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    mod["code"],
                    mod["domain"],
                    mod["title"],
                    mod["goal"],
                    mod["week_no"],
                    status,
                    mod["material_title"],
                    mod["material_note"],
                    MATERIAL_SCRIPTS.get(mod["code"], ""),
                    json.dumps(QUIZZES.get(mod["code"], []), ensure_ascii=False),
                    mod["speaking_prompt"],
                    mod["writing_prompt"],
                    mod["roleplay_prompt"],
                    now,
                ),
            )
            _insert_chunks(conn, cur.lastrowid, mod["chunks"], now)


def fill_material_scripts() -> int:
    """Fill material_text for modules that don't have a script yet (existing DBs)."""
    updated = 0
    with db() as conn:
        for code, text in MATERIAL_SCRIPTS.items():
            cur = conn.execute(
                "UPDATE modules SET material_text = ? WHERE code = ? "
                "AND (material_text IS NULL OR material_text = '')",
                (text, code),
            )
            updated += cur.rowcount
    return updated


def seed_missing_chunks() -> None:
    """Fill modules that exist in the DB but have no chunks at all."""
    with db() as conn:
        now = now_iso()
        for mod in MODULES:
            if not mod["chunks"]:
                continue
            row = conn.execute("SELECT id FROM modules WHERE code = ?", (mod["code"],)).fetchone()
            if not row:
                continue
            count = conn.execute(
                "SELECT COUNT(*) AS n FROM chunks WHERE module_id = ?", (row["id"],)
            ).fetchone()["n"]
            if count == 0:
                _insert_chunks(conn, row["id"], mod["chunks"], now)

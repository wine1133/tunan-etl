from __future__ import annotations

import json

from .auth import hash_password
from .database import get_conn, json_dump, utcnow
from .services.documents import ingest_structured_document
from .services.rag import graph_context, hybrid_retrieve


SEED_DOCUMENTS = [
    {
        "kb": "设备运维知识库",
        "name": "离心泵检修与故障诊断手册",
        "filename": "centrifugal-pump-handbook.md",
        "summary": "覆盖离心泵结构、日常点检阈值、常见故障诊断与停机检修安全要求。",
        "pages": [
            {
                "page": 1,
                "content": "离心泵结构与工作原理",
                "elements": [
                    {"type": "text", "title": "设备结构与驱动链", "content": "离心泵由泵体、叶轮、机械密封、轴承和联轴器组成，电机通过联轴器驱动泵轴旋转。叶轮旋转把机械能转换为液体能量，泵体引导液体从入口流向出口。机械密封用于防止泵轴与泵体之间的介质泄漏，轴承负责支撑转轴并承受径向和轴向载荷。"},
                    {"type": "text", "title": "结构与异常对应关系", "content": "异常噪声和振动常与轴承磨损、联轴器偏心或气蚀有关。机械密封失效会造成可见泄漏，入口压力不足可能引起气蚀。检修前必须确认泵体已经停机、泄压并执行断电挂牌。"},
                ],
            },
            {
                "page": 2,
                "content": "日常点检与运行阈值",
                "elements": [
                    {"type": "text", "title": "每班点检项目", "content": "每班应点检出口压力、电流、轴承温度、振动速度、油位和密封泄漏情况。点检记录必须与设备位号和运行时间对应，发现异常趋势时缩短巡检周期。"},
                    {"type": "table", "title": "离心泵运行参数阈值", "content": "| 点检项目 | 正常范围 | 异常处置 |\n| --- | --- | --- |\n| 轴承温度 | 不超过75℃ | 超过75℃时停机检查轴承润滑与对中 |\n| 振动速度 | 不超过4.5 mm/s | 超过4.5 mm/s时检查联轴器、叶轮和轴承 |\n| 出口压力 | 额定值的90%—110% | 持续压力不足时检查入口堵塞与气蚀 |\n| 电机电流 | 不超过额定电流 | 电流异常时检查叶轮卡涩和电机负载 |"},
                    {"type": "text", "title": "润滑与紧固", "content": "润滑油应按维护周期补充或更换，严禁不同牌号混用。轴承温度和振动速度同时升高时，应先停机检查轴承磨损和联轴器对中，再决定是否更换。"},
                ],
            },
            {
                "page": 3,
                "content": "常见故障诊断",
                "elements": [
                    {"type": "text", "title": "气蚀与压力不足", "content": "泵入口过滤器堵塞、液位过低或入口管路漏气会导致压力不足，并进一步引发气蚀。气蚀表现为异常噪声、振动和流量下降。处理时应停机清洗过滤器、检查入口管路并确认液位。"},
                    {"type": "text", "title": "密封失效与泄漏", "content": "机械密封失效通常由干运转、轴弯曲、密封件老化或介质含颗粒引起。发现泄漏后应停机泄压，清洗密封腔并更换密封件，禁止带压紧固机械密封。"},
                    {"type": "text", "title": "轴承磨损与过热", "content": "轴承磨损会造成异常噪声、振动速度升高和轴承温度过高。润滑不足、污染或联轴器不对中都会加速轴承磨损。检修时检测轴承游隙，按维护周期更换润滑油并校准联轴器对中。"},
                ],
            },
            {
                "page": 4,
                "content": "检修与安全控制",
                "elements": [
                    {"type": "text", "title": "停机检修顺序", "content": "检修执行停机、断电挂牌、关进出口阀、泄压和确认无残压五个步骤。作业人员必须佩戴个人防护用品。拆卸泵体前确认电机已经断电，防止误启动。"},
                    {"type": "text", "title": "部件更换与复机", "content": "更换机械密封时应同步检查叶轮、轴承和密封件。复机前清洗管路，补充润滑油，紧固地脚螺栓，并手动盘车确认无卡涩。试运行先点动电机，确认转向正确后再逐步开出口阀。"},
                ],
            },
        ],
    },
    {
        "kb": "设备运维知识库",
        "name": "数控加工中心主轴操作与维护规程",
        "filename": "cnc-spindle-sop.md",
        "summary": "覆盖主轴结构与冷却、刀具装夹、预热、点检阈值及主轴过热故障处理。",
        "pages": [
            {
                "page": 1,
                "content": "主轴系统结构",
                "elements": [
                    {"type": "text", "title": "主轴驱动与冷却", "content": "数控加工中心由数控系统、伺服驱动器、主轴、刀具、刀柄、导轨和滚珠丝杠组成。伺服驱动器控制电机运动，数控系统协调各轴位置。主轴通过冷却系统带走高速旋转产生的热量，润滑系统为轴承持续供油。"},
                    {"type": "text", "title": "刀具连接", "content": "刀柄安装前必须清洁主轴锥孔和刀柄锥面。刀具与刀柄连接不牢会造成振动、异常噪声和加工尺寸偏差。拉刀力不足时禁止继续加工。"},
                ],
            },
            {
                "page": 2,
                "content": "开机与加工点检",
                "elements": [
                    {"type": "text", "title": "主轴预热", "content": "长时间停机后应执行主轴预热程序，从低转速逐级升至工作转速。预热期间检测轴承温度、振动和主轴电流，确认冷却液流量正常后再装刀加工。"},
                    {"type": "table", "title": "主轴运行点检表", "content": "| 项目 | 标准 | 处置 |\n| --- | --- | --- |\n| 轴承温度 | 不超过65℃ | 超过65℃时停机检查润滑和冷却系统 |\n| 主轴振动 | 无明显异常振动 | 出现振动时检查刀柄、刀具动平衡与轴承 |\n| 冷却液 | 流量连续、液位正常 | 不足时补充冷却液并清洗过滤器 |\n| 主轴噪声 | 平稳无冲击声 | 异常噪声时停机检查轴承和刀具 |"},
                ],
            },
            {
                "page": 3,
                "content": "常见异常与处置",
                "elements": [
                    {"type": "text", "title": "主轴过热", "content": "主轴过热可能由冷却液不足、润滑油污染、轴承磨损或长时间超负荷切削导致。温度过高会加速轴承磨损并造成主轴热变形。处置方法是停机，检查冷却系统和润滑系统，检测轴承温度与振动速度，必要时更换轴承。"},
                    {"type": "text", "title": "加工振动", "content": "加工振动通常与刀柄未紧固、刀具磨损、主轴轴承磨损或导轨润滑不足有关。应先停机检查刀柄和刀具，再点检导轨和滚珠丝杠润滑状态，校准主轴动平衡。"},
                ],
            },
            {
                "page": 4,
                "content": "维护与安全要求",
                "elements": [
                    {"type": "text", "title": "周期维护", "content": "每周清洗冷却液过滤器并检查油位；每月检测主轴振动速度并校准温度传感器；每季度清洁导轨和滚珠丝杠并按维护周期更换润滑油。维护前执行停机与断电挂牌。"},
                    {"type": "text", "title": "安全操作", "content": "装卸刀具必须在主轴完全停止后执行。打开防护门会触发急停按钮联锁。作业人员应佩戴个人防护用品，禁止在主轴旋转时调整冷却液喷嘴。"},
                ],
            },
        ],
    },
    {
        "kb": "设备运维知识库",
        "name": "螺杆空压机安全运行手册",
        "filename": "screw-compressor-manual.md",
        "summary": "覆盖螺杆空压机结构、排气温度与压力控制、油气分离维护及超压应急。",
        "pages": [
            {
                "page": 1,
                "content": "空压机结构与压缩流程",
                "elements": [
                    {"type": "text", "title": "核心部件", "content": "螺杆空压机由螺杆主机、电机、油气分离器、空气滤清器、油过滤器、安全阀、冷却系统和变频器组成。空气经空气滤清器进入螺杆主机，润滑油参与密封和冷却，油气混合物进入油气分离器。"},
                    {"type": "text", "title": "压力保护", "content": "压力传感器持续检测出口压力，安全阀用于超压泄放。变频器根据用气量调节电机转速。压力不足时应检查空气滤清器堵塞和管路泄漏；压力异常升高时应立即停机检查压力传感器与安全阀。"},
                ],
            },
            {
                "page": 2,
                "content": "运行参数与点检",
                "elements": [
                    {"type": "table", "title": "空压机运行阈值", "content": "| 项目 | 正常范围 | 处置 |\n| --- | --- | --- |\n| 排气温度 | 不超过105℃ | 温度过高时检查冷却系统、油位和油过滤器 |\n| 出口压力 | 不超过额定压力 | 超压时停机检查安全阀和压力传感器 |\n| 油位 | 油标中线附近 | 油位不足时停机补充润滑油 |\n| 电流 | 不超过额定值 | 电流异常时检查螺杆主机和电机 |"},
                    {"type": "text", "title": "每日点检", "content": "每日点检油位、排气温度、出口压力、异常噪声和泄漏。空气滤清器压差升高会导致压力不足和排气温度升高，应按维护周期清洗或更换空气滤清器与油过滤器。"},
                ],
            },
            {
                "page": 3,
                "content": "故障与维护",
                "elements": [
                    {"type": "text", "title": "排气温度过高", "content": "排气温度过高常由润滑油不足、油过滤器堵塞、冷却系统散热不良或油气分离器堵塞造成。过热会加速润滑油老化并损坏螺杆主机。处置时停机，检查油位、清洗油过滤器、清理冷却器，必要时更换润滑油。"},
                    {"type": "text", "title": "异常噪声与泄漏", "content": "异常噪声可能来自螺杆主机轴承磨损、联轴器松动或电机故障。泄漏常见于油气分离器密封件、管接头和安全阀。发现泄漏应先停机泄压，再更换密封件，禁止带压紧固。"},
                ],
            },
            {
                "page": 4,
                "content": "安全操作与应急",
                "elements": [
                    {"type": "text", "title": "停机与检修", "content": "检修前应停机、断电挂牌、关闭出口阀并释放系统压力，确认压力表归零。打开油气分离器前必须等待温度下降，防止高温油雾喷出。作业人员需佩戴个人防护。"},
                    {"type": "text", "title": "超压应急预案", "content": "安全阀起跳或出口压力持续升高时，立即按下急停按钮并切断电源，通知设备负责人。未查明压力传感器、安全阀或变频器故障前不得重新启动。"},
                ],
            },
        ],
    },
    {
        "kb": "安全规范知识库",
        "name": "低压配电柜巡检与应急处置标准",
        "filename": "lv-cabinet-inspection.md",
        "summary": "覆盖低压配电柜巡检项目、绝缘与温升阈值、停送电和触电应急处置。",
        "pages": [
            {
                "page": 1,
                "content": "配电柜组成与危险源",
                "elements": [
                    {"type": "text", "title": "一次与二次回路", "content": "低压配电柜由断路器、接触器、变频器、压力传感器、温度传感器、接地系统和急停按钮等构成。断路器负责过载和短路保护，接触器控制主回路通断，接地系统用于防止外壳带电。"},
                    {"type": "text", "title": "主要危险", "content": "配电柜的主要危险包括触电、电弧灼伤、过热和绝缘下降。铜排松动、接触器触点氧化或负载电流异常会造成局部温度过高。巡检时必须保持柜门关闭并佩戴个人防护用品。"},
                ],
            },
            {
                "page": 2,
                "content": "巡检项目与判定标准",
                "elements": [
                    {"type": "table", "title": "低压配电柜巡检标准", "content": "| 项目 | 合格标准 | 异常处置 |\n| --- | --- | --- |\n| 绝缘电阻 | 不低于0.5 MΩ | 低于标准时停电检查绝缘下降原因 |\n| 红外温度 | 接头温升不超过40K | 温度过高时停机紧固并检查接触器 |\n| 运行电流 | 不超过断路器额定值 | 电流异常时检查负载与线路 |\n| 接地连接 | 牢固、无锈蚀 | 松动时立即停电紧固 |"},
                    {"type": "text", "title": "巡检方法", "content": "巡检人员通过目视、红外测温仪和钳形电流表检测温度、电流和接地连接；每季度使用绝缘电阻表校准检测结果并记录。发现异常噪声、异味或过热时按应急预案处置。"},
                ],
            },
            {
                "page": 3,
                "content": "停送电与应急处置",
                "elements": [
                    {"type": "text", "title": "停电检修", "content": "停电操作执行“断电、验电、挂牌、装设遮栏”的顺序，必须执行断电挂牌并由两人确认。更换断路器或接触器前确认母线无电压，操作人员佩戴绝缘手套。"},
                    {"type": "text", "title": "触电与过热处置", "content": "发生触电时先切断电源，禁止徒手接触伤者，并按应急预案急救。发现过热或绝缘下降时立即停止负载，检查电流、接地系统和接线端子，故障排除并校准温度传感器后方可送电。"},
                ],
            },
        ],
    },
    {
        "kb": "安全规范知识库",
        "name": "设备润滑管理规范",
        "filename": "lubrication-standard.md",
        "summary": "覆盖设备润滑周期、油位检查、污染控制和换油验收要求。",
        "pages": [
            {
                "page": 1,
                "content": "润滑管理原则",
                "elements": [
                    {"type": "text", "title": "五定原则", "content": "设备润滑实行定点、定质、定量、定期、定人的管理原则。润滑系统应按维护周期补充或更换润滑油，油位保持在油标中线附近。不同牌号润滑油不得混用。"},
                    {"type": "text", "title": "污染与磨损", "content": "粉尘和颗粒污染会加速轴承磨损、机械密封失效并造成温度过高。润滑油应通过油过滤器净化；发现油位异常下降或泄漏时，应检查密封件和接头并停机处理。"},
                ],
            },
            {
                "page": 2,
                "content": "点检与换油验收",
                "elements": [
                    {"type": "text", "title": "点检项目", "content": "每班点检油位、油温、泄漏和异常噪声；每周清洗油过滤器并清洁加油口；每月检测润滑油污染情况，必要时按维护周期更换润滑油。点检结果应记录在设备维护台账中。"},
                    {"type": "text", "title": "换油后确认", "content": "换油后应检查油位、紧固放油塞并清洗泄漏痕迹，试运行过程检测轴承温度和振动速度。若轴承温度继续升高，应停机检查轴承磨损和冷却系统。"},
                ],
            },
        ],
    },
]


def seed_database() -> None:
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if count:
            return
        now = utcnow()
        conn.executemany(
            "INSERT INTO users (username, password_hash, nickname, role, status, created_at) VALUES (?, ?, ?, ?, 'ACTIVE', ?)",
            [
                ("admin", hash_password("admin123"), "系统管理员", "ADMIN", now),
                ("researcher", hash_password("research123"), "设备研究员", "USER", now),
            ],
        )
        conn.executemany(
            "INSERT INTO knowledge_bases (name, description, color, created_at) VALUES (?, ?, ?, ?)",
            [
                ("设备运维知识库", "设备手册、点检标准、故障诊断与维护规程", "#1D6B78", now),
                ("安全规范知识库", "电气安全、润滑管理与现场应急处置标准", "#D95D39", now),
            ],
        )
        conn.executemany(
            "INSERT INTO research_skills (name, description, content, enabled, created_at) VALUES (?, ?, ?, 1, ?)",
            [
                ("证据链核验", "沿文档证据与图谱关系交叉验证，适合机理分析和故障诊断。", "每条判断必须标注证据编号；图谱关系只作为检索线索，必须回查原文。", now),
                ("多维对比评估", "按参数、风险、适用条件和维护成本建立对比矩阵。", "先确定比较维度，再为每个对象提取同口径证据，显式标注缺失信息。", now),
                ("采购决策简报", "优先提炼符合性、风险和可执行建议，适合选型与采购。", "分开陈述事实、规则判断和模型建议；给出核验清单和适用边界。", now),
            ],
        )
        conn.executemany(
            "INSERT INTO model_configs (provider, model, label, enabled, is_default, updated_at) VALUES (?, ?, ?, 1, ?, ?)",
            [
                ("DeepSeek", "deepseek-chat", "对话与研究报告模型", 1, now),
                ("LocalHash", "hash-192", "本地混合检索向量", 0, now),
                ("Heuristic", "zh-manual-1", "设备实体关系抽取", 0, now),
            ],
        )

    kb_map = {}
    with get_conn() as conn:
        kb_map = {row["name"]: int(row["id"]) for row in conn.execute("SELECT id, name FROM knowledge_bases").fetchall()}

    for spec in SEED_DOCUMENTS:
        with get_conn() as conn:
            exists = conn.execute("SELECT id FROM documents WHERE name = ?", (spec["name"],)).fetchone()
        if exists:
            continue
        ingest_structured_document(
            kb_map[spec["kb"]],
            spec["name"],
            spec["filename"],
            spec["pages"],
            spec["summary"],
            file_type="MD",
            process_graph=True,
        )

    # Seed a realistic completed research record so the admin view and research list are immediately useful.
    with get_conn() as conn:
        user = conn.execute("SELECT id FROM users WHERE username = 'researcher'").fetchone()
        existing = conn.execute("SELECT id FROM research_tasks LIMIT 1").fetchone()
    if user and not existing:
        refs = hybrid_retrieve("离心泵与螺杆空压机的高频故障、维护要点和预防措施对比", top_k=5)
        title = "离心泵与螺杆空压机预防性维护对比"
        question = "对比离心泵和螺杆空压机的高频故障、关键点检参数与预防性维护措施，并给出巡检优先级建议。"
        now = utcnow()
        report = """# 离心泵与螺杆空压机预防性维护对比

## 执行摘要

两类旋转设备的共同风险都集中在轴承/主机磨损、润滑不足、冷却不良和密封泄漏。离心泵更依赖入口条件与密封状态，螺杆空压机则对排气温度、油过滤和油气分离更敏感。

## 对比矩阵

| 维度 | 离心泵 | 螺杆空压机 |
| --- | --- | --- |
| 核心异常 | 气蚀、机械密封失效、轴承磨损 | 排气温度过高、压力异常、油气分离泄漏 |
| 关键参数 | 轴承温度、振动速度、出口压力、电流 | 排气温度、出口压力、油位、电流 |
| 首要预防动作 | 清洗入口过滤器、检查对中与密封 | 检查油位、清洗油过滤器与冷却系统 |

## 关键证据

- 离心泵点检要求轴承温度不超过 75℃，振动速度不超过 4.5 mm/s，超限应停机检查。[E1]
- 空压机排气温度超过 105℃时，应检查冷却系统、油位和油过滤器。[E2]
- 两类设备在泄漏处理时都必须先停机泄压，禁止带压紧固密封件。[E3]

## 巡检优先级

1. 优先处理任何过热与超压信号，因为它们可能在短时间内损伤主机、轴承或密封。
2. 其次核查润滑油位、污染与过滤器压差，这是两类设备共同的根因。
3. 最后跟踪趋势数据，按维护周期安排清洗、更换与校准。

## 证据边界

以上建议基于所选手册与规程，实际执行还需核对设备型号、工况和现场安全审批。
"""
        with get_conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO research_tasks
                (user_id, title, question, document_ids, report_format, status, progress, skill_name, report_md, created_at, updated_at, finished_at)
                VALUES (?, ?, ?, ?, 'comparison', '已完成', 100, '多维对比评估', ?, ?, ?, ?)
                """,
                (int(user["id"]), title, question, json.dumps([], ensure_ascii=False), report, now, now, now),
            )
            task_id = int(cur.lastrowid)
            for idx, ref in enumerate(refs, 1):
                code = f"E{idx}"
                conn.execute(
                    "INSERT INTO research_evidence (task_id, code, document_id, chunk_id, title, quote, page_no, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (task_id, code, ref["document_id"], ref["id"], ref["title"], ref["content"], ref.get("page_no", 1), now),
                )
            for kind, name in [
                ("plan", "研究计划"),
                ("evidence", "证据登记"),
                ("graph", "图谱关系核验"),
                ("validated", "引用与支撑关系校验"),
                ("completed", "报告交付"),
            ]:
                conn.execute(
                    "INSERT INTO research_events (task_id, event_type, title, detail, created_at) VALUES (?, ?, ?, ?, ?)",
                    (task_id, kind, name, "样例研究记录，可查看完整报告与证据编号", now),
                )
            conn.execute(
                "INSERT INTO research_artifacts (task_id, kind, name, content, created_at) VALUES (?, 'report', 'research-report.md', ?, ?)",
                (task_id, report, now),
            )
            conn.execute(
                "INSERT INTO research_artifacts (task_id, kind, name, content, created_at) VALUES (?, 'evidence', 'evidence.json', ?, ?)",
                (task_id, json.dumps({"task_id": task_id, "evidence": refs}, ensure_ascii=False, indent=2), now),
            )
            run_cur = conn.execute(
                "INSERT INTO agent_runs (user_id, run_type, title, status, duration_ms, token_usage, metadata_json, created_at) VALUES (?, 'research', ?, '成功', 8420, 1268, ?, ?)",
                (int(user["id"]), title, json.dumps({"task_id": task_id, "citations": min(3, len(refs))}, ensure_ascii=False), now),
            )
            run_id = int(run_cur.lastrowid)
            for tool, summary, ms in [
                ("hybrid_retrieve", f"召回 {len(refs)} 条证据", 86),
                ("graph_context", "命中 4 条关系", 41),
                ("citation_validate", "3 条引用全部可回查", 63),
                ("report_delivery", "Markdown 与证据 JSON 已保存", 920),
            ]:
                conn.execute(
                    "INSERT INTO tool_call_logs (run_id, tool_name, arguments_json, result_summary, status, duration_ms, created_at) VALUES (?, ?, '{}', ?, '成功', ?, ?)",
                    (run_id, tool, summary, ms, now),
                )

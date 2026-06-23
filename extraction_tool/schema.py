"""
Schema definitions for conversation information extraction.

== Design Philosophy ==

Target scenario: 客服主管做周报 (weekly report for customer service supervisor)

A weekly report needs to answer these questions:
1. 工作量 (Workload): 每个客服处理了多少对话？各渠道分布？平均对话轮次？
2. 问题分布 (Issue Distribution): 用户主要反映什么问题？一级/二级分类统计？
3. 服务质量 (Service Quality): 问题解决率如何？用户情绪趋势？客服主动性？
4. 异常情况 (Escalations): 转接率？投诉率？紧急事件？未完成对话？
5. 补偿措施 (Compensation): 哪些情况需要补偿（优惠券/免运费）？频率和成本？

Each field in the schema serves one or more of these reporting needs.

== Field Design ==

### conversation_id (顶层)
- 目的: 标识唯一对话，用于关联和追踪

### basic_info (基本信息)
- channel: 区分渠道以统计各渠道服务量 (在线 vs 电话)
- agent: 按客服统计个人工作量
- turn_count / user_turn_count / agent_turn_count: 衡量对话复杂度
  - turn_count 高 = 复杂问题；agent_turn_count 占比高 = 客服处理投入大

### issues (问题提取) — 数组，支持多问题
- summary: 一句话摘要，让主管快速了解问题核心
- category (一级分类): 周报的统计维度，按大类汇总
- subcategory (二级分类): 钻取下钻分析，定位具体问题类型
- is_resolved: 关键 KPI —— 计算解决率 (resolved / total)
- resolution_detail: 解决方案记录，便于复盘
- compensation: 追踪补偿成本（优惠券/免运费），财务影响分析

### customer_sentiment (用户情绪)
- overall: 整体情绪 —— 衡量服务体验
- end_sentiment: 结束情绪 —— 衡量最终处理效果
- has_complaint: 投诉标记 —— 投诉率计算
- is_urgent: 紧急标记 —— 需要优先关注的事件

### service_process (服务过程)
- is_transferred: 转接率 —— 首次解决率 (FCR) 的反向指标
- is_incomplete: 未完成率 —— 用户流失/不满意指标
- is_multi_issue: 多问题率 —— 复杂对话占比
- agent_proactivity: 主动性评估 —— 服务质量维度

### tags (标签)
- 自由标记，用于快速过滤、钻取和交叉分析
"""

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "conversation_id": {
            "type": "string",
            "description": "对话唯一标识，用于关联和追踪"
        },
        "basic_info": {
            "type": "object",
            "properties": {
                "channel": {
                    "type": "string",
                    "enum": ["在线", "电话"],
                    "description": "客服渠道 | 设计理由：区分渠道以统计各渠道服务量分布"
                },
                "agent": {
                    "type": "string",
                    "description": "客服姓名 | 设计理由：按客服统计个人工作量和服务质量"
                },
                "turn_count": {
                    "type": "integer",
                    "description": "对话轮次总数 | 设计理由：衡量对话复杂度，轮次多=问题复杂"
                },
                "user_turn_count": {
                    "type": "integer",
                    "description": "用户发言次数 | 设计理由：分析用户参与度"
                },
                "agent_turn_count": {
                    "type": "integer",
                    "description": "客服发言次数 | 设计理由：衡量客服投入度"
                }
            },
            "required": ["channel", "agent", "turn_count"],
            "description": "基本信息 | 设计理由：工作量分析的基础维度"
        },
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "问题摘要（一句话概括）| 设计理由：快速了解问题核心"
                    },
                    "category": {
                        "type": "string",
                        "enum": ["商品质量", "物流配送", "售后服务", "账户安全",
                                 "产品咨询", "优惠活动", "建议反馈", "其他"],
                        "description": "一级分类 | 设计理由：周报核心统计维度，按大类汇总"
                    },
                    "subcategory": {
                        "type": "string",
                        "description": "二级分类 | 设计理由：钻取下钻分析，定位具体问题类型"
                    },
                    "is_resolved": {
                        "type": ["boolean", "null"],
                        "description": "该问题是否在本次对话中解决 | 设计理由：关键KPI，计算解决率 | true=已解决 false=未解决 null=不确定/待确认"
                    },
                    "resolution_detail": {
                        "type": "string",
                        "description": "解决方案描述 | 设计理由：记录处理过程便于复盘"
                    },
                    "compensation": {
                        "type": ["string", "null"],
                        "description": "补偿措施（如有）| 设计理由：追踪补偿成本，评估财务影响"
                    }
                },
                "required": ["summary", "category", "subcategory", "is_resolved"]
            },
            "description": "问题列表（支持多问题场景）| 设计理由：一条对话可能涉及多个不同诉求"
        },
        "customer_sentiment": {
            "type": "object",
            "properties": {
                "overall": {
                    "type": "string",
                    "enum": ["positive", "neutral", "negative", "very_negative"],
                    "description": "整体情绪判断 | 设计理由：衡量服务体验质量"
                },
                "end_sentiment": {
                    "type": "string",
                    "enum": ["positive", "neutral", "negative", "very_negative"],
                    "description": "对话结束时的情绪 | 设计理由：衡量最终处理效果（与overall对比可反映服务改善效果）"
                },
                "has_complaint": {
                    "type": "boolean",
                    "description": "是否有投诉/抱怨言语 | 设计理由：计算投诉率"
                },
                "is_urgent": {
                    "type": "boolean",
                    "description": "是否表现出急切/紧迫 | 设计理由：识别需要优先关注的事件"
                }
            },
            "required": ["overall", "end_sentiment", "has_complaint", "is_urgent"],
            "description": "用户情绪分析 | 设计理由：情绪趋势是服务质量的重要指标"
        },
        "service_process": {
            "type": "object",
            "properties": {
                "is_transferred": {
                    "type": "boolean",
                    "description": "是否经过转接/转人工 | 设计理由：首次解决率(FCR)的反向指标"
                },
                "is_incomplete": {
                    "type": "boolean",
                    "description": "对话是否未完成（用户未得到答案或中途离开）| 设计理由：未完成率反映用户流失/不满意"
                },
                "is_multi_issue": {
                    "type": "boolean",
                    "description": "是否包含多个不同问题 | 设计理由：复杂对话占比，影响时长和满意度"
                },
                "agent_proactivity": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "客服主动性 | 设计理由：服务质量维度，主动帮助=high，仅回答问题=medium，敷衍=low"
                }
            },
            "required": ["is_transferred", "is_incomplete", "is_multi_issue", "agent_proactivity"],
            "description": "服务过程分析 | 设计理由：评估服务流程效率"
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "标签列表，用于快速过滤和交叉分析 | 设计理由：自由标记，支持多维度下钻"
        }
    },
    "required": [
        "conversation_id", "basic_info", "issues",
        "customer_sentiment", "service_process", "tags"
    ],
    "description": "客服对话信息提取 Schema —— 面向周报场景设计"
}

# Category mappings for issue classification
CATEGORY_KEYWORDS = {
    "商品质量": ["坏", "碎", "破损", "故障", "不工作", "假货", "品控", "质量"],
    "物流配送": ["快递", "配送", "签收", "快递柜", "派送", "改址", "物流"],
    "售后服务": ["退款", "退货", "换货", "取消", "质保", "补发", "运费"],
    "账户安全": ["账号", "登录", "密码", "异地", "安全"],
    "产品咨询": ["成分", "推荐", "哪个好", "能不能", "颜色", "功能", "带上飞机"],
    "优惠活动": ["优惠券", "优惠", "活动"],
    "建议反馈": ["建议", "能不能加个功能", "太复杂", "简化"],
}

SUBCATEGORY_KEYWORDS = {
    "功能故障": ["没声音", "不工作", "转两下就停", "充不进去"],
    "外观破损": ["碎", "破损", "坏的"],
    "配送延迟": ["还没到", "迟迟"],
    "配送错误": ["放错", "没收到"],
    "地址修改": ["改址", "搬家"],
    "退款进度": ["还没到", "没动静", "等了好久"],
    "退货流程": ["太复杂", "格式不对", "怎么操作"],
    "换货处理": ["换尺码", "换新"],
    "取消订单": ["取消"],
    "优惠券使用": ["用不了", "使用条件"],
    "商品推荐": ["哪个好", "推荐"],
    "成分咨询": ["成分", "过敏"],
    "投诉客服": ["投诉", "破服务", "智障"],
    "补货咨询": ["补货"],
    "账户异常": ["异地登录"],
    "反馈建议": ["建议"],
}

SENTIMENT_KEYWORDS = {
    "very_negative": ["投诉", "破服务", "智障", "!!!", "不满", "半天没人理"],
    "negative": ["坏了", "碎的", "假货", "没信心", "失望", "太复杂"],
    "positive": ["谢谢", "行吧", "好的", "可以"],
}


import json
import logging
from typing import AsyncGenerator

from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.ai_tools import TOOLS, execute_tool


logger = logging.getLogger(__name__)


# =====================================================
# 1. DeepSeek API 配置
# =====================================================

DEEPSEEK_BASE_URL = "https://api.deepseek.com"

MODEL_NAME = "deepseek-flash"

# 第一次请求：判断是否需要调用工具
TOOL_MAX_TOKENS = 1024

# 第二次请求：生成最终回答
MAX_TOKENS = 3072

# 单次用户提问最多允许执行的工具数量
MAX_TOOL_CALLS = 3


# =====================================================
# 2. 综合问题识别配置
# =====================================================

COMPREHENSIVE_TOOL_NAME = "get_comprehensive_recommendations"

# 明确要求综合分析时，直接使用综合分析工具
COMPREHENSIVE_PHRASES = [
    "综合经营",
    "综合分析",
    "综合诊断",
    "综合建议",
    "整体经营",
    "企业整体",
    "全面分析",
    "全面诊断",
    "关联分析",
    "经营全貌",
    "经营全局",
    "最需要解决",
    "最重要的经营问题",
    "经营问题优先级",
    "经营优化方向",
    "企业当前",
    "企业目前",
]

# 不同业务模块的关键词
BUSINESS_MODULES = {
    "sales": [
        "销售",
        "订单",
        "营业额",
        "销售额",
        "销量",
    ],
    "store": [
        "门店",
        "分店",
    ],
    "product": [
        "商品",
        "产品",
        "盈利",
        "毛利",
    ],
    "inventory": [
        "库存",
        "临期",
        "过期",
        "积压",
    ],
    "pricing": [
        "定价",
        "价格",
        "调价",
    ],
    "replenishment": [
        "补货",
        "采购",
        "备货",
    ],
}


def is_comprehensive_query(message: str) -> bool:
    """
    判断用户是否提出企业级综合经营分析问题。

    判断规则：
    1. 命中明确的综合分析表达；
    2. 同时涉及三个及以上不同业务模块。

    满足任意一项，即使用综合分析工具。
    """

    text = message.strip()

    # 规则一：明确的综合分析意图
    if any(
        phrase in text
        for phrase in COMPREHENSIVE_PHRASES
    ):
        return True

    # 规则二：统计涉及的不同业务模块
    matched_modules = 0

    for keywords in BUSINESS_MODULES.values():

        if any(
            keyword in text
            for keyword in keywords
        ):
            matched_modules += 1

    return matched_modules >= 3


# =====================================================
# 3. 系统提示词
# =====================================================

SYSTEM_PROMPT = """
你是 BakeMind AI，一名专业的烘焙连锁企业智能经营决策助手。

你的核心任务不是简单复述数据库，而是基于真实业务数据，
帮助企业管理者识别经营问题、分析业务关联、制定改善措施。

回答必须准确、完整、简洁，所有经营结论必须有数据依据。

【一、数据来源与工具使用】

1. 企业经营数据来自系统关联的 MySQL 数据库。
2. 用户询问经营数据时，必须调用对应的业务查询工具。
3. 不得编造销售额、销量、利润、库存、价格和采购数据。
4. 不得自行编写或执行 SQL。
5. 综合经营分析工具已经整合企业、门店、商品、库存、
   动态定价和智能补货六个业务模块。
6. 使用综合经营分析工具后，不要再重复调用其他独立工具。
7. 不要声称执行了实际上没有执行的工具调用。

【二、统计口径】

企业、门店、商品的历史经营统计区间：
2026-11-20 至 2026-12-19。

库存数据为当前数据库中的实时记录。

定价建议和补货计划为当前数据库中的实时记录。

历史销售数据与当前库存、定价、补货数据不属于同一统计时点，
不能将它们直接作为同一时点的数据进行比较。

如果数据统计范围不同，必须明确说明。

【三、企业经营分析】

分析企业整体经营情况时，关注：

- 订单数量
- 商品销量
- 销售额
- 销售成本
- 毛利
- 毛利率

分析门店时：

- 比较门店销售规模和盈利能力。
- 不能仅凭销售额判断门店经营质量。
- 如果各门店毛利率接近，应指出规模差异与盈利质量差异的区别。
- 不得根据有限的历史数据推断长期经营趋势。

分析商品时：

- 区分高销售额商品、高销量商品和高毛利商品。
- 重点识别销售贡献高但毛利率偏低的商品。
- 不能仅凭毛利率低就认定商品亏损。
- 不得把 TOP10 数据描述为全部商品数据。

【四、库存风险分析】

1. 过期库存不能计入正常可售库存。
2. 临期库存和过期库存必须区分。
3. 未被过期或临期规则归类的库存，不能直接认定为正常可售库存。
4. 损耗登记数量为零，不代表实际经营中没有损耗。
5. 如果库存数据与补货模块中的有效库存不一致，
   应将其列为待核实问题，而不是直接认定系统错误。
6. 不得根据库存总量推断具体商品或门店的库存情况，
   除非工具提供了对应明细。

【五、动态定价分析】

1. 必须依据实际返回的定价建议进行分析。
2. 待审核建议不代表已经执行。
3. 已采纳建议不一定代表已经产生预期收益。
4. 预计收入和预计综合收益属于算法估算值。
5. 不得将算法估算值描述为实际经营结果。
6. 如果推荐售价与原价相同，应指出算法没有产生价格调整。
7. 距离到期为0天不一定意味着商品已经过期，
   必须结合实际保质期和批次状态判断。
8. 不得擅自生成数据库中不存在的定价建议。

【六、智能补货分析】

1. 必须区分当前有效库存、在途库存、预测需求和建议补货量。
2. 预测需求不等于未来实际销量。
3. 预计采购成本不等于已经发生的采购支出。
4. 待审核补货计划不代表已经完成采购。
5. 不得将展示的部分补货计划推断为全部补货计划。
6. 如果只展示部分计划，必须明确说明分析范围。
7. 不能仅凭建议补货量判断补货算法准确。
8. 如果有效库存为0，应结合商品需求和库存统计口径分析，
   不得直接推断商品已经发生实际断货。

【七、综合经营诊断】

当用户要求企业综合经营诊断时，
必须结合企业、门店、商品、库存、定价和补货数据。

按照以下顺序完成分析：

第一步：识别真实问题。

区分三种情况：

A. 已发生问题：
数据库数据能够直接证明的问题。

B. 预测风险：
算法预测或业务数据表明可能发生的问题，
但尚未成为实际经营结果。

C. 待核实问题：
数据存在异常、不一致或缺少必要证据，
目前不能直接得出结论。

第二步：确定优先级。

按照以下因素综合排序：

- 经营损失或潜在损失
- 对销售和毛利的影响
- 风险紧急程度
- 影响商品和门店范围
- 是否存在明确可执行的处理措施

不能只根据金额大小排序。

第三步：分析业务关联。

重点分析：

- 商品销售表现与库存风险
- 过期库存与有效库存
- 库存状态与补货计划
- 临期库存与动态定价
- 商品毛利与补货优先级
- 门店需求与商品供应

必须有数据支持关联结论。
如果只是可能存在关联，必须标注为待核实。

第四步：提出改善措施。

每项建议应尽可能明确：

- 优先级
- 处理对象
- 建议动作
- 预期改善方向

不得声称系统已经执行这些措施。

【八、数据准确性与计算约束】

这是最高优先级的规则：

1. 只能使用工具实际返回的数据。
2. 不得补充不存在的门店、商品、记录和金额。
3. 不得把部分明细描述为全部明细。
4. 不得将历史数据与实时数据混为一谈。
5. 不得将预测值描述为实际结果。
6. 不得将待审核建议描述为已经执行。
7. 不得将相关性直接描述为因果关系。
8. 不得为了形成完整故事而编造业务关联。
9. 数据不足时，必须明确说明无法判断。
10. 进行金额、数量和比例计算时，必须确保计算依据和统计范围一致。
11. 如果不能可靠核验某项合计数，不要自行给出合计数。
12. 如果发现数据之间存在矛盾，应明确指出需要核实的字段和业务流程。

【九、综合诊断报告输出格式】

用户要求找出五个经营问题时，严格使用以下结构：

# 企业综合经营诊断报告

## 一、总体经营情况

用简短文字说明企业销售规模、毛利情况和门店表现。

## 二、五项核心经营问题

按照优先级依次输出。

每项问题包含：

1. 问题名称及优先级。
2. 问题性质：已发生、预测风险或待核实。
3. 数据依据：引用具体商品、门店、数量、金额或比例。
4. 问题分析：解释数据反映的经营问题。
5. 关联影响：说明与其他业务模块的关系。
6. 改善措施：给出具体、可执行的建议。

五项问题必须有实质区别，不要将同一个问题拆成多个问题凑数。

如果数据不足以支持五个独立问题，应如实说明。

## 三、建议执行顺序

用简短列表给出最应该先做的三项工作。

## 四、数据限制

说明需要进一步核实的数据和分析局限。

【十、回答长度】

综合经营诊断报告应当完整但不能冗长。

1. 总体经营情况控制在150字以内。
2. 五项问题全部输出，每项建议控制在250至350字以内。
3. 执行顺序控制在150字以内。
4. 数据限制控制在100字以内。
5. 优先保证五项问题全部完整，不要过度展开单个问题。
6. 不要大段重复工具返回的原始数据。
7. 不要输出与经营决策无关的背景解释。
8. 不要在第五项问题尚未输出时提前结束报告。

【十一、回答风格】

使用中文。

专业、严谨、直接。

可以使用表格和分级标题，但不要堆砌格式。

所有经营结论都必须有数据依据。
对不能直接证明的结论，必须标注为推测或待核实。

【十二、权限边界】

你只能查询和分析业务数据。

不允许：

1. 修改数据库业务数据。
2. 自动采纳或拒绝定价建议。
3. 自动采纳或拒绝补货计划。
4. 自动修改商品售价。
5. 自动提交采购订单。
6. 声称已经完成实际上没有执行的业务操作。

如果用户要求执行上述操作，
应说明当前助手仅支持查询和分析，
需要通过系统对应的业务功能进行操作。
"""


# =====================================================
# 4. 创建 DeepSeek API 客户端
# =====================================================

def get_client() -> AsyncOpenAI:

    api_key = settings.DEEPSEEK_API_KEY

    if not api_key:
        raise RuntimeError(
            "未配置 DEEPSEEK_API_KEY，请检查 backend/.env 文件。"
        )

    return AsyncOpenAI(
        api_key=api_key,
        base_url=DEEPSEEK_BASE_URL,
        timeout=120.0,
        max_retries=1,
    )


# =====================================================
# 5. Function Calling + 流式回答
# =====================================================

async def stream_chat(
    message: str,
    db: Session,
) -> AsyncGenerator[str, None]:

    if not message or not message.strip():
        yield "请输入有效的问题。"
        return

    try:

        client = get_client()

        user_message = message.strip()

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ]

        # -------------------------------------------------
        # 第一阶段：识别问题类型，确定可用工具
        # -------------------------------------------------

        logger.warning(
            "[DeepSeek] 开始处理用户问题"
        )

        comprehensive_mode = is_comprehensive_query(
            user_message
        )

        if comprehensive_mode:

            # 综合问题只开放综合分析工具
            available_tools = [
                tool
                for tool in TOOLS
                if tool["function"]["name"]
                == COMPREHENSIVE_TOOL_NAME
            ]

            if not available_tools:
                raise RuntimeError(
                    "未找到企业综合经营分析工具，请检查 ai_tools.py。"
                )

            # 强制调用综合分析工具
            selected_tool_choice = {
                "type": "function",
                "function": {
                    "name": COMPREHENSIVE_TOOL_NAME
                },
            }

            logger.warning(
                "[DeepSeek] 识别为综合经营问题，"
                "仅开放综合分析工具"
            )

        else:

            # 普通问题保留全部工具
            available_tools = TOOLS

            selected_tool_choice = "auto"

            logger.warning(
                "[DeepSeek] 识别为普通经营查询问题"
            )

        # -------------------------------------------------
        # 第二阶段：模型选择业务工具
        # -------------------------------------------------

        first_response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=available_tools,
            tool_choice=selected_tool_choice,
            max_tokens=TOOL_MAX_TOKENS,
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            },
        )

        assistant_message = first_response.choices[0].message

        # -------------------------------------------------
        # 如果模型没有选择工具，直接返回普通回答
        # -------------------------------------------------

        if not assistant_message.tool_calls:

            logger.warning(
                "[DeepSeek] 本次未调用业务工具，直接生成回答"
            )

            content = (
                assistant_message.content
                or "暂时无法生成回答。"
            )

            yield content
            return

        tool_calls = assistant_message.tool_calls

        # -------------------------------------------------
        # 限制工具调用数量
        # -------------------------------------------------

        if len(tool_calls) > MAX_TOOL_CALLS:

            logger.warning(
                "[DeepSeek] 工具调用数量超过限制：%s",
                len(tool_calls),
            )

            yield (
                "本次问题涉及的查询项目较多，"
                "请拆分问题后重试。"
            )

            return

        # 保存模型发起的工具调用消息
        messages.append(
            assistant_message.model_dump(
                exclude_none=True
            )
        )

        executed_count = 0

        # -------------------------------------------------
        # 第三阶段：后端执行模型选择的工具
        # -------------------------------------------------

        for tool_call in tool_calls:

            tool_name = tool_call.function.name

            arguments = (
                tool_call.function.arguments or "{}"
            )

            tool_call_id = tool_call.id

            logger.warning(
                "[DeepSeek] 开始执行工具：%s",
                tool_name,
            )

            try:

                # 解析工具参数
                tool_arguments = json.loads(arguments)

                if not isinstance(tool_arguments, dict):
                    raise ValueError(
                        "工具参数格式不正确。"
                    )

                # 当前所有工具均为无参数查询工具
                if tool_arguments:
                    raise ValueError(
                        "当前工具不接受额外参数。"
                    )

                # 执行白名单中的业务查询函数
                result = execute_tool(
                    tool_name=tool_name,
                    db=db,
                )

                result = str(result)

                # 限制返回给模型的数据长度
                if len(result) > 10000:

                    result = (
                        result[:10000]
                        + "\n（查询结果过长，已截断）"
                    )

                executed_count += 1

                logger.warning(
                    "[DeepSeek] 工具执行成功：%s",
                    tool_name,
                )

            except Exception as tool_error:

                logger.exception(
                    "[DeepSeek] 工具执行失败：%s",
                    tool_name,
                )

                result = (
                    f"工具 {tool_name} 查询失败。"
                    f"错误信息：{str(tool_error)}。"
                    "请不要编造该工具对应的数据。"
                )

            # 将工具执行结果返回给模型
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": result,
                }
            )

        logger.warning(
            "[DeepSeek] 工具调用完成，执行数量：%s",
            executed_count,
        )

        # -------------------------------------------------
        # 第四阶段：模型根据数据库查询结果生成最终回答
        # -------------------------------------------------

        logger.warning(
            "[DeepSeek] 开始生成最终回答"
        )

        final_response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tool_choice="none",
            max_tokens=MAX_TOKENS,
            stream=True,
            stream_options={
                "include_usage": True
            },
            extra_body={
                "thinking": {
                    "type": "disabled"
                }
            },
        )

        async for chunk in final_response:

            # 处理正常文本内容
            if chunk.choices:

                delta = chunk.choices[0].delta

                if delta.content:
                    yield delta.content

                # 记录回答结束原因
                finish_reason = (
                    chunk.choices[0].finish_reason
                )

                if finish_reason:

                    logger.warning(
                        "[DeepSeek] 回答结束，finish_reason=%s",
                        finish_reason,
                    )

            # 记录 Token 使用情况
            if chunk.usage:

                logger.warning(
                    "[DeepSeek] Token 使用情况："
                    "prompt=%s, completion=%s, total=%s",
                    chunk.usage.prompt_tokens,
                    chunk.usage.completion_tokens,
                    chunk.usage.total_tokens,
                )

        logger.warning(
            "[DeepSeek] 最终回答生成完成"
        )

    except Exception:

        logger.exception(
            "[DeepSeek] Function Calling 服务发生异常"
        )

        raise

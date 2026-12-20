
from sqlalchemy.orm import Session

from app.services.assistant_service import (
    analyze_overview,
    analyze_stores,
    analyze_products,
    analyze_inventory,
    analyze_pricing,
    analyze_replenishment,
    analyze_decisions,
    analyze_recommendations,
)


# ============================================================
# Function Calling 工具定义
# 所有工具均为只读查询，不允许直接修改数据库
# ============================================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_business_overview",
            "description": (
                "查询企业整体经营总览。"
                "适用于用户询问企业销售额、订单量、销售成本、"
                "毛利润、毛利率等整体经营指标。"
                "本工具只查询企业经营数据，不会修改业务数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_store_analysis",
            "description": (
                "查询各门店经营表现。"
                "适用于用户询问门店销售额、商品销量、"
                "毛利润、毛利率、门店排名和门店经营差异等问题。"
                "本工具只查询门店经营数据，不会修改业务数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_analysis",
            "description": (
                "查询商品销售与盈利分析。"
                "适用于用户询问商品销售额、销量、毛利润、"
                "毛利率、畅销商品、商品盈利能力和商品销售排名等问题。"
                "本工具只查询商品经营数据，不会修改业务数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_inventory_analysis",
            "description": (
                "查询企业实时库存与库存风险。"
                "适用于用户询问当前库存数量、库存价值、"
                "临期商品、过期商品、库存积压和库存风险等问题。"
                "需要区分正常库存、临期库存和过期库存，"
                "不能将过期库存计入可售库存。"
                "本工具只查询库存数据，不会修改业务数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_pricing_recommendations",
            "description": (
                "查询商品动态定价建议。"
                "适用于用户询问商品定价、价格调整、"
                "定价策略、价格优化和待审核定价建议等问题。"
                "需要区分算法推荐价格与当前实际售价，"
                "不能将待审核建议描述为已经执行的价格调整。"
                "本工具只查询定价建议，不会修改商品价格。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_replenishment_plans",
            "description": (
                "查询智能补货计划。"
                "适用于用户询问商品补货数量、预计需求、"
                "安全库存、采购成本、补货计划和待审核补货建议等问题。"
                "需要区分算法预测值与实际销售数据，"
                "不能将待审核补货计划描述为已经完成采购。"
                "本工具只查询补货计划，不会执行采购操作。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_decision_summary",
            "description": (
                "查询企业经营决策汇总。"
                "适用于用户询问当前待处理的经营决策、"
                "待审核定价、待审核补货以及经营决策执行情况等问题。"
                "本工具只查询决策数据，不会执行任何业务操作。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_comprehensive_recommendations",
            "description": (
                "企业级综合经营分析工具，覆盖企业经营总览、门店经营、"
                "商品销售与盈利、实时库存风险、动态定价建议、智能补货计划"
                "以及经营决策汇总等全部核心业务模块。"
                "本工具已经整合其他所有经营分析工具的数据。"
                "当用户询问企业整体经营状况、综合经营诊断、"
                "当前最重要的经营问题、企业经营优化方向、"
                "多模块关联分析或综合决策建议时，必须优先选择本工具。"
                "选择本工具后，不要再同时调用其他独立分析工具。"
                "本工具只查询和分析数据，不会修改业务数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
]


# ============================================================
# 工具名称与实际业务分析函数的映射
# ============================================================

TOOL_HANDLERS = {
    "get_business_overview": analyze_overview,
    "get_store_analysis": analyze_stores,
    "get_product_analysis": analyze_products,
    "get_inventory_analysis": analyze_inventory,
    "get_pricing_recommendations": analyze_pricing,
    "get_replenishment_plans": analyze_replenishment,
    "get_decision_summary": analyze_decisions,
    "get_comprehensive_recommendations": analyze_recommendations,
}


# ============================================================
# 工具执行入口
# 通过白名单调用业务分析函数，不允许模型直接执行 SQL
# ============================================================

def execute_tool(tool_name: str, db: Session) -> str:
    """
    根据工具名称执行对应的业务分析函数。

    Args:
        tool_name: Function Calling 返回的工具名称。
        db: SQLAlchemy 数据库 Session。

    Returns:
        str: 业务分析结果。

    Raises:
        ValueError: 工具名称不在白名单中。
        RuntimeError: 工具执行结果异常。
    """

    handler = TOOL_HANDLERS.get(tool_name)

    if handler is None:
        raise ValueError(f"不允许执行的工具：{tool_name}")

    result = handler(db)

    if result is None:
        return "该项查询已完成，但当前没有可用的分析结果。"

    if not isinstance(result, str):
        result = str(result)

    if not result.strip():
        return "该项查询已完成，但当前没有可用的分析结果。"

    return result

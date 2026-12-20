from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.analytics_service import (
    get_overview,
    get_store_analytics,
    get_product_analytics,
    get_inventory_analytics,
)


ENTERPRISE_ID = 1

# 驾驶舱与 AI 助手统一统计周期
REPORT_START_DATE = date(2026, 11, 20)
REPORT_END_DATE = date(2026, 12, 19)


def to_float(value, default=0.0):
    """安全转换数值，避免数据库 NULL 导致格式化异常。"""
    if value is None:
        return default
    return float(value)


# =========================================================
# 一、意图识别
# =========================================================

def recognize_intent(message: str) -> str:
    """识别用户的经营问题，优先处理综合决策意图。"""

    text_message = message.strip().lower()

    if any(word in text_message for word in [
        "待处理决策", "决策汇总", "决策情况",
        "待审核建议", "待审核决策", "决策中心",
        "处理优先级"
    ]):
        return "decision"

    if any(word in text_message for word in [
        "经营建议", "改善建议", "改善经营",
        "如何优化", "怎么改善", "怎么优化",
        "综合分析", "主要问题", "经营问题"
    ]):
        return "recommendation"

    if any(word in text_message for word in [
        "定价建议", "定价方案", "动态定价", "推荐价格",
        "建议售价", "商品调价", "价格调整", "促销价格",
        "降价建议", "打折建议", "定价"
    ]):
        return "pricing"

    if any(word in text_message for word in [
        "补货建议", "补货计划", "需要补货", "建议补货",
        "补多少", "采购计划", "采购成本", "补货量",
        "智能补货", "补货"
    ]):
        return "replenishment"

    if any(word in text_message for word in [
        "库存", "临期", "过期", "缺货",
        "积压", "库存风险"
    ]):
        return "inventory"

    if any(word in text_message for word in [
        "门店", "哪家店", "哪个店",
        "门店对比", "门店销售"
    ]):
        return "store"

    if any(word in text_message for word in [
        "商品", "产品", "畅销", "滞销",
        "卖得最好", "销量排行"
    ]):
        return "product"

    if any(word in text_message for word in [
        "经营", "销售额", "销售情况",
        "毛利", "营业额", "整体情况"
    ]):
        return "overview"

    return "help"


# =========================================================
# 二、整体经营分析
# =========================================================

def analyze_overview(db: Session) -> str:
    """企业整体经营分析。"""

    data = get_overview(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    sales = data["sales_amount"]
    profit = data["gross_profit"]
    margin = data["gross_margin"]

    return (
        "📊 企业整体经营分析\n\n"
        f"统计周期：{data['start_date']} 至 {data['end_date']}\n\n"
        f"订单数量：{data['order_count']} 笔\n"
        f"商品销量：{data['sales_quantity']:.0f} 件\n"
        f"销售额：¥{sales:,.2f}\n"
        f"销售成本：¥{data['sales_cost']:,.2f}\n"
        f"毛利：¥{profit:,.2f}\n"
        f"毛利率：{margin:.2f}%\n\n"
        "📌 经营解读\n"
        f"本统计周期内，企业实现销售额 ¥{sales:,.2f}，"
        f"毛利 ¥{profit:,.2f}，毛利率为 {margin:.2f}%。\n"
        "建议持续关注销售额、毛利率和库存周转情况，"
        "避免单纯追求销量而忽视盈利能力。"
    )


# =========================================================
# 三、门店经营分析
# =========================================================

def analyze_stores(db: Session) -> str:
    """门店经营对比。"""

    stores = get_store_analytics(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    if not stores:
        return "目前没有查询到门店经营数据。"

    lines = ["🏪 门店经营表现对比\n"]

    for index, store in enumerate(stores, start=1):
        lines.append(
            f"{index}. {store['store_name']}\n"
            f"   销售额：¥{store['sales_amount']:,.2f}\n"
            f"   毛利：¥{store['gross_profit']:,.2f}\n"
            f"   毛利率：{store['gross_margin']:.2f}%\n"
            f"   销量：{store['sales_quantity']:.0f} 件\n"
        )

    best = max(stores, key=lambda item: item["sales_amount"])

    lines.append(
        "📌 分析结论\n"
        f"按照销售额排序，当前表现最好的门店是"
        f"「{best['store_name']}」，"
        f"销售额为 ¥{best['sales_amount']:,.2f}。\n"
        "建议进一步对比各门店的商品结构、库存水平和毛利率，"
        "分析门店之间的经营差异。"
    )

    return "\n".join(lines)


# =========================================================
# 四、商品经营分析
# =========================================================

def analyze_products(db: Session) -> str:
    """商品经营分析。"""

    products = get_product_analytics(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    if not products:
        return "目前没有查询到商品经营数据。"

    sold_products = [
        item for item in products
        if item["sales_quantity"] > 0
    ]

    if not sold_products:
        return "当前统计周期内没有商品销售记录。"

    top_sales = sorted(
        sold_products,
        key=lambda item: item["sales_amount"],
        reverse=True
    )[:5]

    top_profit = sorted(
        sold_products,
        key=lambda item: item["gross_profit"],
        reverse=True
    )[:5]

    lines = [
        "🥐 商品经营分析\n",
        "一、销售额 TOP 5\n"
    ]

    for index, item in enumerate(top_sales, start=1):
        lines.append(
            f"{index}. {item['product_name']}\n"
            f"   销售额：¥{item['sales_amount']:,.2f}\n"
            f"   销量：{item['sales_quantity']:.0f} 件\n"
        )

    lines.append("二、毛利 TOP 5\n")

    for index, item in enumerate(top_profit, start=1):
        lines.append(
            f"{index}. {item['product_name']}\n"
            f"   毛利：¥{item['gross_profit']:,.2f}\n"
            f"   毛利率：{item['gross_margin']:.2f}%\n"
        )

    lines.append(
        "📌 经营建议\n"
        "可以重点关注高销售额商品的库存保障，"
        "同时分析高毛利商品的销售潜力。\n"
        "销售额高不代表毛利一定高，建议结合毛利率进行商品经营决策。"
    )

    return "\n".join(lines)


# =========================================================
# 五、库存风险分析
# =========================================================

def analyze_inventory(db: Session) -> str:
    """库存风险分析。"""

    data = get_inventory_analytics(db)

    total = data["inventory_quantity"]
    expiring = data["expiring_quantity"]
    expired = data["expired_quantity"]

    lines = [
        "📦 当前库存分析\n",
        f"库存批次：{data['batch_count']} 个\n",
        f"库存数量：{total:.0f} 件\n",
        f"库存价值：¥{data['inventory_value']:,.2f}\n",
        f"临期库存：{expiring:.0f} 件\n",
        f"过期库存：{expired:.0f} 件\n",
        f"损耗登记次数：{data['wastage_count']} 次\n",
        f"损耗登记数量：{data['wastage_quantity']:.0f} 件\n",
        f"损耗金额：¥{data['wastage_amount']:,.2f}\n",
    ]

    lines.append("📌 库存风险提示")

    if expired > 0:
        lines.append(
            f"⚠️ 当前存在 {expired:.0f} 件过期库存，"
            "应优先核查并停止销售。"
        )

    if expiring > 0:
        lines.append(
            f"⚠️ 当前有 {expiring:.0f} 件临期库存，"
            "建议优先安排销售，并评估是否需要促销处理。"
        )

    if expired == 0 and expiring == 0:
        lines.append("当前统计口径下，没有识别到过期或临期库存。")

    if data["wastage_count"] == 0:
        lines.append(
            "当前没有损耗登记记录。注意："
            "没有损耗登记不代表实际没有发生损耗。"
        )

    return "\n".join(lines)


# =========================================================
# 六、定价建议查询
# =========================================================

def get_pricing_data(db: Session):
    """查询企业定价建议。"""

    sql = text("""
        SELECT
            pr.id,
            pr.recommendation_no,
            s.store_name,
            p.product_name,
            ib.batch_no,
            pr.original_price,
            pr.current_quantity,
            pr.days_to_expiry,
            pr.recommended_price,
            pr.expected_sales_quantity,
            pr.expected_revenue,
            pr.expected_profit,
            pr.decision_reason,
            pr.status,
            pr.selected_price
        FROM pricing_recommendation pr
        JOIN store s ON pr.store_id = s.id
        JOIN product p ON pr.product_id = p.id
        LEFT JOIN inventory_batch ib
            ON pr.inventory_batch_id = ib.id
        WHERE pr.enterprise_id = :enterprise_id
        ORDER BY pr.id DESC
    """)

    return db.execute(
        sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()


def analyze_pricing(db: Session) -> str:
    """定价建议分析。"""

    recommendations = get_pricing_data(db)

    if not recommendations:
        return (
            "💰 当前没有查询到定价建议。\n\n"
            "可以先在智能决策中心生成动态定价建议。"
        )

    pending = [
        item for item in recommendations
        if item["status"] == 0
    ]

    approved = [
        item for item in recommendations
        if item["status"] == 1
    ]

    rejected = [
        item for item in recommendations
        if item["status"] == 2
    ]

    lines = [
        "💰 动态定价建议分析\n",
        f"定价建议总数：{len(recommendations)} 条\n",
        f"待审核：{len(pending)} 条\n",
        f"已采纳：{len(approved)} 条\n",
        f"已拒绝：{len(rejected)} 条\n",
    ]

    if pending:
        lines.append("\n一、待审核定价建议\n")

        for index, item in enumerate(pending[:8], start=1):
            lines.append(
                f"{index}. {item['product_name']} - {item['store_name']}\n"
                f"   批次：{item['batch_no'] or '未关联'}\n"
                f"   原价：¥{to_float(item['original_price']):.2f}\n"
                f"   推荐售价：¥{to_float(item['recommended_price']):.2f}\n"
                f"   当前库存：{to_float(item['current_quantity']):.0f} 件\n"
                f"   距离到期：{item['days_to_expiry']} 天\n"
                f"   预计销量：{to_float(item['expected_sales_quantity']):.0f} 件\n"
                f"   预计收入：¥{to_float(item['expected_revenue']):,.2f}\n"
                f"   预计综合收益：¥{to_float(item['expected_profit']):,.2f}\n"
                f"   建议编号：{item['id']}\n"
            )

        if len(pending) > 8:
            lines.append(
                f"另有 {len(pending) - 8} 条待审核建议未在本次展示。\n"
            )

        lines.append(
            "📌 分析提示\n"
            "定价算法综合考虑预计销售毛利和库存报废损失，"
            "推荐价格属于算法估算结果，实际售价仍需人工审核。"
        )

    else:
        lines.append("\n目前没有待审核的定价建议。")

    return "\n".join(lines)


# =========================================================
# 七、补货计划查询
# =========================================================

def get_replenishment_data(db: Session):
    """查询企业智能补货计划。"""

    sql = text("""
        SELECT
            rp.id,
            rp.plan_no,
            s.store_name,
            p.product_name,
            rp.plan_date,
            rp.current_stock,
            rp.in_transit_stock,
            rp.predicted_demand,
            rp.safety_stock,
            rp.suggested_quantity,
            rp.suggested_purchase_cost,
            rp.forecast_days,
            rp.algorithm_version,
            rp.decision_reason,
            rp.status
        FROM replenishment_plan rp
        JOIN store s ON rp.store_id = s.id
        JOIN product p ON rp.product_id = p.id
        WHERE rp.enterprise_id = :enterprise_id
        ORDER BY rp.id DESC
    """)

    return db.execute(
        sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()


def analyze_replenishment(db: Session) -> str:
    """补货计划分析。"""

    plans = get_replenishment_data(db)

    if not plans:
        return (
            "📦 当前没有查询到智能补货计划。\n\n"
            "可以先在智能决策中心生成补货计划。"
        )

    pending = [
        item for item in plans
        if item["status"] == 0
    ]

    approved = [
        item for item in plans
        if item["status"] == 1
    ]

    rejected = [
        item for item in plans
        if item["status"] == 2
    ]

    total_quantity = sum(
        to_float(item["suggested_quantity"])
        for item in pending
    )

    total_cost = sum(
        to_float(item["suggested_purchase_cost"])
        for item in pending
    )

    lines = [
        "📦 智能补货计划分析\n",
        f"补货计划总数：{len(plans)} 条\n",
        f"待审核：{len(pending)} 条\n",
        f"已采纳：{len(approved)} 条\n",
        f"已拒绝：{len(rejected)} 条\n",
        f"待审核建议补货总量：{total_quantity:.0f} 件\n",
        f"待审核预计采购成本：¥{total_cost:,.2f}\n",
    ]

    if pending:
        lines.append("\n一、待审核补货计划\n")

        for index, item in enumerate(pending[:10], start=1):
            lines.append(
                f"{index}. {item['product_name']} - {item['store_name']}\n"
                f"   当前有效库存：{to_float(item['current_stock']):.0f} 件\n"
                f"   在途库存：{to_float(item['in_transit_stock']):.0f} 件\n"
                f"   预测需求：{to_float(item['predicted_demand']):.0f} 件\n"
                f"   安全库存：{to_float(item['safety_stock']):.0f} 件\n"
                f"   建议补货量：{to_float(item['suggested_quantity']):.0f} 件\n"
                f"   预计采购成本：¥{to_float(item['suggested_purchase_cost']):,.2f}\n"
                f"   计划编号：{item['id']}\n"
            )

        if len(pending) > 10:
            lines.append(
                f"另有 {len(pending) - 10} 条待审核计划未在本次展示。\n"
            )

        lines.append(
            "📌 算法说明\n"
            "当前算法根据近30天日均销量预测未来7天需求，"
            "并额外设置3天安全库存。\n"
            "目前在途库存按0计算，实际采购前应核对采购在途情况。"
        )

    else:
        lines.append("\n目前没有待审核的补货计划。")

    return "\n".join(lines)


# =========================================================
# 八、决策中心汇总
# =========================================================

def analyze_decisions(db: Session) -> str:
    """汇总定价和补货决策状态。"""

    pricing = get_pricing_data(db)
    replenishment = get_replenishment_data(db)

    pricing_pending = [
        item for item in pricing if item["status"] == 0
    ]

    pricing_approved = [
        item for item in pricing if item["status"] == 1
    ]

    pricing_rejected = [
        item for item in pricing if item["status"] == 2
    ]

    replenishment_pending = [
        item for item in replenishment if item["status"] == 0
    ]

    replenishment_approved = [
        item for item in replenishment if item["status"] == 1
    ]

    replenishment_rejected = [
        item for item in replenishment if item["status"] == 2
    ]

    pending_quantity = sum(
        to_float(item["suggested_quantity"])
        for item in replenishment_pending
    )

    pending_cost = sum(
        to_float(item["suggested_purchase_cost"])
        for item in replenishment_pending
    )

    lines = [
        "🧠 智能决策中心汇总\n",
        "一、动态定价\n",
        f"建议总数：{len(pricing)} 条\n",
        f"待审核：{len(pricing_pending)} 条\n",
        f"已采纳：{len(pricing_approved)} 条\n",
        f"已拒绝：{len(pricing_rejected)} 条\n",
        "\n二、智能补货\n",
        f"计划总数：{len(replenishment)} 条\n",
        f"待审核：{len(replenishment_pending)} 条\n",
        f"已采纳：{len(replenishment_approved)} 条\n",
        f"已拒绝：{len(replenishment_rejected)} 条\n",
        f"待审核补货数量：{pending_quantity:.0f} 件\n",
        f"待审核采购成本：¥{pending_cost:,.2f}\n",
    ]

    total_pending = (
        len(pricing_pending)
        + len(replenishment_pending)
    )

    lines.append("\n📌 决策处理建议")

    if total_pending > 0:
        lines.append(
            f"当前共有 {total_pending} 条待处理决策。"
        )

        if pricing_pending:
            lines.append(
                f"其中定价建议 {len(pricing_pending)} 条，"
                "建议优先核查临近到期的商品批次。"
            )

        if replenishment_pending:
            lines.append(
                f"补货计划 {len(replenishment_pending)} 条，"
                f"涉及预计采购成本 ¥{pending_cost:,.2f}，"
                "建议结合门店库存和资金预算审核。"
            )
    else:
        lines.append("当前没有待处理的定价或补货决策。")

    lines.append(
        "\n注意：本助手只负责查询和分析，"
        "不会自动采纳、拒绝或执行采购及定价操作。"
    )

    return "\n".join(lines)


# =========================================================
# 九、综合经营分析与改善建议
# =========================================================

def analyze_recommendations(db: Session) -> str:
    """
    综合经营分析工具。

    将企业销售、门店、商品、库存、定价和补货数据
    汇总为一份结构化经营分析材料，供 AI 进一步诊断。
    """

    # -----------------------------------------------------
    # 1. 获取各模块数据
    # -----------------------------------------------------

    overview = get_overview(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    inventory = get_inventory_analytics(db)

    products = get_product_analytics(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    stores = get_store_analytics(
        db,
        REPORT_START_DATE,
        REPORT_END_DATE
    )

    pricing = get_pricing_data(db)
    replenishment = get_replenishment_data(db)

    sold_products = [
        item for item in products
        if to_float(item["sales_quantity"]) > 0
    ]

    # 统计周期天数由日期计算，避免模型自行计算出错。
    report_days = (
        REPORT_END_DATE - REPORT_START_DATE
    ).days + 1

    # 明细展示条数统一由后端控制，并将展示/未展示数量明确提供给 AI。
    pricing_display_limit = 10
    replenishment_display_limit = 12

    # -----------------------------------------------------
    # 2. 计算基础指标
    # -----------------------------------------------------

    expired_quantity = to_float(
        inventory["expired_quantity"]
    )

    expiring_quantity = to_float(
        inventory["expiring_quantity"]
    )

    inventory_quantity = to_float(
        inventory["inventory_quantity"]
    )

    # 这里仅计算未被当前过期/临期规则归类的数量，
    # 不代表这些库存一定正常或可销售。
    unclassified_quantity = max(
        0,
        inventory_quantity
        - expired_quantity
        - expiring_quantity
    )

    pricing_pending = [
        item for item in pricing
        if item["status"] == 0
    ]

    pricing_approved = [
        item for item in pricing
        if item["status"] == 1
    ]

    pricing_rejected = [
        item for item in pricing
        if item["status"] == 2
    ]

    replenishment_pending = [
        item for item in replenishment
        if item["status"] == 0
    ]

    replenishment_approved = [
        item for item in replenishment
        if item["status"] == 1
    ]

    replenishment_rejected = [
        item for item in replenishment
        if item["status"] == 2
    ]

    pending_purchase_quantity = sum(
        to_float(item["suggested_quantity"])
        for item in replenishment_pending
    )

    pending_purchase_cost = sum(
        to_float(item["suggested_purchase_cost"])
        for item in replenishment_pending
    )

    # 定价预计收入和预计综合收益由 Python 汇总，
    # 不让大模型根据明细自行心算，避免出现加总误差。
    pricing_pending_expected_revenue = sum(
        to_float(item["expected_revenue"])
        for item in pricing_pending
    )

    pricing_pending_expected_profit = sum(
        to_float(item["expected_profit"])
        for item in pricing_pending
    )

    pricing_displayed_count = min(
        len(pricing_pending),
        pricing_display_limit
    )

    pricing_undisplayed_count = (
        len(pricing_pending) - pricing_displayed_count
    )

    replenishment_displayed_count = min(
        len(replenishment_pending),
        replenishment_display_limit
    )

    replenishment_undisplayed_count = (
        len(replenishment_pending) - replenishment_displayed_count
    )

    # -----------------------------------------------------
    # 3. 商品排序
    # -----------------------------------------------------

    products_by_sales = sorted(
        sold_products,
        key=lambda item: to_float(item["sales_amount"]),
        reverse=True
    )

    products_by_profit = sorted(
        sold_products,
        key=lambda item: to_float(item["gross_profit"]),
        reverse=True
    )

    products_by_margin = sorted(
        sold_products,
        key=lambda item: to_float(item["gross_margin"])
    )

    # 低毛利率商品：只展示有销售记录的商品
    low_margin_products = products_by_margin[:5]

    # -----------------------------------------------------
    # 4. 门店排序
    # -----------------------------------------------------

    stores_by_sales = sorted(
        stores,
        key=lambda item: to_float(item["sales_amount"]),
        reverse=True
    )

    # -----------------------------------------------------
    # 5. 待审核决策排序
    # -----------------------------------------------------

    pricing_pending_sorted = sorted(
        pricing_pending,
        key=lambda item: to_float(
            item["days_to_expiry"],
            default=999999
        )
    )

    replenishment_pending_sorted = sorted(
        replenishment_pending,
        key=lambda item: to_float(item["suggested_purchase_cost"]),
        reverse=True
    )

    # -----------------------------------------------------
    # 6. 开始组织综合分析数据
    # -----------------------------------------------------

    lines = [
        "💡 BakeMind AI 企业综合经营分析数据\n",
        "本工具为企业级综合分析工具，整合销售、门店、商品、"
        "库存、动态定价和智能补货六个业务模块。\n",

        "\n==================================================",
        "\n一、企业整体经营情况\n",
        "==================================================\n",

        f"统计周期：{overview['start_date']} 至 {overview['end_date']}\n",
        f"统计天数：{report_days} 天（由开始日期和结束日期自动计算，含首尾两天）\n",
        f"订单数量：{overview['order_count']} 笔\n",
        f"商品销量：{to_float(overview['sales_quantity']):.0f} 件\n",
        f"销售额：¥{to_float(overview['sales_amount']):,.2f}\n",
        f"销售成本：¥{to_float(overview['sales_cost']):,.2f}\n",
        f"毛利：¥{to_float(overview['gross_profit']):,.2f}\n",
        f"毛利率：{to_float(overview['gross_margin']):.2f}%\n",

        "\n==================================================",
        "\n二、门店经营明细\n",
        "==================================================\n",
        f"门店数量：{len(stores)} 家\n",
        "以下为全部门店的经营数据，按销售额从高到低排列。\n",
    ]

    if stores_by_sales:
        for index, store in enumerate(stores_by_sales, start=1):
            lines.append(
                f"\n{index}. {store['store_name']}\n"
                f"   订单数：{store['order_count']} 笔\n"
                f"   销量：{to_float(store['sales_quantity']):.0f} 件\n"
                f"   销售额：¥{to_float(store['sales_amount']):,.2f}\n"
                f"   销售成本：¥{to_float(store['sales_cost']):,.2f}\n"
                f"   毛利：¥{to_float(store['gross_profit']):,.2f}\n"
                f"   毛利率：{to_float(store['gross_margin']):.2f}%\n"
            )
    else:
        lines.append("当前没有门店经营数据。\n")

    # -----------------------------------------------------
    # 7. 商品经营明细
    # -----------------------------------------------------

    lines.extend([
        "\n==================================================",
        "\n三、商品盈利能力分析\n",
        "==================================================\n",
        f"有销售记录的商品数量：{len(sold_products)} 种\n",

        "\n（一）销售额 TOP 10\n",
    ])

    if products_by_sales:
        for index, item in enumerate(products_by_sales[:10], start=1):
            lines.append(
                f"\n{index}. {item['product_name']}\n"
                f"   销量：{to_float(item['sales_quantity']):.0f} 件\n"
                f"   销售额：¥{to_float(item['sales_amount']):,.2f}\n"
                f"   销售成本：¥{to_float(item['sales_cost']):,.2f}\n"
                f"   毛利：¥{to_float(item['gross_profit']):,.2f}\n"
                f"   毛利率：{to_float(item['gross_margin']):.2f}%\n"
            )
    else:
        lines.append("当前没有商品销售记录。\n")

    lines.append("\n（二）毛利 TOP 10\n")

    for index, item in enumerate(products_by_profit[:10], start=1):
        lines.append(
            f"\n{index}. {item['product_name']}\n"
            f"   销量：{to_float(item['sales_quantity']):.0f} 件\n"
            f"   销售额：¥{to_float(item['sales_amount']):,.2f}\n"
            f"   毛利：¥{to_float(item['gross_profit']):,.2f}\n"
            f"   毛利率：{to_float(item['gross_margin']):.2f}%\n"
        )

    lines.append("\n（三）低毛利率商品 TOP 5\n")

    for index, item in enumerate(low_margin_products, start=1):
        lines.append(
            f"\n{index}. {item['product_name']}\n"
            f"   销量：{to_float(item['sales_quantity']):.0f} 件\n"
            f"   销售额：¥{to_float(item['sales_amount']):,.2f}\n"
            f"   毛利：¥{to_float(item['gross_profit']):,.2f}\n"
            f"   毛利率：{to_float(item['gross_margin']):.2f}%\n"
        )

    # -----------------------------------------------------
    # 8. 库存风险
    # -----------------------------------------------------

    lines.extend([
        "\n==================================================",
        "\n四、库存风险分析\n",
        "==================================================\n",

        f"库存批次：{inventory['batch_count']} 个\n",
        f"库存总数量：{inventory_quantity:.0f} 件\n",
        f"库存价值：¥{to_float(inventory['inventory_value']):,.2f}\n",
        f"过期库存：{expired_quantity:.0f} 件\n",
        f"临期库存：{expiring_quantity:.0f} 件\n",
        f"未被当前过期/临期规则归类的库存：{unclassified_quantity:.0f} 件\n",
        f"损耗登记次数：{inventory['wastage_count']} 次\n",
        f"损耗登记数量：{to_float(inventory['wastage_quantity']):.0f} 件\n",
        f"损耗登记金额：¥{to_float(inventory['wastage_amount']):,.2f}\n",
    ])

    if expired_quantity > 0:
        lines.append(
            "\n⚠️ 库存风险：存在过期库存，"
            "应优先核查对应批次并停止销售，不能将其计入可销售库存。\n"
        )

    if expiring_quantity > 0:
        lines.append(
            "\n⚠️ 库存风险：存在临期库存，"
            "应结合剩余保质期、销售速度和定价建议制定处理方案。\n"
        )

    if unclassified_quantity > 0:
        lines.append(
            "\n⚠️ 库存核查：部分库存没有被当前过期或临期规则归类，"
            "不能直接认定为正常可售库存，应进一步核对批次和保质期。\n"
        )

    if inventory["wastage_count"] == 0:
        lines.append(
            "\n注意：当前没有损耗登记记录，"
            "但这不代表实际经营中没有发生损耗。\n"
        )

    # -----------------------------------------------------
    # 9. 动态定价建议明细
    # -----------------------------------------------------

    lines.extend([
        "\n==================================================",
        "\n五、动态定价决策分析\n",
        "==================================================\n",

        f"定价建议总数：{len(pricing)} 条\n",
        f"待审核：{len(pricing_pending)} 条\n",
        f"已采纳：{len(pricing_approved)} 条\n",
        f"已拒绝：{len(pricing_rejected)} 条\n",
        f"待审核建议预计收入合计：¥{pricing_pending_expected_revenue:,.2f}\n",
        f"待审核建议预计综合收益合计：¥{pricing_pending_expected_profit:,.2f}\n",
        f"待审核定价明细展示：{pricing_displayed_count} 条\n",
        f"待审核定价明细未展示：{pricing_undisplayed_count} 条\n",
        "说明：以上预计收入和预计综合收益均为后端对全部待审核记录求和的结果，"
        "不是实际已实现收入或利润。\n",
    ])

    if pricing_pending:
        lines.append(
            "\n（一）待审核定价建议明细"
            "（优先展示距离到期时间较短的记录）\n"
        )

        for index, item in enumerate(
            pricing_pending_sorted[:pricing_display_limit],
            start=1
        ):
            original_price = to_float(item["original_price"])
            recommended_price = to_float(item["recommended_price"])

            if original_price > 0:
                price_change_rate = (
                    recommended_price - original_price
                ) / original_price * 100
            else:
                price_change_rate = 0

            lines.append(
                f"\n{index}. {item['product_name']} - {item['store_name']}\n"
                f"   建议ID：{item['id']}\n"
                f"   建议编号：{item['recommendation_no']}\n"
                f"   库存批次：{item['batch_no'] or '未关联'}\n"
                f"   原价：¥{original_price:.2f}\n"
                f"   推荐售价：¥{recommended_price:.2f}\n"
                f"   价格变化幅度：{price_change_rate:.2f}%\n"
                f"   当前库存：{to_float(item['current_quantity']):.0f} 件\n"
                f"   距离到期：{item['days_to_expiry']} 天\n"
                f"   预计销量：{to_float(item['expected_sales_quantity']):.0f} 件\n"
                f"   预计收入：¥{to_float(item['expected_revenue']):,.2f}\n"
                f"   预计综合收益：¥{to_float(item['expected_profit']):,.2f}\n"
                f"   决策原因：{item['decision_reason'] or '未提供'}\n"
            )

        if pricing_undisplayed_count > 0:
            lines.append(
                f"\n另有 {pricing_undisplayed_count} 条待审核定价建议未展示；"
                "上述汇总金额仍包含全部待审核建议。\n"
            )
    else:
        lines.append("\n当前没有待审核的定价建议。\n")

    # -----------------------------------------------------
    # 10. 智能补货计划明细
    # -----------------------------------------------------

    lines.extend([
        "\n==================================================",
        "\n六、智能补货决策分析\n",
        "==================================================\n",

        f"补货计划总数：{len(replenishment)} 条\n",
        f"待审核：{len(replenishment_pending)} 条\n",
        f"已采纳：{len(replenishment_approved)} 条\n",
        f"已拒绝：{len(replenishment_rejected)} 条\n",
        f"待审核建议补货总量：{pending_purchase_quantity:.0f} 件\n",
        f"待审核预计采购成本：¥{pending_purchase_cost:,.2f}\n",
        f"待审核补货明细展示：{replenishment_displayed_count} 条\n",
        f"待审核补货明细未展示：{replenishment_undisplayed_count} 条\n",
        "说明：待审核建议补货总量和预计采购成本均按全部待审核计划汇总，"
        "不只统计本次展示的明细。\n",
    ])

    if replenishment_pending:
        lines.append(
            "\n（一）待审核补货计划明细"
            "（按预计采购成本从高到低排列）\n"
        )

        for index, item in enumerate(
            replenishment_pending_sorted[:replenishment_display_limit],
            start=1
        ):
            lines.append(
                f"\n{index}. {item['product_name']} - {item['store_name']}\n"
                f"   计划ID：{item['id']}\n"
                f"   计划编号：{item['plan_no']}\n"
                f"   计划日期：{item['plan_date']}\n"
                f"   当前有效库存：{to_float(item['current_stock']):.0f} 件\n"
                f"   在途库存：{to_float(item['in_transit_stock']):.0f} 件\n"
                f"   预测需求：{to_float(item['predicted_demand']):.0f} 件\n"
                f"   安全库存：{to_float(item['safety_stock']):.0f} 件\n"
                f"   建议补货量：{to_float(item['suggested_quantity']):.0f} 件\n"
                f"   预计采购成本：¥{to_float(item['suggested_purchase_cost']):,.2f}\n"
                f"   预测天数：{item['forecast_days']} 天\n"
                f"   算法版本：{item['algorithm_version']}\n"
                f"   决策原因：{item['decision_reason'] or '未提供'}\n"
            )

        if replenishment_undisplayed_count > 0:
            lines.append(
                f"\n另有 {replenishment_undisplayed_count} 条待审核补货计划未展示；"
                "上述补货数量和采购成本汇总仍包含全部待审核计划。\n"
            )
    else:
        lines.append("\n当前没有待审核的补货计划。\n")

    # -----------------------------------------------------
    # 11. 数据口径与分析任务
    # -----------------------------------------------------

    lines.extend([
        "\n==================================================",
        "\n七、数据口径与分析要求\n",
        "==================================================\n",

        "1. 销售额、销量、销售成本、毛利和门店商品表现："
        f"统计周期为 {REPORT_START_DATE} 至 {REPORT_END_DATE}，"
        f"共 {report_days} 天（含首尾日期）。\n",

        "2. 库存、定价建议和补货计划：使用当前数据库实时记录，"
        "不是上述历史销售统计周期内的历史快照。\n",

        "3. 过期库存不能计入可销售库存；"
        "未被过期或临期规则归类的库存也不能直接认定为正常库存。\n",

        "4. 损耗登记数量为0或没有损耗登记记录，"
        "不代表实际经营中没有发生损耗。\n",

        "5. 定价建议中的预计收入和预计综合收益是算法估算值，"
        "不是已经实现的实际收入或利润。待审核预计收入合计、"
        "待审核预计综合收益合计已由后端直接计算，应以本报告给出的汇总数为准，"
        "不要重新心算或改写数值。\n",

        "6. 补货建议中的采购成本是算法估算值，"
        "不是已经发生的实际采购支出。待审核补货数量和预计采购成本"
        "已由后端按全部待审核计划汇总，应以本报告给出的汇总数为准。\n",

        "7. 当前补货算法使用历史销量预测需求，"
        "不能将预测需求等同于未来实际销量。\n",

        "8. 定价明细最多展示 "
        f"{pricing_display_limit} 条，实际展示 {pricing_displayed_count} 条，"
        f"未展示 {pricing_undisplayed_count} 条；"
        "补货明细最多展示 "
        f"{replenishment_display_limit} 条，实际展示 {replenishment_displayed_count} 条，"
        f"未展示 {replenishment_undisplayed_count} 条。"
        "明细展示数量不等于记录总数，汇总指标按全部待审核记录计算。\n",

        "9. 待审核只表示当前记录的审核状态，"
        "不能仅凭待审核数量判断审批积压、审批延误或业务执行失败；"
        "判断这些问题还需要审核时间、处理时限等数据。\n",

        "10. 已采纳只表示决策状态已变更，"
        "不能据此认定定价已实际上线或采购已完成；"
        "判断采购执行情况还需要采购订单、入库记录等数据。\n",

        "\n==================================================",
        "\n八、交给 AI 的综合经营诊断任务\n",
        "==================================================\n",

        "请基于以上真实数据库查询结果，完成以下任务：\n",

        "1. 找出企业当前最需要解决的五个经营问题，"
        "按照经营影响和紧急程度排序。\n",

        "2. 每个问题必须引用具体数据，"
        "说明涉及的门店、商品、库存或决策记录。\n",

        "3. 分析不同业务模块之间的关联，"
        "例如商品销售表现与库存风险、"
        "临期库存与动态定价、门店需求与补货计划之间的关系。\n",

        "4. 给出可执行的改善措施，"
        "明确建议优先级、执行对象和预期改善方向。\n",

        "5. 区分已经发生的经营问题、"
        "算法预测风险和需要进一步核实的问题。\n",

        "6. 不得编造数据库中不存在的商品、门店、数值或经营事实；"
        "如果数据不足以支持某项判断，必须明确说明。\n",

        "7. 不要仅仅重复数据，"
        "应当解释数据反映了什么问题，以及为什么应该优先处理。\n",

        "8. 必须准确使用后端提供的统计天数、"
        "定价预计收入/预计综合收益合计、补货数量/采购成本合计"
        "以及明细展示/未展示数量；不得自行重新计算这些汇总值。\n",

        "9. 不得仅凭待审核数量或已采纳数量，"
        "断言存在审批积压、审批延误、采购已完成或采购执行失败。"
        "缺少审核时间、采购订单或入库记录时，应明确标记为待核实。\n",

        "\n注意：本工具只提供查询和分析，"
        "不会自动修改商品价格、采纳定价建议或执行采购操作。\n",
    ])

    return "\n".join(lines)


# =========================================================
# 十、统一聊天入口
# =========================================================

def chat(db: Session, message: str) -> dict:
    """AI经营助手统一入口。"""

    intent = recognize_intent(message)

    handlers = {
        "overview": analyze_overview,
        "store": analyze_stores,
        "product": analyze_products,
        "inventory": analyze_inventory,
        "recommendation": analyze_recommendations,
        "pricing": analyze_pricing,
        "replenishment": analyze_replenishment,
        "decision": analyze_decisions,
    }

    if intent == "help":
        answer = (
            "你好！我是 BakeMind AI 经营助手。🤖\n\n"
            "我可以根据企业数据库中的经营数据回答问题，例如：\n\n"
            "📊 最近一个月整体经营情况怎么样？\n"
            "🏪 哪家门店销售额最高？\n"
            "🥐 哪些商品卖得最好？\n"
            "📦 当前库存有哪些风险？\n"
            "💰 目前有哪些待处理的定价建议？\n"
            "🛒 哪些商品需要补货？建议补多少？\n"
            "🧠 当前有哪些待处理决策？\n"
            "💡 根据近期经营数据，有什么改善建议？"
        )
    else:
        answer = handlers[intent](db)

    return {
        "answer": answer,
        "intent": intent,
        "source": "MySQL经营数据库",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }

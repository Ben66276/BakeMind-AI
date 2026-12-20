from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text
from sqlalchemy.orm import Session


# 算法版本
ALGORITHM_VERSION = "pricing_v1.1"

# 需求预测参数
# 保守需求系数：避免直接将历史日均销量视为未来确定销量
BASE_DEMAND_FACTOR = Decimal("0.80")

# 不同折扣对应的需求提升系数
DISCOUNT_OPTIONS = [
    ("原价", Decimal("1.00"), Decimal("1.00")),
    ("轻度折扣", Decimal("0.90"), Decimal("1.15")),
    ("深度折扣", Decimal("0.80"), Decimal("1.30")),
]


def money(value):
    """金额保留两位小数"""
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def quantity(value):
    """数量保留三位小数"""
    return Decimal(str(value)).quantize(
        Decimal("0.001"),
        rounding=ROUND_HALF_UP
    )


def get_pricing_candidates(db: Session):
    """
    查询未来3天内到期且仍有库存的批次，
    同时统计对应门店、商品最近30天的销量。
    """

    sql = text("""
        WITH sales AS (
            SELECT
                so.store_id,
                soi.product_id,
                SUM(soi.quantity) AS sales_quantity
            FROM sales_order_item soi
            JOIN sales_order so
                ON soi.sales_order_id = so.id
            WHERE so.enterprise_id = 1
              AND so.status = 1
              AND so.order_time >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
              AND so.order_time < DATE_ADD(CURDATE(), INTERVAL 1 DAY)
            GROUP BY
                so.store_id,
                soi.product_id
        )
        SELECT
            ib.id AS batch_id,
            ib.enterprise_id,
            ib.store_id,
            ib.product_id,
            ib.batch_no,
            ib.remaining_quantity,
            ib.expiry_date,
            p.product_name,
            p.sale_price,
            p.cost_price,
            s.sales_quantity
        FROM inventory_batch ib
        JOIN product p
            ON ib.product_id = p.id
        LEFT JOIN sales s
            ON s.store_id = ib.store_id
            AND s.product_id = ib.product_id
        WHERE ib.enterprise_id = 1
          AND ib.remaining_quantity > 0
          AND DATE(ib.expiry_date) >= CURDATE()
          AND DATE(ib.expiry_date) <= DATE_ADD(CURDATE(), INTERVAL 3 DAY)
          AND p.status = 1
        ORDER BY ib.expiry_date ASC
    """)

    return db.execute(sql).mappings().all()


def calculate_pricing_options(
    stock,
    original_price,
    cost_price,
    daily_sales,
    days_to_expiry
):
    """
    计算原价、9折、8折三个候选方案。

    综合预期收益 =
    预计销售毛利 - 预计报废损失
    """

    options = []

    # 保守预测未来可实现的正常需求
    conservative_daily_demand = (
        daily_sales * BASE_DEMAND_FACTOR
    )

    # 剩余销售天数
    selling_days = Decimal(days_to_expiry + 1)

    for option_name, multiplier, demand_multiplier in DISCOUNT_OPTIONS:

        candidate_price = money(
            original_price * multiplier
        )

        # 不允许售价低于成本价
        candidate_price = max(
            candidate_price,
            cost_price
        )

        # 预测不同价格下的需求
        predicted_demand = (
            conservative_daily_demand
            * selling_days
            * demand_multiplier
        )

        # 实际预计销售量不能超过库存
        expected_sales = quantity(
            min(predicted_demand, stock)
        )

        # 预计报废数量
        expected_wastage = quantity(
            max(stock - expected_sales, Decimal("0"))
        )

        # 预计销售收入
        expected_revenue = money(
            candidate_price * expected_sales
        )

        # 预计销售成本
        expected_cost = money(
            cost_price * expected_sales
        )

        # 预计销售毛利
        expected_gross_profit = money(
            expected_revenue - expected_cost
        )

        # 预计报废损失
        expected_wastage_loss = money(
            cost_price * expected_wastage
        )

        # 综合预期收益
        expected_profit = money(
            expected_gross_profit - expected_wastage_loss
        )

        options.append({
            "option_name": option_name,
            "candidate_price": candidate_price,
            "expected_sales_quantity": expected_sales,
            "expected_revenue": expected_revenue,
            "expected_cost": expected_cost,
            "expected_gross_profit": expected_gross_profit,
            "expected_wastage_quantity": expected_wastage,
            "expected_wastage_loss": expected_wastage_loss,
            "expected_profit": expected_profit,
        })

    return options


def select_best_option(options):
    """
    选择综合预期收益最高的方案。

    如果收益相同，优先选择价格更高的方案，
    避免没有必要的降价。
    """

    return max(
        options,
        key=lambda option: (
            option["expected_profit"],
            option["candidate_price"]
        )
    )


def build_decision_reason(
    product_name,
    batch_no,
    stock,
    days_to_expiry,
    daily_sales,
    options,
    recommended
):
    """生成可解释的定价决策原因"""

    original_option = next(
        option for option in options
        if option["option_name"] == "原价"
    )

    reason = (
        f"商品：{product_name}；"
        f"批次：{batch_no}；"
        f"剩余库存：{stock}件；"
        f"距离到期：{days_to_expiry}天；"
        f"近30天日均销量：{daily_sales:.2f}件；"
        f"采用0.8保守需求系数进行需求预测。"
    )

    if recommended["option_name"] == "原价":
        reason += (
            "原价方案综合预期收益最高，"
            "没有必要通过降价牺牲销售毛利。"
        )
    else:
        profit_difference = money(
            recommended["expected_profit"]
            - original_option["expected_profit"]
        )

        reason += (
            f"库存存在一定销售压力，"
            f"{recommended['option_name']}方案预计能够改善"
            f"商品销售表现；"
            f"其综合预期收益比原价方案高"
            f"¥{profit_difference}，因此选择该方案。"
        )

    if recommended["candidate_price"] <= money(
        recommended["expected_cost"] /
        max(recommended["expected_sales_quantity"], Decimal("0.001"))
    ):
        reason += "注意：该方案单位销售价格接近成本，需关注利润空间。"

    return reason


def save_pricing_options(
    db: Session,
    recommendation_id,
    options,
    recommended
):
    """保存三个候选价格方案"""

    # 只删除当前待审核建议对应的旧候选方案
    db.execute(
        text("""
            DELETE FROM pricing_option
            WHERE recommendation_id = :recommendation_id
        """),
        {
            "recommendation_id": recommendation_id
        }
    )

    for option in options:

        db.execute(
            text("""
                INSERT INTO pricing_option (
                    recommendation_id,
                    option_name,
                    candidate_price,
                    expected_sales_quantity,
                    expected_revenue,
                    expected_cost,
                    expected_gross_profit,
                    expected_wastage_quantity,
                    expected_wastage_loss,
                    is_recommended
                )
                VALUES (
                    :recommendation_id,
                    :option_name,
                    :candidate_price,
                    :expected_sales_quantity,
                    :expected_revenue,
                    :expected_cost,
                    :expected_gross_profit,
                    :expected_wastage_quantity,
                    :expected_wastage_loss,
                    :is_recommended
                )
            """),
            {
                "recommendation_id": recommendation_id,
                **option,
                "is_recommended": int(
                    option["option_name"] == recommended["option_name"]
                ),
            }
        )


def generate_pricing_recommendations(db: Session):
    """
    生成临期商品动态定价建议。

    处理规则：
    1. 新批次：生成新建议。
    2. 已存在的待审核建议：重新计算。
    3. 已采纳或已拒绝建议：保留历史记录，不修改。
    """

    batches = get_pricing_candidates(db)

    created_count = 0
    updated_count = 0
    skipped_count = 0

    results = []

    today = date.today()

    for batch in batches:

        batch_id = batch["batch_id"]
        store_id = batch["store_id"]
        product_id = batch["product_id"]

        stock = quantity(
            batch["remaining_quantity"]
        )

        original_price = money(
            batch["sale_price"]
        )

        cost_price = money(
            batch["cost_price"]
        )

        sales_quantity = Decimal(
            str(batch["sales_quantity"] or 0)
        )

        daily_sales = sales_quantity / Decimal("30")

        expiry_value = batch["expiry_date"]

        if isinstance(expiry_value, datetime):
            expiry_date = expiry_value.date()
        else:
            expiry_date = expiry_value

        days_to_expiry = (
            expiry_date - today
        ).days

        if days_to_expiry < 0:
            skipped_count += 1
            continue

        if stock <= 0 or original_price <= 0:
            skipped_count += 1
            continue

        if cost_price < 0:
            skipped_count += 1
            continue

        # 计算三个价格方案
        options = calculate_pricing_options(
            stock=stock,
            original_price=original_price,
            cost_price=cost_price,
            daily_sales=daily_sales,
            days_to_expiry=days_to_expiry
        )

        # 选择综合收益最高的方案
        recommended = select_best_option(options)

        recommendation_no = (
            f"PRC_{batch_id}_{today.strftime('%Y%m%d')}"
        )

        decision_reason = build_decision_reason(
            product_name=batch["product_name"],
            batch_no=batch["batch_no"],
            stock=stock,
            days_to_expiry=days_to_expiry,
            daily_sales=daily_sales,
            options=options,
            recommended=recommended
        )

        # 查询是否已经存在建议
        existing = db.execute(
            text("""
                SELECT id, status
                FROM pricing_recommendation
                WHERE recommendation_no = :recommendation_no
            """),
            {
                "recommendation_no": recommendation_no
            }
        ).mappings().first()

        if existing:

            recommendation_id = existing["id"]

            # 已审核建议不允许自动修改
            if existing["status"] != 0:
                skipped_count += 1
                continue

            # 只更新待审核建议
            db.execute(
                text("""
                    UPDATE pricing_recommendation
                    SET
                        original_price = :original_price,
                        current_quantity = :current_quantity,
                        days_to_expiry = :days_to_expiry,
                        recommended_price = :recommended_price,
                        expected_sales_quantity = :expected_sales_quantity,
                        expected_revenue = :expected_revenue,
                        expected_profit = :expected_profit,
                        decision_reason = :decision_reason,
                        algorithm_version = :algorithm_version
                    WHERE id = :recommendation_id
                      AND status = 0
                """),
                {
                    "original_price": original_price,
                    "current_quantity": stock,
                    "days_to_expiry": days_to_expiry,
                    "recommended_price": recommended["candidate_price"],
                    "expected_sales_quantity": recommended[
                        "expected_sales_quantity"
                    ],
                    "expected_revenue": recommended["expected_revenue"],
                    "expected_profit": recommended["expected_profit"],
                    "decision_reason": decision_reason,
                    "algorithm_version": ALGORITHM_VERSION,
                    "recommendation_id": recommendation_id,
                }
            )

            updated_count += 1

        else:

            # 新建建议
            db.execute(
                text("""
                    INSERT INTO pricing_recommendation (
                        enterprise_id,
                        store_id,
                        product_id,
                        inventory_batch_id,
                        recommendation_no,
                        original_price,
                        current_quantity,
                        days_to_expiry,
                        recommended_price,
                        expected_sales_quantity,
                        expected_revenue,
                        expected_profit,
                        decision_reason,
                        algorithm_version,
                        status
                    )
                    VALUES (
                        :enterprise_id,
                        :store_id,
                        :product_id,
                        :inventory_batch_id,
                        :recommendation_no,
                        :original_price,
                        :current_quantity,
                        :days_to_expiry,
                        :recommended_price,
                        :expected_sales_quantity,
                        :expected_revenue,
                        :expected_profit,
                        :decision_reason,
                        :algorithm_version,
                        0
                    )
                """),
                {
                    "enterprise_id": batch["enterprise_id"],
                    "store_id": store_id,
                    "product_id": product_id,
                    "inventory_batch_id": batch_id,
                    "recommendation_no": recommendation_no,
                    "original_price": original_price,
                    "current_quantity": stock,
                    "days_to_expiry": days_to_expiry,
                    "recommended_price": recommended["candidate_price"],
                    "expected_sales_quantity": recommended[
                        "expected_sales_quantity"
                    ],
                    "expected_revenue": recommended["expected_revenue"],
                    "expected_profit": recommended["expected_profit"],
                    "decision_reason": decision_reason,
                    "algorithm_version": ALGORITHM_VERSION,
                }
            )

            recommendation_id = db.execute(
                text("""
                    SELECT id
                    FROM pricing_recommendation
                    WHERE recommendation_no = :recommendation_no
                """),
                {
                    "recommendation_no": recommendation_no
                }
            ).scalar_one()

            created_count += 1

        # 保存三个候选方案
        save_pricing_options(
            db=db,
            recommendation_id=recommendation_id,
            options=options,
            recommended=recommended
        )

        results.append({
            "recommendation_id": recommendation_id,
            "store_id": store_id,
            "product_id": product_id,
            "product_name": batch["product_name"],
            "batch_no": batch["batch_no"],
            "current_quantity": float(stock),
            "days_to_expiry": days_to_expiry,
            "original_price": float(original_price),
            "recommended_price": float(
                recommended["candidate_price"]
            ),
            "expected_profit": float(
                recommended["expected_profit"]
            ),
            "recommended_option": recommended["option_name"],
        })

    db.commit()

    return {
        "algorithm_version": ALGORITHM_VERSION,
        "created_count": created_count,
        "updated_count": updated_count,
        "skipped_count": skipped_count,
        "recommendations": results,
    }
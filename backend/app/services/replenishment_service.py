import math
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text
from sqlalchemy.orm import Session


ALGORITHM_VERSION = "replenishment_v1.0"

FORECAST_DAYS = 7
SAFETY_DAYS = 3


def money(value):
    """金额保留两位小数"""
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def get_replenishment_data(db: Session):
    """
    查询各门店商品的历史销量和有效库存。

    已过期库存不计入可用库存。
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
        ),
        stock AS (
            SELECT
                store_id,
                product_id,
                SUM(remaining_quantity) AS current_stock
            FROM inventory_batch
            WHERE enterprise_id = 1
              AND remaining_quantity > 0
              AND DATE(expiry_date) >= CURDATE()
            GROUP BY
                store_id,
                product_id
        )
        SELECT
            s.id AS store_id,
            s.store_name,
            p.id AS product_id,
            p.product_name,
            p.cost_price,
            COALESCE(sa.sales_quantity, 0) AS sales_quantity,
            COALESCE(st.current_stock, 0) AS current_stock
        FROM store s
        CROSS JOIN product p
        LEFT JOIN sales sa
            ON sa.store_id = s.id
            AND sa.product_id = p.id
        LEFT JOIN stock st
            ON st.store_id = s.id
            AND st.product_id = p.id
        WHERE s.enterprise_id = 1
          AND p.enterprise_id = 1
          AND p.status = 1
        ORDER BY s.id, p.id
    """)

    return db.execute(sql).mappings().all()


def generate_replenishment_plans(db: Session):
    """
    生成智能补货计划。

    预测需求 = 日均销量 × 预测周期
    安全库存 = 日均销量 × 安全天数
    建议补货量 = 预测需求 + 安全库存 - 当前库存 - 在途库存
    """

    rows = get_replenishment_data(db)

    created_count = 0
    skipped_count = 0
    results = []

    today = date.today()

    for row in rows:

        store_id = row["store_id"]
        product_id = row["product_id"]

        sales_quantity = Decimal(
            str(row["sales_quantity"] or 0)
        )

        current_stock = Decimal(
            str(row["current_stock"] or 0)
        )

        cost_price = Decimal(
            str(row["cost_price"] or 0)
        )

        # 最近30天日均销量
        daily_avg_sales = sales_quantity / Decimal("30")

        # 预测需求
        predicted_demand = (
            daily_avg_sales * FORECAST_DAYS
        )

        # 安全库存
        safety_stock = (
            daily_avg_sales * SAFETY_DAYS
        )

        # 当前暂时没有采购在途数据
        in_transit_stock = Decimal("0")

        # 计算建议补货量
        raw_suggested_quantity = (
            predicted_demand
            + safety_stock
            - current_stock
            - in_transit_stock
        )

        # 补货量向上取整，避免少补
        suggested_quantity = max(
            0,
            math.ceil(float(raw_suggested_quantity))
        )

        # 无需补货则跳过
        if suggested_quantity <= 0:
            skipped_count += 1
            continue

        suggested_purchase_cost = money(
            Decimal(suggested_quantity) * cost_price
        )

        predicted_demand = predicted_demand.quantize(
            Decimal("0.001"),
            rounding=ROUND_HALF_UP
        )

        safety_stock = safety_stock.quantize(
            Decimal("0.001"),
            rounding=ROUND_HALF_UP
        )

        plan_no = (
            f"RPL_{store_id}_{product_id}_"
            f"{today.strftime('%Y%m%d')}"
        )

        # 防止重复生成同一天、同门店、同商品的计划
        existing = db.execute(
            text("""
                SELECT id
                FROM replenishment_plan
                WHERE plan_no = :plan_no
            """),
            {"plan_no": plan_no}
        ).scalar()

        if existing:
            skipped_count += 1
            continue

        decision_reason = (
            f"商品：{row['product_name']}；"
            f"门店：{row['store_name']}；"
            f"近30天销量：{sales_quantity}；"
            f"日均销量：{daily_avg_sales:.2f}；"
            f"当前有效库存：{current_stock}；"
            f"预测周期：{FORECAST_DAYS}天；"
            f"安全库存：{safety_stock}；"
            f"建议补货量：{suggested_quantity}。"
        )

        result = db.execute(
            text("""
                INSERT INTO replenishment_plan (
                    enterprise_id,
                    store_id,
                    product_id,
                    plan_no,
                    plan_date,
                    current_stock,
                    in_transit_stock,
                    predicted_demand,
                    safety_stock,
                    suggested_quantity,
                    suggested_purchase_cost,
                    forecast_days,
                    algorithm_version,
                    decision_reason,
                    status
                )
                VALUES (
                    1,
                    :store_id,
                    :product_id,
                    :plan_no,
                    :plan_date,
                    :current_stock,
                    :in_transit_stock,
                    :predicted_demand,
                    :safety_stock,
                    :suggested_quantity,
                    :suggested_purchase_cost,
                    :forecast_days,
                    :algorithm_version,
                    :decision_reason,
                    0
                )
            """),
            {
                "store_id": store_id,
                "product_id": product_id,
                "plan_no": plan_no,
                "plan_date": today,
                "current_stock": current_stock,
                "in_transit_stock": in_transit_stock,
                "predicted_demand": predicted_demand,
                "safety_stock": safety_stock,
                "suggested_quantity": suggested_quantity,
                "suggested_purchase_cost": suggested_purchase_cost,
                "forecast_days": FORECAST_DAYS,
                "algorithm_version": ALGORITHM_VERSION,
                "decision_reason": decision_reason,
            }
        )

        plan_id = result.lastrowid

        created_count += 1

        results.append({
            "plan_id": plan_id,
            "store_id": store_id,
            "store_name": row["store_name"],
            "product_id": product_id,
            "product_name": row["product_name"],
            "current_stock": float(current_stock),
            "daily_avg_sales": round(
                float(daily_avg_sales), 2
            ),
            "predicted_demand": float(predicted_demand),
            "safety_stock": float(safety_stock),
            "suggested_quantity": suggested_quantity,
            "suggested_purchase_cost": float(
                suggested_purchase_cost
            ),
        })

    db.commit()

    return {
        "algorithm_version": ALGORITHM_VERSION,
        "forecast_days": FORECAST_DAYS,
        "safety_days": SAFETY_DAYS,
        "created_count": created_count,
        "skipped_count": skipped_count,
        "total_purchase_cost": float(
            sum(
                Decimal(str(item["suggested_purchase_cost"]))
                for item in results
            )
        ),
        "plans": results,
    }
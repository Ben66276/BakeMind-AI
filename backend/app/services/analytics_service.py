
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


ENTERPRISE_ID = 1


def _decimal(value):
    """将数据库数值统一转换为 Decimal。"""
    return Decimal(str(value or 0))


def _float(value):
    """将数值转换为适合 JSON 返回的 float。"""
    return float(_decimal(value))


def _date_range(start_date=None, end_date=None):
    """默认查询最近30天。"""
    end = end_date or date.today()
    start = start_date or (end - timedelta(days=29))
    return start, end


def get_overview(db: Session, start_date=None, end_date=None):
    """企业经营总览。"""

    start, end = _date_range(start_date, end_date)

    sql = text("""
        SELECT
            COUNT(DISTINCT o.id) AS order_count,
            COALESCE(SUM(i.quantity), 0) AS sales_quantity,
            COALESCE(SUM(i.line_amount), 0) AS sales_amount,
            COALESCE(SUM(i.quantity * i.unit_cost), 0) AS sales_cost,
            COALESCE(
                SUM(i.line_amount - i.quantity * i.unit_cost), 0
            ) AS gross_profit
        FROM sales_order o
        JOIN sales_order_item i
            ON o.id = i.sales_order_id
        WHERE o.enterprise_id = :enterprise_id
          AND o.status = 1
          AND o.order_time >= :start_date
          AND o.order_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
    """)

    row = db.execute(sql, {
        "enterprise_id": ENTERPRISE_ID,
        "start_date": start,
        "end_date": end
    }).mappings().one()

    sales_amount = _decimal(row["sales_amount"])
    gross_profit = _decimal(row["gross_profit"])

    return {
        "start_date": str(start),
        "end_date": str(end),
        "order_count": int(row["order_count"]),
        "sales_quantity": _float(row["sales_quantity"]),
        "sales_amount": _float(sales_amount),
        "sales_cost": _float(row["sales_cost"]),
        "gross_profit": _float(gross_profit),
        "gross_margin": (
            round(float(gross_profit / sales_amount * 100), 2)
            if sales_amount > 0 else 0
        )
    }


def get_store_analytics(db: Session, start_date=None, end_date=None):
    """门店经营对比。"""

    start, end = _date_range(start_date, end_date)

    sql = text("""
        SELECT
            s.id AS store_id,
            s.store_name,
            COUNT(DISTINCT o.id) AS order_count,
            COALESCE(SUM(i.quantity), 0) AS sales_quantity,
            COALESCE(SUM(i.line_amount), 0) AS sales_amount,
            COALESCE(SUM(i.quantity * i.unit_cost), 0) AS sales_cost,
            COALESCE(
                SUM(i.line_amount - i.quantity * i.unit_cost), 0
            ) AS gross_profit
        FROM store s
        LEFT JOIN sales_order o
            ON s.id = o.store_id
            AND o.enterprise_id = :enterprise_id
            AND o.status = 1
            AND o.order_time >= :start_date
            AND o.order_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
        LEFT JOIN sales_order_item i
            ON o.id = i.sales_order_id
        WHERE s.enterprise_id = :enterprise_id
          AND s.status = 1
        GROUP BY s.id, s.store_name
        ORDER BY sales_amount DESC
    """)

    rows = db.execute(sql, {
        "enterprise_id": ENTERPRISE_ID,
        "start_date": start,
        "end_date": end
    }).mappings().all()

    result = []

    for row in rows:
        amount = _decimal(row["sales_amount"])
        profit = _decimal(row["gross_profit"])

        result.append({
            "store_id": row["store_id"],
            "store_name": row["store_name"],
            "order_count": int(row["order_count"]),
            "sales_quantity": _float(row["sales_quantity"]),
            "sales_amount": _float(amount),
            "sales_cost": _float(row["sales_cost"]),
            "gross_profit": _float(profit),
            "gross_margin": (
                round(float(profit / amount * 100), 2)
                if amount > 0 else 0
            )
        })

    return result


def get_product_analytics(db: Session, start_date=None, end_date=None):
    """商品经营排行。"""

    start, end = _date_range(start_date, end_date)

    sql = text("""
        SELECT
            p.id AS product_id,
            p.product_name,
            p.sale_price,
            p.cost_price,
            COALESCE(SUM(i.quantity), 0) AS sales_quantity,
            COALESCE(SUM(i.line_amount), 0) AS sales_amount,
            COALESCE(SUM(i.quantity * i.unit_cost), 0) AS sales_cost,
            COALESCE(
                SUM(i.line_amount - i.quantity * i.unit_cost), 0
            ) AS gross_profit
        FROM product p
        LEFT JOIN (
            SELECT
                oi.product_id,
                oi.quantity,
                oi.line_amount,
                oi.unit_cost
            FROM sales_order_item oi
            JOIN sales_order o
                ON oi.sales_order_id = o.id
            WHERE o.enterprise_id = :enterprise_id
              AND o.status = 1
              AND o.order_time >= :start_date
              AND o.order_time < DATE_ADD(:end_date, INTERVAL 1 DAY)
        ) i ON p.id = i.product_id
        WHERE p.enterprise_id = :enterprise_id
          AND p.status = 1
        GROUP BY
            p.id, p.product_name, p.sale_price, p.cost_price
        ORDER BY sales_amount DESC
    """)

    rows = db.execute(sql, {
        "enterprise_id": ENTERPRISE_ID,
        "start_date": start,
        "end_date": end
    }).mappings().all()

    result = []

    for row in rows:
        amount = _decimal(row["sales_amount"])
        profit = _decimal(row["gross_profit"])

        result.append({
            "product_id": row["product_id"],
            "product_name": row["product_name"],
            "sale_price": _float(row["sale_price"]),
            "cost_price": _float(row["cost_price"]),
            "sales_quantity": _float(row["sales_quantity"]),
            "sales_amount": _float(amount),
            "sales_cost": _float(row["sales_cost"]),
            "gross_profit": _float(profit),
            "gross_margin": (
                round(float(profit / amount * 100), 2)
                if amount > 0 else 0
            )
        })

    return result


def get_inventory_analytics(db: Session):
    """库存、临期及损耗分析。"""

    inventory_sql = text("""
        SELECT
            COUNT(*) AS batch_count,
            COALESCE(SUM(remaining_quantity), 0) AS inventory_quantity,
            COALESCE(
                SUM(remaining_quantity * unit_cost), 0
            ) AS inventory_value,
            COALESCE(SUM(
                CASE
                    WHEN expiry_date > NOW()
                     AND expiry_date <= DATE_ADD(NOW(), INTERVAL 3 DAY)
                    THEN remaining_quantity
                    ELSE 0
                END
            ), 0) AS expiring_quantity,
            COALESCE(SUM(
                CASE
                    WHEN expiry_date <= NOW()
                    THEN remaining_quantity
                    ELSE 0
                END
            ), 0) AS expired_quantity
        FROM inventory_batch
        WHERE enterprise_id = :enterprise_id
          AND remaining_quantity > 0
    """)

    inventory = db.execute(
        inventory_sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().one()

    wastage_sql = text("""
        SELECT
            COUNT(*) AS wastage_count,
            COALESCE(SUM(quantity), 0) AS wastage_quantity,
            COALESCE(SUM(wastage_amount), 0) AS wastage_amount
        FROM wastage_record
        WHERE enterprise_id = :enterprise_id
    """)

    wastage = db.execute(
        wastage_sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().one()

    return {
        "batch_count": int(inventory["batch_count"]),
        "inventory_quantity": _float(inventory["inventory_quantity"]),
        "inventory_value": _float(inventory["inventory_value"]),
        "expiring_quantity": _float(inventory["expiring_quantity"]),
        "expired_quantity": _float(inventory["expired_quantity"]),
        "wastage_count": int(wastage["wastage_count"]),
        "wastage_quantity": _float(wastage["wastage_quantity"]),
        "wastage_amount": _float(wastage["wastage_amount"])
    }

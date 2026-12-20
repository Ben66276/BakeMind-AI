"""
BakeMind AI 销售数据正式入库脚本

功能：
1. 复用销售模拟需求生成逻辑
2. 锁定库存批次
3. 按 FEFO 分配库存
4. 写入销售订单
5. 写入销售订单明细
6. 写入订单与库存批次关联
7. 扣减真实库存
8. 写入 SALE 库存流水
9. 检查数据一致性

安全机制：
DRY_RUN=True 时执行完整 SQL 后回滚。
DRY_RUN=False 时正式提交。

注意：
正式执行前必须先完成 DRY_RUN 测试。
"""

import sys
import random

from pathlib import Path
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text


# ============================================================
# 一、配置
# ============================================================

ENTERPRISE_ID = 1

START_DATE = date(2026, 11, 20)
END_DATE = date(2026, 12, 19)

RANDOM_SEED = 20261219

# 本次销售数据批次标识
BATCH_CODE = "SIM20261220"

# True：试运行，最后回滚
# False：正式写入数据库
DRY_RUN = False


# ============================================================
# 二、通用函数
# ============================================================

def decimal_value(value):
    return Decimal(str(value or 0))


def money(value):
    return decimal_value(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def date_value(value):
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return datetime.fromisoformat(value).date()

    raise ValueError(f"无法识别日期：{value}")


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


# ============================================================
# 三、读取并锁定数据库数据
# ============================================================

def load_locked_products(db):

    rows = db.execute(
        text("""
            SELECT *
            FROM product
            WHERE enterprise_id = :enterprise_id
            ORDER BY id
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    products = []

    for row in rows:

        if int(row.get("status", 1)) != 1:
            continue

        products.append({
            "id": int(row["id"]),
            "product_name": row["product_name"],
            "sale_price": decimal_value(row["sale_price"]),
        })

    return products


def load_locked_stores(db):

    rows = db.execute(
        text("""
            SELECT *
            FROM store
            WHERE enterprise_id = :enterprise_id
            ORDER BY id
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    stores = []

    for row in rows:

        if int(row.get("status", 1)) != 1:
            continue

        stores.append({
            "id": int(row["id"]),
            "store_name": row["store_name"],
        })

    return stores


def load_locked_inventory(db):

    """
    使用 SELECT FOR UPDATE 锁定本企业库存批次。

    事务提交或回滚之前，其他事务不能修改这些被锁定的行。
    """

    rows = db.execute(
        text("""
            SELECT *
            FROM inventory_batch
            WHERE enterprise_id = :enterprise_id
            ORDER BY store_id, product_id, expiry_date, production_date, id
            FOR UPDATE
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    batches = []

    for row in rows:

        production_date = row["production_date"]

        if production_date is not None:
            production_date = date_value(production_date)

        expiry_date = date_value(row["expiry_date"])

        batches.append({

            "id": int(row["id"]),

            "enterprise_id": int(row["enterprise_id"]),

            "store_id": int(row["store_id"]),

            "product_id": int(row["product_id"]),

            "batch_no": row["batch_no"],

            "initial_quantity": decimal_value(
                row["initial_quantity"]
            ),

            "remaining_quantity": decimal_value(
                row["remaining_quantity"]
            ),

            "unit_cost": decimal_value(
                row["unit_cost"]
            ),

            "production_date": production_date,

            "expiry_date": expiry_date,

            "status": int(row["status"]),
        })

    return batches


# ============================================================
# 四、重复执行保护
# ============================================================

def check_duplicate(db):

    order_count = db.execute(
        text("""
            SELECT COUNT(*)
            FROM sales_order
            WHERE enterprise_id = :enterprise_id
              AND order_no LIKE :prefix
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    transaction_count = db.execute(
        text("""
            SELECT COUNT(*)
            FROM inventory_transaction
            WHERE enterprise_id = :enterprise_id
              AND transaction_no LIKE :prefix
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        order_count == 0 and transaction_count == 0,
        (
            f"检测到重复入库风险！"
            f"订单数量={order_count}，"
            f"流水数量={transaction_count}。"
            f"已终止操作。"
        )
    )


# ============================================================
# 五、FEFO 库存分配
# ============================================================

def allocate_inventory(
    batches,
    store_id,
    product_id,
    demand,
    current_date
):

    remaining_demand = decimal_value(demand)

    allocated = []

    available = []

    for batch in batches:

        if batch["store_id"] != store_id:
            continue

        if batch["product_id"] != product_id:
            continue

        if batch["remaining_quantity"] <= 0:
            continue

        if batch["status"] != 1:
            continue

        if batch["production_date"] is None:
            continue

        if batch["production_date"] > current_date:
            continue

        if batch["expiry_date"] <= current_date:
            continue

        available.append(batch)

    available.sort(
        key=lambda x: (
            x["expiry_date"],
            x["production_date"],
            x["id"],
        )
    )

    total_cost = Decimal("0")

    fulfilled = Decimal("0")

    for batch in available:

        if remaining_demand <= 0:
            break

        quantity = min(
            batch["remaining_quantity"],
            remaining_demand
        )

        if quantity <= 0:
            continue

        batch["remaining_quantity"] -= quantity

        remaining_demand -= quantity

        fulfilled += quantity

        batch_cost = quantity * batch["unit_cost"]

        total_cost += batch_cost

        allocated.append({

            "inventory_batch_id": batch["id"],

            "batch_no": batch["batch_no"],

            "quantity": quantity,

            "unit_cost": batch["unit_cost"],

            "total_cost": batch_cost,

            "quantity_before": (
                batch["remaining_quantity"] + quantity
            ),

            "quantity_after": batch["remaining_quantity"],

        })

    average_cost = (
        total_cost / fulfilled
        if fulfilled > 0
        else Decimal("0")
    )

    return {

        "allocated_batches": allocated,

        "fulfilled_quantity": fulfilled,

        "unmet_quantity": remaining_demand,

        "total_cost": total_cost,

        "average_cost": average_cost,
    }


# ============================================================
# 六、写入销售订单
# ============================================================

def insert_sales_order(
    db,
    store_id,
    order_time,
    total_amount,
):

    order_no = (
        f"{BATCH_CODE}_S{store_id}_"
        f"{order_time.strftime('%Y%m%d')}"
    )

    total_amount = money(total_amount)

    result = db.execute(
        text("""
            INSERT INTO sales_order (
                enterprise_id,
                store_id,
                order_no,
                order_time,
                order_channel,
                total_amount,
                discount_amount,
                paid_amount,
                payment_method,
                status,
                operator_id,
                remark
            )
            VALUES (
                :enterprise_id,
                :store_id,
                :order_no,
                :order_time,
                'OFFLINE',
                :total_amount,
                0,
                :paid_amount,
                NULL,
                1,
                NULL,
                :remark
            )
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "store_id": store_id,
            "order_no": order_no,
            "order_time": order_time,
            "total_amount": total_amount,
            "paid_amount": total_amount,
            "remark": f"销售模拟批次：{BATCH_CODE}",
        }
    )

    return result.lastrowid


# ============================================================
# 七、写入销售订单明细
# ============================================================

def insert_sales_order_item(
    db,
    sales_order_id,
    product_id,
    quantity,
    unit_price,
    unit_cost,
    line_amount,
):

    result = db.execute(
        text("""
            INSERT INTO sales_order_item (
                sales_order_id,
                product_id,
                promotion_id,
                quantity,
                unit_price,
                unit_cost,
                discount_amount,
                line_amount
            )
            VALUES (
                :sales_order_id,
                :product_id,
                NULL,
                :quantity,
                :unit_price,
                :unit_cost,
                0,
                :line_amount
            )
        """),
        {
            "sales_order_id": sales_order_id,
            "product_id": product_id,
            "quantity": quantity,
            "unit_price": money(unit_price),
            "unit_cost": money(unit_cost),
            "line_amount": money(line_amount),
        }
    )

    return result.lastrowid


# ============================================================
# 八、写入批次关联、库存扣减和流水
# ============================================================

def write_inventory_changes(
    db,
    store_id,
    product_id,
    sales_order_item_id,
    allocated_batches,
    order_time,
):

    for batch in allocated_batches:

        batch_id = batch["inventory_batch_id"]

        quantity = batch["quantity"]

        before = batch["quantity_before"]

        after = batch["quantity_after"]

        unit_cost = batch["unit_cost"]

        # 1. 写入订单明细与库存批次关联
        db.execute(
            text("""
                INSERT INTO sales_order_item_batch (
                    sales_order_item_id,
                    inventory_batch_id,
                    quantity
                )
                VALUES (
                    :sales_order_item_id,
                    :inventory_batch_id,
                    :quantity
                )
            """),
            {
                "sales_order_item_id": sales_order_item_id,
                "inventory_batch_id": batch_id,
                "quantity": quantity,
            }
        )

        # 2. 扣减库存
        update_result = db.execute(
            text("""
                UPDATE inventory_batch
                SET remaining_quantity = :remaining_quantity,
                    status = :status
                WHERE id = :batch_id
                  AND enterprise_id = :enterprise_id
                  AND remaining_quantity = :quantity_before
            """),
            {
                "remaining_quantity": after,
                "status": 0 if after == 0 else 1,
                "batch_id": batch_id,
                "enterprise_id": ENTERPRISE_ID,
                "quantity_before": before,
            }
        )

        check(
            update_result.rowcount == 1,
            f"库存更新失败，批次ID：{batch_id}"
        )

        # 3. 生成唯一流水编号
        transaction_no = (
            f"{BATCH_CODE}_S{store_id}_"
            f"{order_time.strftime('%Y%m%d')}_"
            f"I{sales_order_item_id}_B{batch_id}"
        )

        # 4. 写入 SALE 库存流水
        db.execute(
            text("""
                INSERT INTO inventory_transaction (
                    enterprise_id,
                    store_id,
                    product_id,
                    inventory_batch_id,
                    transaction_no,
                    transaction_type,
                    quantity_change,
                    quantity_before,
                    quantity_after,
                    unit_cost,
                    reference_type,
                    reference_id,
                    operator_id,
                    remark
                )
                VALUES (
                    :enterprise_id,
                    :store_id,
                    :product_id,
                    :inventory_batch_id,
                    :transaction_no,
                    'SALE',
                    :quantity_change,
                    :quantity_before,
                    :quantity_after,
                    :unit_cost,
                    'SALES_ORDER_ITEM',
                    :reference_id,
                    NULL,
                    :remark
                )
            """),
            {
                "enterprise_id": ENTERPRISE_ID,
                "store_id": store_id,
                "product_id": product_id,
                "inventory_batch_id": batch_id,
                "transaction_no": transaction_no,
                "quantity_change": -quantity,
                "quantity_before": before,
                "quantity_after": after,
                "unit_cost": money(unit_cost),
                "reference_id": sales_order_item_id,
                "remark": f"销售出库，批次：{batch['batch_no']}",
            }
        )


# ============================================================
# 九、执行销售入库
# ============================================================

def execute_sales_import(db):

    # 复用原销售模拟脚本中的参数和需求生成函数
    backend_dir = Path(__file__).resolve().parents[1]

    sys.path.insert(0, str(backend_dir))

    from scripts.generate_sales_data import (
        generate_daily_demand,
        PRODUCT_DAILY_DEMAND,
    )

    rng = random.Random(RANDOM_SEED)

    products = load_locked_products(db)

    stores = load_locked_stores(db)

    batches = load_locked_inventory(db)

    check(len(products) == 20, "在售商品数量不是20")

    check(len(stores) == 3, "门店数量不是3")

    check(len(batches) > 0, "库存批次为空")

    print(f"商品数量：{len(products)}")

    print(f"门店数量：{len(stores)}")

    print(f"库存批次数量：{len(batches)}")

    # 保存每个门店、每天的销售明细
    daily_results = {}

    total_days = (
        END_DATE - START_DATE
    ).days + 1

    # 保持原模拟脚本的随机数调用顺序：
    # 门店 -> 商品 -> 日期
    for store in stores:

        for product in products:

            for day_index in range(total_days):

                current_date = (
                    START_DATE
                    + timedelta(days=day_index)
                )

                progress = (
                    day_index / (total_days - 1)
                    if total_days > 1
                    else 0
                )

                demand = generate_daily_demand(
                    rng=rng,
                    store=store,
                    product=product,
                    current_date=current_date,
                    progress=progress,
                )

                key = (
                    store["id"],
                    product["id"],
                    current_date,
                )

                daily_results[key] = demand

    # 按门店、日期、商品顺序执行实际分配
    order_count = 0

    item_count = 0

    batch_count = 0

    total_demand = Decimal("0")

    total_sold = Decimal("0")

    total_unmet = Decimal("0")

    total_revenue = Decimal("0")

    total_cost = Decimal("0")

    for store in stores:

        for day_index in range(total_days):

            current_date = (
                START_DATE
                + timedelta(days=day_index)
            )

            order_time = datetime.combine(
                current_date,
                time(12, 0)
            )

            order_items = []

            order_total = Decimal("0")

            for product in products:

                demand = daily_results[
                    (
                        store["id"],
                        product["id"],
                        current_date,
                    )
                ]

                total_demand += demand

                allocation = allocate_inventory(
                    batches=batches,
                    store_id=store["id"],
                    product_id=product["id"],
                    demand=demand,
                    current_date=current_date,
                )

                sold = allocation["fulfilled_quantity"]

                unmet = allocation["unmet_quantity"]

                total_sold += sold

                total_unmet += unmet

                if sold <= 0:
                    continue

                line_amount = money(
                    sold * product["sale_price"]
                )

                order_total += line_amount

                total_revenue += line_amount

                total_cost += allocation["total_cost"]

                order_items.append({

                    "product_id": product["id"],

                    "quantity": sold,

                    "unit_price": product["sale_price"],

                    "unit_cost": allocation["average_cost"],

                    "line_amount": line_amount,

                    "allocated_batches": allocation[
                        "allocated_batches"
                    ],
                })

            # 没有实际销售时不创建空订单
            if not order_items:
                continue

            sales_order_id = insert_sales_order(
                db=db,
                store_id=store["id"],
                order_time=order_time,
                total_amount=order_total,
            )

            order_count += 1

            for item in order_items:

                sales_order_item_id = insert_sales_order_item(
                    db=db,
                    sales_order_id=sales_order_id,
                    product_id=item["product_id"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                    unit_cost=item["unit_cost"],
                    line_amount=item["line_amount"],
                )

                item_count += 1

                write_inventory_changes(
                    db=db,
                    store_id=store["id"],
                    product_id=item["product_id"],
                    sales_order_item_id=sales_order_item_id,
                    allocated_batches=item["allocated_batches"],
                    order_time=order_time,
                )

                batch_count += len(
                    item["allocated_batches"]
                )

    # ========================================================
    # 十、事务内一致性检查
    # ========================================================

    # 检查本批次订单数
    actual_order_count = db.execute(
        text("""
            SELECT COUNT(*)
            FROM sales_order
            WHERE enterprise_id = :enterprise_id
              AND order_no LIKE :prefix
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        actual_order_count == order_count,
        "订单数量核对失败"
    )

    # 检查本批次明细数
    actual_item_count = db.execute(
        text("""
            SELECT COUNT(*)
            FROM sales_order_item i
            INNER JOIN sales_order o
                ON i.sales_order_id = o.id
            WHERE o.enterprise_id = :enterprise_id
              AND o.order_no LIKE :prefix
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        actual_item_count == item_count,
        "销售明细数量核对失败"
    )

    # 检查本批次库存流水数
    actual_transaction_count = db.execute(
        text("""
            SELECT COUNT(*)
            FROM inventory_transaction
            WHERE enterprise_id = :enterprise_id
              AND transaction_no LIKE :prefix
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        actual_transaction_count == batch_count,
        "库存流水数量核对失败"
    )

    # 检查订单金额与明细金额
    amount_difference = db.execute(
        text("""
            SELECT COUNT(*)
            FROM (
                SELECT
                    o.id,
                    o.total_amount,
                    COALESCE(SUM(i.line_amount), 0) AS item_total
                FROM sales_order o
                LEFT JOIN sales_order_item i
                    ON o.id = i.sales_order_id
                WHERE o.enterprise_id = :enterprise_id
                  AND o.order_no LIKE :prefix
                GROUP BY o.id, o.total_amount
                HAVING o.total_amount <> item_total
            ) AS inconsistent_orders
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        amount_difference == 0,
        "订单金额与明细金额不一致"
    )

    # 检查批次关联数量与销售明细数量
    quantity_difference = db.execute(
        text("""
            SELECT COUNT(*)
            FROM (
                SELECT
                    i.id,
                    i.quantity,
                    COALESCE(SUM(ib.quantity), 0) AS batch_total
                FROM sales_order_item i
                INNER JOIN sales_order o
                    ON i.sales_order_id = o.id
                LEFT JOIN sales_order_item_batch ib
                    ON i.id = ib.sales_order_item_id
                WHERE o.enterprise_id = :enterprise_id
                  AND o.order_no LIKE :prefix
                GROUP BY i.id, i.quantity
                HAVING i.quantity <> batch_total
            ) AS inconsistent_items
        """),
        {
            "enterprise_id": ENTERPRISE_ID,
            "prefix": f"{BATCH_CODE}_%",
        }
    ).scalar_one()

    check(
        quantity_difference == 0,
        "销售明细与批次分配数量不一致"
    )

    print()
    print("=" * 60)
    print("销售入库执行结果")
    print("=" * 60)

    print(f"销售订单数量：{order_count}")

    print(f"销售明细数量：{item_count}")

    print(f"批次关联数量：{batch_count}")

    print(f"总需求量：{total_demand}")

    print(f"实际销量：{total_sold}")

    print(f"未满足需求：{total_unmet}")

    print(f"销售额：¥{money(total_revenue)}")

    print(f"销售成本：¥{money(total_cost)}")

    print(
        f"模拟毛利：¥{money(total_revenue - total_cost)}"
    )

    print()
    print("订单金额检查：通过")

    print("销售明细数量检查：通过")

    print("库存流水数量检查：通过")

    print("订单与明细金额检查：通过")

    print("销售明细与库存批次数量检查：通过")

    print("=" * 60)


# ============================================================
# 十一、程序入口
# ============================================================

def main():

    backend_dir = Path(__file__).resolve().parents[1]

    sys.path.insert(0, str(backend_dir))

    from app.core.database import SessionLocal

    db = SessionLocal()

    try:

        print("=" * 60)

        print("BakeMind AI 销售数据入库")

        print(f"批次编号：{BATCH_CODE}")

        print(f"试运行模式：{DRY_RUN}")

        print("=" * 60)

        # 开启一个数据库事务
        db.begin()

        try:

            # 检查是否重复执行
            check_duplicate(db)

            # 执行销售入库
            execute_sales_import(db)

            if DRY_RUN:

                # 试运行：全部回滚
                db.rollback()

                print()
                print("DRY_RUN 模式：事务已回滚。")

                print("数据库没有保存本次销售数据。")

            else:

                # 正式执行：提交事务
                db.commit()

                print()
                print("销售数据已正式提交到数据库！")

        except Exception:

            db.rollback()

            raise

    finally:

        db.close()


if __name__ == "__main__":

    main()
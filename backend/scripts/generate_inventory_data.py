import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import text

from app.core.database import SessionLocal


# ============================================================
# 一、基础配置
# ============================================================

# 固定随机种子，保证数据可复现
RANDOM_SEED = 20261219

# 企业 ID
ENTERPRISE_ID = 1

# 模拟结束日期
END_DATE = datetime(2026, 12, 19)

# 模拟周期
SIMULATION_DAYS = 30


# 门店需求系数
STORE_FACTORS = {
    "中央广场店": 1.3,
    "大学城店": 1.0,
    "社区店": 0.8,
}


# 商品日均需求量（基础值）
PRODUCT_DAILY_DEMAND = {
    "牛角包": 35,
    "原味吐司": 25,
    "全麦吐司": 12,
    "奶香餐包": 20,
    "红豆面包": 18,
    "芝士面包": 15,

    "草莓奶油蛋糕": 5,
    "巧克力蛋糕": 4,
    "提拉米苏": 12,
    "芝士蛋糕": 10,

    "蛋挞": 35,
    "泡芙": 20,
    "可颂三明治": 15,
    "肉松卷": 18,

    "美式咖啡": 30,
    "拿铁咖啡": 25,
    "鲜榨橙汁": 12,

    "曲奇饼干": 8,
    "坚果酥": 8,
    "蔓越莓饼干": 6,
}


# ============================================================
# 二、读取基础数据
# ============================================================

def load_base_data(db):
    """读取企业、门店和商品基础数据"""

    stores = db.execute(
        text("""
            SELECT id, store_name
            FROM store
            WHERE enterprise_id = :enterprise_id
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    products = db.execute(
        text("""
            SELECT
                id,
                product_name,
                product_code,
                cost_price,
                shelf_life_days
            FROM product
            WHERE enterprise_id = :enterprise_id
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    return stores, products


# ============================================================
# 三、生成生产批次
# ============================================================

def generate_batches(stores, products):
    """根据商品保质期和门店经营特征生成生产批次"""

    rng = random.Random(RANDOM_SEED)

    batches = []

    start_date = END_DATE - timedelta(days=SIMULATION_DAYS - 1)

    for store in stores:

        store_name = store["store_name"]
        store_factor = STORE_FACTORS[store_name]

        for product in products:

            product_name = product["product_name"]
            shelf_life = product["shelf_life_days"]

            daily_demand = PRODUCT_DAILY_DEMAND[product_name]

            # 根据保质期确定生产间隔
            if shelf_life <= 1:
                production_interval = 1
            elif shelf_life <= 3:
                production_interval = 2
            else:
                production_interval = 6

            production_date = start_date
            batch_index = 0

            while production_date <= END_DATE:

                batch_index += 1

                # 当前生产日期在模拟周期中的进度
                progress = (
                    (production_date - start_date).days
                    / (SIMULATION_DAYS - 1)
                )

                # 基础生产量：覆盖下一个生产周期的预计需求
                quantity = (
                    daily_demand
                    * store_factor
                    * production_interval
                )

                # 中央广场店牛角包：生产偏多
                if (
                    store_name == "中央广场店"
                    and product_name == "牛角包"
                ):
                    quantity *= 1.6

                # 大学城店原味吐司：近期需求逐步增长
                if (
                    store_name == "大学城店"
                    and product_name == "原味吐司"
                ):
                    quantity *= 1 + 0.5 * progress

                # 社区店短保商品：适当过量生产
                if (
                    store_name == "社区店"
                    and shelf_life <= 2
                ):
                    quantity *= 1.25

                # 加入可复现的随机波动
                quantity *= rng.uniform(0.9, 1.1)

                actual_quantity = max(1, round(quantity))

                planned_quantity = round(
                    actual_quantity * 1.05
                )

                # 基础生产成本
                unit_cost = Decimal(
                    str(product["cost_price"])
                )

                # 草莓奶油蛋糕：成本随时间逐步上涨
                if product_name == "草莓奶油蛋糕":

                    cost_factor = 1 + 0.1 * progress

                    unit_cost = (
                        unit_cost
                        * Decimal(str(cost_factor))
                    ).quantize(Decimal("0.01"))

                batch_no = (
                    f"PB_{store['id']}_"
                    f"{product['id']}_"
                    f"{batch_index:03d}"
                )

                expiry_date = (
                    production_date
                    + timedelta(days=shelf_life)
                )

                batches.append({
                    "enterprise_id": ENTERPRISE_ID,
                    "store_id": store["id"],
                    "store_name": store_name,
                    "product_id": product["id"],
                    "product_name": product_name,
                    "batch_no": batch_no,
                    "production_date": production_date,
                    "planned_quantity": planned_quantity,
                    "actual_quantity": actual_quantity,
                    "unit_cost": unit_cost,
                    "expiry_date": expiry_date,
                })

                production_date += timedelta(
                    days=production_interval
                )

    return batches


# ============================================================
# 四、生产批次数据质量检查
# ============================================================

def validate_batches(batches):
    """自动检查生产批次数据质量"""

    print("\n" + "=" * 60)
    print("生产批次数据质量检查")
    print("=" * 60)

    errors = []

    # 1. 检查总数量
    if len(batches) != 1170:
        errors.append(
            f"批次数量错误：预期1170，实际{len(batches)}"
        )

    # 2. 检查批次编号是否重复
    batch_numbers = [
        batch["batch_no"] for batch in batches
    ]

    if len(batch_numbers) != len(set(batch_numbers)):
        errors.append("存在重复的生产批次编号")

    # 3. 检查生产数量
    for batch in batches:

        if batch["actual_quantity"] <= 0:
            errors.append(
                f"批次{batch['batch_no']}生产数量不合法"
            )

        if batch["planned_quantity"] < batch["actual_quantity"]:
            errors.append(
                f"批次{batch['batch_no']}计划数量小于实际数量"
            )

        if batch["unit_cost"] < 0:
            errors.append(
                f"批次{batch['batch_no']}生产成本不合法"
            )

        if batch["expiry_date"] <= batch["production_date"]:
            errors.append(
                f"批次{batch['batch_no']}到期日期不合法"
            )

    # 4. 检查草莓奶油蛋糕成本趋势
    strawberry_batches = [
        batch for batch in batches
        if batch["product_name"] == "草莓奶油蛋糕"
    ]

    strawberry_batches.sort(
        key=lambda x: (
            x["store_id"],
            x["production_date"]
        )
    )

    for store_id in [1, 2, 3]:

        costs = [
            batch["unit_cost"]
            for batch in strawberry_batches
            if batch["store_id"] == store_id
        ]

        if any(
            costs[i] > costs[i + 1]
            for i in range(len(costs) - 1)
        ):
            errors.append(
                f"门店{store_id}草莓奶油蛋糕成本没有持续上涨"
            )

    # 输出检查结果
    if errors:

        print("检查未通过：")

        for error in errors:
            print(f"❌ {error}")

        return False

    print("总批次数量：通过")
    print("批次编号唯一性：通过")
    print("生产数量合法性：通过")
    print("计划数量合理性：通过")
    print("生产成本合法性：通过")
    print("生产日期与到期日期：通过")
    print("草莓奶油蛋糕成本趋势：通过")

    print("\n所有数据质量检查通过！")

    return True


# ============================================================
# 五、将生产数据写入 MySQL
# ============================================================

def save_batches_to_database(db, batches):
    """
    将生产批次、库存批次和生产入库流水写入数据库。

    三张表使用同一个事务：
    任意一步失败，全部回滚。
    """

    print("\n" + "=" * 60)
    print("开始写入数据库")
    print("=" * 60)

    # 检查生成数据所属企业
    if any(
        batch["enterprise_id"] != ENTERPRISE_ID
        for batch in batches
    ):
        raise ValueError("发现不属于目标企业的数据，停止写入。")

    # 先结束读取基础数据时自动开启的只读事务
    db.rollback()

    try:

        # 所有写入操作处于同一个事务中
        with db.begin():

            # 锁定企业记录，避免多个生成程序同时写入
            enterprise = db.execute(
                text("""
                    SELECT id
                    FROM enterprise
                    WHERE id = :enterprise_id
                    FOR UPDATE
                """),
                {"enterprise_id": ENTERPRISE_ID}
            ).first()

            if enterprise is None:
                raise ValueError("目标企业不存在。")

            # 检查目标企业的三张表是否已有数据
            existing = db.execute(
                text("""
                    SELECT
                        (
                            SELECT COUNT(*)
                            FROM production_batch
                            WHERE enterprise_id = :enterprise_id
                        ) AS production_count,

                        (
                            SELECT COUNT(*)
                            FROM inventory_batch
                            WHERE enterprise_id = :enterprise_id
                        ) AS inventory_count,

                        (
                            SELECT COUNT(*)
                            FROM inventory_transaction
                            WHERE enterprise_id = :enterprise_id
                        ) AS transaction_count
                """),
                {"enterprise_id": ENTERPRISE_ID}
            ).mappings().one()

            if any(existing.values()):
                raise ValueError(
                    "目标企业的生产、库存或库存流水表中已经存在数据，"
                    "为避免重复写入，本次操作已取消。"
                )

            print("数据库状态检查通过。")

            # ------------------------------------------------
            # SQL 1：写入生产批次
            # ------------------------------------------------

            production_sql = text("""
                INSERT INTO production_batch (
                    enterprise_id,
                    store_id,
                    product_id,
                    batch_no,
                    production_date,
                    planned_quantity,
                    actual_quantity,
                    unit_cost
                )
                VALUES (
                    :enterprise_id,
                    :store_id,
                    :product_id,
                    :batch_no,
                    :production_date,
                    :planned_quantity,
                    :actual_quantity,
                    :unit_cost
                )
            """)

            # ------------------------------------------------
            # SQL 2：写入库存批次
            # ------------------------------------------------

            inventory_sql = text("""
                INSERT INTO inventory_batch (
                    enterprise_id,
                    store_id,
                    product_id,
                    production_batch_id,
                    batch_no,
                    initial_quantity,
                    remaining_quantity,
                    unit_cost,
                    production_date,
                    expiry_date
                )
                VALUES (
                    :enterprise_id,
                    :store_id,
                    :product_id,
                    :production_batch_id,
                    :batch_no,
                    :quantity,
                    :quantity,
                    :unit_cost,
                    :production_date,
                    :expiry_date
                )
            """)

            # ------------------------------------------------
            # SQL 3：写入生产入库流水
            # ------------------------------------------------

            transaction_sql = text("""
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
                    'PRODUCTION',
                    :quantity,
                    0,
                    :quantity,
                    :unit_cost,
                    'PRODUCTION_BATCH',
                    :production_batch_id,
                    NULL,
                    '模拟数据：生产入库'
                )
            """)

            print("\n开始写入生产批次……")

            for index, batch in enumerate(batches, start=1):

                # 1. 写入生产批次
                production_result = db.execute(
                    production_sql,
                    {
                        "enterprise_id": batch["enterprise_id"],
                        "store_id": batch["store_id"],
                        "product_id": batch["product_id"],
                        "batch_no": batch["batch_no"],
                        "production_date": batch["production_date"],
                        "planned_quantity": batch["planned_quantity"],
                        "actual_quantity": batch["actual_quantity"],
                        "unit_cost": batch["unit_cost"],
                    }
                )

                production_batch_id = production_result.lastrowid

                if not production_batch_id:
                    raise RuntimeError(
                        f"生产批次 {batch['batch_no']} 未能获取自增 ID。"
                    )

                # 2. 写入库存批次
                inventory_result = db.execute(
                    inventory_sql,
                    {
                        "enterprise_id": batch["enterprise_id"],
                        "store_id": batch["store_id"],
                        "product_id": batch["product_id"],
                        "production_batch_id": production_batch_id,
                        "batch_no": batch["batch_no"],
                        "quantity": batch["actual_quantity"],
                        "unit_cost": batch["unit_cost"],
                        "production_date": batch["production_date"],
                        "expiry_date": batch["expiry_date"],
                    }
                )

                inventory_batch_id = inventory_result.lastrowid

                if not inventory_batch_id:
                    raise RuntimeError(
                        f"库存批次 {batch['batch_no']} 未能获取自增 ID。"
                    )

                # 3. 写入生产入库流水
                db.execute(
                    transaction_sql,
                    {
                        "enterprise_id": batch["enterprise_id"],
                        "store_id": batch["store_id"],
                        "product_id": batch["product_id"],
                        "inventory_batch_id": inventory_batch_id,
                        "transaction_no": f"IT_{batch['batch_no']}",
                        "quantity": batch["actual_quantity"],
                        "unit_cost": batch["unit_cost"],
                        "production_batch_id": production_batch_id,
                    }
                )

                # 每100条显示一次进度
                if index % 100 == 0:
                    print(f"已处理 {index}/{len(batches)} 条生产批次")

        # 离开 with db.begin() 后，事务自动提交

        print("\n数据库写入事务已成功提交！")

    except Exception as e:

        # 事务发生异常时，SQLAlchemy 会自动回滚
        print("\n数据写入失败，事务已回滚。")
        print(f"错误信息：{e}")

        raise

    # ========================================================
    # 六、写入完成后的数量检查
    # ========================================================

    print("\n开始检查写入结果……")

    counts = db.execute(
        text("""
            SELECT
                (
                    SELECT COUNT(*)
                    FROM production_batch
                    WHERE enterprise_id = :enterprise_id
                ) AS production_count,

                (
                    SELECT COUNT(*)
                    FROM inventory_batch
                    WHERE enterprise_id = :enterprise_id
                ) AS inventory_count,

                (
                    SELECT COUNT(*)
                    FROM inventory_transaction
                    WHERE enterprise_id = :enterprise_id
                    AND transaction_type = 'PRODUCTION'
                ) AS transaction_count
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().one()

    print(f"生产批次：{counts['production_count']} 条")
    print(f"库存批次：{counts['inventory_count']} 条")
    print(f"生产入库流水：{counts['transaction_count']} 条")

    expected_count = len(batches)

    if (
        counts["production_count"] != expected_count
        or counts["inventory_count"] != expected_count
        or counts["transaction_count"] != expected_count
    ):
        raise RuntimeError("写入后的数据数量检查未通过。")

    # 检查生产批次与库存批次关联
    broken_links = db.execute(
        text("""
            SELECT COUNT(*)
            FROM inventory_batch ib

            LEFT JOIN production_batch pb
                ON ib.production_batch_id = pb.id

            WHERE ib.enterprise_id = :enterprise_id
              AND (
                    pb.id IS NULL
                    OR ib.initial_quantity <> pb.actual_quantity
                    OR ib.product_id <> pb.product_id
                    OR ib.store_id <> pb.store_id
              )
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).scalar()

    # 检查库存流水与库存批次关联
    broken_transactions = db.execute(
        text("""
            SELECT COUNT(*)
            FROM inventory_transaction it

            LEFT JOIN inventory_batch ib
                ON it.inventory_batch_id = ib.id

            WHERE it.enterprise_id = :enterprise_id
              AND it.transaction_type = 'PRODUCTION'
              AND (
                    ib.id IS NULL
                    OR it.quantity_before <> 0
                    OR it.quantity_change <> ib.initial_quantity
                    OR it.quantity_after <> ib.initial_quantity
                    OR it.product_id <> ib.product_id
                    OR it.store_id <> ib.store_id
              )
        """),
        {"enterprise_id": ENTERPRISE_ID}
    ).scalar()

    if broken_links != 0 or broken_transactions != 0:
        raise RuntimeError(
            "数据关联检查未通过，请检查数据库。"
        )

    print("生产批次与库存批次关联：通过")
    print("库存流水数量一致性：通过")

    print("\n所有数据库写入检查通过！")


# ============================================================
# 七、生产批次预览
# ============================================================

def preview_batches(batches):
    """打印生产批次预览"""

    print("=" * 60)
    print("BakeMind AI 生产批次模拟预览")
    print("=" * 60)

    print(
        f"模拟开始日期："
        f"{END_DATE - timedelta(days=SIMULATION_DAYS - 1)}"
    )

    print(f"模拟结束日期：{END_DATE}")
    print(f"生产批次数量：{len(batches)}")

    print("\n各门店生产批次数量：")

    for store_name in STORE_FACTORS:

        count = sum(
            1 for batch in batches
            if batch["store_name"] == store_name
        )

        print(f"{store_name}：{count} 条")

    print("\n重点商品批次预览：")

    important_products = [
        "牛角包",
        "原味吐司",
        "草莓奶油蛋糕",
    ]

    for store_name in STORE_FACTORS:

        for product_name in important_products:

            selected = [
                batch for batch in batches
                if batch["store_name"] == store_name
                and batch["product_name"] == product_name
            ]

            print(f"\n{store_name} - {product_name}")

            # 展示前3条和最后1条
            preview = selected[:3]

            if len(selected) > 3:
                preview.append(selected[-1])

            for batch in preview:

                print(
                    f"日期：{batch['production_date'].date()} | "
                    f"数量：{batch['actual_quantity']} | "
                    f"成本：{batch['unit_cost']} | "
                    f"到期：{batch['expiry_date'].date()}"
                )

    print("\n模拟预览完成。")


# ============================================================
# 八、主程序
# ============================================================

def main():

    db = SessionLocal()

    try:

        print("\n正在读取企业基础数据……")

        stores, products = load_base_data(db)

        if len(stores) != 3 or len(products) != 20:
            raise ValueError(
                "基础数据数量不符合预期，停止生成。"
            )

        print(f"门店数量：{len(stores)}")
        print(f"商品数量：{len(products)}")

        # 生成生产批次
        batches = generate_batches(stores, products)

        # 数据质量检查
        if not validate_batches(batches):
            print("\n数据质量检查未通过，停止后续操作。")
            return

        # 预览模拟数据
        preview_batches(batches)

        # 写入数据库
        save_batches_to_database(db, batches)

        print("\n" + "=" * 60)
        print("BakeMind AI 生产与库存基础数据初始化完成！")
        print("=" * 60)

    except Exception as e:

        print(f"\n程序执行失败：{e}")

    finally:

        db.close()


if __name__ == "__main__":
    main()
"""
BakeMind AI 销售模拟脚本

功能：
1. 读取商品、门店和库存批次
2. 检查基础数据
3. 测试 FEFO 库存分配逻辑
4. 模拟 2026-11-20 至 2026-12-19 的销售需求
5. 在内存中分配库存
6. 输出销售模拟结果

注意：
本脚本只读取数据库，不执行 INSERT、UPDATE、DELETE。
不会修改真实库存。
"""

import sys
import random

from pathlib import Path
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import text


# ============================================================
# 一、模拟参数
# ============================================================

ENTERPRISE_ID = 1

START_DATE = date(2026, 11, 20)
END_DATE = date(2026, 12, 19)

RANDOM_SEED = 20261219

# 门店日均需求系数
STORE_DEMAND_FACTORS = {
    "中央广场店": Decimal("1.3"),
    "大学城店": Decimal("1.0"),
    "社区店": Decimal("0.8"),
}

# 商品基础日均需求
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
# 二、通用辅助函数
# ============================================================

def to_decimal(value):
    """将数值安全转换为 Decimal。"""
    if value is None:
        return Decimal("0")

    return Decimal(str(value))


def get_field(row, *names, default=None):
    """
    从数据库记录中读取字段。

    支持多个候选字段名，减少不同字段命名造成的问题。
    """
    for name in names:
        if name in row:
            return row[name]

    return default


def to_date(value):
    """将数据库日期或时间转换为 date。"""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return datetime.fromisoformat(value).date()

    raise ValueError(f"无法识别日期字段：{value}")


def money(value):
    """金额保留两位小数。"""
    return to_decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def print_line():
    print("=" * 65)


# ============================================================
# 三、读取基础数据
# ============================================================

def load_products(db):
    """读取商品数据。"""

    sql = text("""
        SELECT *
        FROM product
        WHERE enterprise_id = :enterprise_id
        ORDER BY id
    """)

    rows = db.execute(
        sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    products = []

    for row in rows:
        product_id = get_field(row, "id")

        product_name = get_field(
            row,
            "product_name",
            "name"
        )

        sale_price = get_field(
            row,
            "sale_price",
            "selling_price"
        )

        if product_id is None:
            raise ValueError("商品数据缺少 id 字段")

        if not product_name:
            raise ValueError(
                f"商品 {product_id} 缺少商品名称"
            )

        if sale_price is None:
            raise ValueError(
                f"商品 {product_name} 缺少 sale_price 字段"
            )

        status = get_field(row, "status", default=1)

        if status is not None and int(status) != 1:
            continue

        products.append({
            "id": int(product_id),
            "product_name": str(product_name),
            "sale_price": to_decimal(sale_price),
            "raw": dict(row),
        })

    return products


def load_stores(db):
    """读取门店数据。"""

    sql = text("""
        SELECT *
        FROM store
        WHERE enterprise_id = :enterprise_id
        ORDER BY id
    """)

    rows = db.execute(
        sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    stores = []

    for row in rows:
        store_id = get_field(row, "id")

        store_name = get_field(
            row,
            "store_name",
            "name"
        )

        if store_id is None:
            raise ValueError("门店数据缺少 id 字段")

        if not store_name:
            raise ValueError(
                f"门店 {store_id} 缺少门店名称"
            )

        status = get_field(row, "status", default=1)

        if status is not None and int(status) != 1:
            continue

        stores.append({
            "id": int(store_id),
            "store_name": str(store_name),
        })

    return stores


def load_inventory_batches(db):
    """
    读取库存批次。

    注意：
    只读取数据库，不修改库存。
    """

    sql = text("""
        SELECT *
        FROM inventory_batch
        WHERE enterprise_id = :enterprise_id
        ORDER BY id
    """)

    rows = db.execute(
        sql,
        {"enterprise_id": ENTERPRISE_ID}
    ).mappings().all()

    batches = []

    for row in rows:

        batch_id = get_field(row, "id")

        if batch_id is None:
            raise ValueError("库存批次缺少 id 字段")

        initial_quantity = to_decimal(
            get_field(row, "initial_quantity")
        )

        remaining_quantity = to_decimal(
            get_field(row, "remaining_quantity")
        )

        unit_cost = to_decimal(
            get_field(row, "unit_cost")
        )

        production_date = to_date(
            get_field(row, "production_date")
        )

        expiry_date = to_date(
            get_field(row, "expiry_date")
        )

        batches.append({
            "id": int(batch_id),

            "enterprise_id": int(
                get_field(row, "enterprise_id")
            ),

            "store_id": int(
                get_field(row, "store_id")
            ),

            "product_id": int(
                get_field(row, "product_id")
            ),

            "batch_no": get_field(
                row,
                "batch_no",
                default=str(batch_id)
            ),

            "initial_quantity": initial_quantity,

            "remaining_quantity": remaining_quantity,

            "unit_cost": unit_cost,

            "production_date": production_date,

            "expiry_date": expiry_date,

            "raw": dict(row),
        })

    return batches


# ============================================================
# 四、基础数据检查
# ============================================================

def preview_basic_data(db):

    print_line()
    print("BakeMind AI 销售模拟：基础数据检查")
    print_line()

    products = load_products(db)
    stores = load_stores(db)
    batches = load_inventory_batches(db)

    print(f"模拟开始日期：{START_DATE}")
    print(f"模拟结束日期：{END_DATE}")

    print()

    print(f"在售商品数量：{len(products)}")
    print(f"门店数量：{len(stores)}")
    print(f"库存批次数量：{len(batches)}")

    print()
    print("【门店信息】")

    for store in stores:
        print(
            f"门店ID：{store['id']}，"
            f"门店名称：{store['store_name']}"
        )

    print()
    print("【商品信息】")

    for product in products:
        print(
            f"商品ID：{product['id']}，"
            f"商品名称：{product['product_name']}，"
            f"售价：{product['sale_price']}"
        )

    print()

    # 检查商品数量
    assert len(products) == 20, (
        f"商品数量异常，预期20个，实际{len(products)}个"
    )

    # 检查门店数量
    assert len(stores) == 3, (
        f"门店数量异常，预期3家，实际{len(stores)}家"
    )

    # 检查库存数量
    assert len(batches) > 0, "库存批次为空"

    # 检查库存数量合法性
    for batch in batches:

        assert batch["initial_quantity"] >= 0

        assert batch["remaining_quantity"] >= 0

        assert (
            batch["remaining_quantity"]
            <= batch["initial_quantity"]
        ), (
            f"库存数量异常：{batch['batch_no']}"
        )

        assert batch["unit_cost"] >= 0

        assert (
            batch["expiry_date"]
            >= batch["production_date"]
        ), (
            f"批次日期异常：{batch['batch_no']}"
        )

    print("基础数据检查：通过")
    print("商品数量检查：通过")
    print("门店数量检查：通过")
    print("库存数量检查：通过")
    print("批次日期检查：通过")

    print_line()

    return products, stores, batches


# ============================================================
# 五、需求生成
# ============================================================

def generate_daily_demand(
    rng,
    store,
    product,
    current_date,
    progress
):
    """
    生成某门店某商品某一天的需求量。

    progress：
    模拟进度，范围 0~1。
    """

    product_name = product["product_name"]

    base_demand = PRODUCT_DAILY_DEMAND.get(
        product_name,
        10
    )

    store_name = store["store_name"]

    store_factor = STORE_DEMAND_FACTORS.get(
        store_name,
        Decimal("1.0")
    )

    # 大学城店原味吐司需求逐渐增长
    trend_factor = Decimal("1.0")

    if (
        store_name == "大学城店"
        and product_name == "原味吐司"
    ):
        trend_factor = (
            Decimal("1.0")
            + Decimal("0.6") * Decimal(str(progress))
        )

    # 中央广场店牛角包需求降低
    if (
        store_name == "中央广场店"
        and product_name == "牛角包"
    ):
        store_factor *= Decimal("0.85")

    # 随机波动
    random_factor = Decimal(
        str(rng.uniform(0.9, 1.1))
    )

    demand = (
        Decimal(str(base_demand))
        * store_factor
        * trend_factor
        * random_factor
    )

    demand = demand.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )

    return demand


# ============================================================
# 六、FEFO 库存分配
# ============================================================

def allocate_inventory(
    inventory_batches,
    store_id,
    product_id,
    demand,
    current_date
):
    """
    按 FEFO 原则分配库存。

    FEFO：
    优先销售最早到期的库存批次。

    仅修改传入的内存库存列表。
    """

    demand = to_decimal(demand)

    remaining_demand = demand

    allocated_batches = []

    # 只选择符合销售条件的批次
    available_batches = []

    for batch in inventory_batches:

        if batch["store_id"] != store_id:
            continue

        if batch["product_id"] != product_id:
            continue

        if batch["remaining_quantity"] <= 0:
            continue

        # 尚未生产的批次不能销售
        if batch["production_date"] > current_date:
            continue

        # 到期日当天不销售
        if batch["expiry_date"] <= current_date:
            continue

        available_batches.append(batch)

    # FEFO：先到期先出
    available_batches.sort(
        key=lambda batch: (
            batch["expiry_date"],
            batch["production_date"],
            batch["id"],
        )
    )

    total_cost = Decimal("0")

    fulfilled_quantity = Decimal("0")

    for batch in available_batches:

        if remaining_demand <= 0:
            break

        available_quantity = batch[
            "remaining_quantity"
        ]

        allocated_quantity = min(
            available_quantity,
            remaining_demand
        )

        if allocated_quantity <= 0:
            continue

        # 只修改内存中的剩余库存
        batch["remaining_quantity"] -= allocated_quantity

        remaining_demand -= allocated_quantity

        fulfilled_quantity += allocated_quantity

        batch_cost = (
            allocated_quantity
            * batch["unit_cost"]
        )

        total_cost += batch_cost

        allocated_batches.append({

            "inventory_batch_id": batch["id"],

            "batch_no": batch["batch_no"],

            "quantity": allocated_quantity,

            "unit_cost": batch["unit_cost"],

            "total_cost": batch_cost,

            "expiry_date": batch["expiry_date"],
        })

    unmet_quantity = remaining_demand

    if fulfilled_quantity > 0:

        average_cost = (
            total_cost / fulfilled_quantity
        )

    else:

        average_cost = Decimal("0")

    return {

        "allocated_batches": allocated_batches,

        "fulfilled_quantity": fulfilled_quantity,

        "unmet_quantity": unmet_quantity,

        "average_cost": average_cost,

        "total_cost": total_cost,
    }


# ============================================================
# 七、FEFO 逻辑测试
# ============================================================

def test_fefo_allocation(db):

    print_line()
    print("FEFO 库存分配逻辑测试")
    print_line()

    batches = load_inventory_batches(db)

    # 找出至少有两个有效库存批次的商品
    test_group = {}

    for batch in batches:

        if batch["remaining_quantity"] <= 0:
            continue

        key = (
            batch["store_id"],
            batch["product_id"]
        )

        test_group.setdefault(key, []).append(batch)

    test_key = None

    for key, group in test_group.items():

        if len(group) >= 2:
            test_key = key
            break

    if test_key is None:

        print("当前没有足够的库存批次进行 FEFO 测试")

        return

    store_id, product_id = test_key

    group = test_group[test_key]

    group.sort(
        key=lambda batch: (
            batch["expiry_date"],
            batch["production_date"],
            batch["id"],
        )
    )

    # 选择当前最早到期的批次
    earliest_batch = group[0]

    test_date = earliest_batch["production_date"]

    if test_date < START_DATE:
        test_date = START_DATE

    # 仅使用复制后的内存数据进行测试
    test_batches = [
        dict(batch)
        for batch in batches
    ]

    # 测试需求量不超过最早批次库存
    test_demand = min(
        earliest_batch["remaining_quantity"],
        Decimal("1")
    )

    result = allocate_inventory(
        inventory_batches=test_batches,
        store_id=store_id,
        product_id=product_id,
        demand=test_demand,
        current_date=test_date,
    )

    if result["fulfilled_quantity"] != test_demand:

        raise AssertionError("FEFO 测试未能满足测试需求")

    if not result["allocated_batches"]:

        raise AssertionError("FEFO 没有分配任何库存")

    first_allocated = result[
        "allocated_batches"
    ][0]

    if (
        first_allocated["inventory_batch_id"]
        != earliest_batch["id"]
    ):

        raise AssertionError(
            "FEFO 错误：没有优先分配最早到期批次"
        )

    print(f"测试门店ID：{store_id}")
    print(f"测试商品ID：{product_id}")
    print(f"测试需求量：{test_demand}")
    print(
        f"优先分配批次：{first_allocated['batch_no']}"
    )

    print("FEFO 规则测试：通过")

    print_line()


# ============================================================
# 八、销售模拟
# ============================================================

def simulate_sales(db):

    print_line()
    print("BakeMind AI 销售模拟")
    print_line()

    rng = random.Random(RANDOM_SEED)

    products = load_products(db)

    stores = load_stores(db)

    # 读取真实库存后，在内存中进行模拟
    inventory_batches = load_inventory_batches(db)

    # 商品和门店映射
    product_map = {
        product["id"]: product
        for product in products
    }

    store_map = {
        store["id"]: store
        for store in stores
    }

    # 统计结果
    total_demand = Decimal("0")

    total_sold = Decimal("0")

    total_unmet = Decimal("0")

    total_revenue = Decimal("0")

    total_cost = Decimal("0")

    detail_results = {}

    # 日期数量
    total_days = (
        END_DATE - START_DATE
    ).days + 1

    # 按门店、商品、日期生成需求
    for store in stores:

        for product in products:

            key = (
                store["id"],
                product["id"]
            )

            detail_results[key] = {

                "store_name": store["store_name"],

                "product_name": product["product_name"],

                "demand": Decimal("0"),

                "sold": Decimal("0"),

                "unmet": Decimal("0"),

                "revenue": Decimal("0"),

                "cost": Decimal("0"),
            }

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

                # 生成需求
                demand = generate_daily_demand(
                    rng=rng,
                    store=store,
                    product=product,
                    current_date=current_date,
                    progress=progress,
                )

                # 按 FEFO 分配库存
                allocation = allocate_inventory(
                    inventory_batches=inventory_batches,
                    store_id=store["id"],
                    product_id=product["id"],
                    demand=demand,
                    current_date=current_date,
                )

                sold = allocation[
                    "fulfilled_quantity"
                ]

                unmet = allocation[
                    "unmet_quantity"
                ]

                revenue = (
                    sold * product["sale_price"]
                )

                cost = allocation["total_cost"]

                # 更新全局统计
                total_demand += demand

                total_sold += sold

                total_unmet += unmet

                total_revenue += revenue

                total_cost += cost

                # 更新门店商品统计
                result = detail_results[key]

                result["demand"] += demand

                result["sold"] += sold

                result["unmet"] += unmet

                result["revenue"] += revenue

                result["cost"] += cost

    # ========================================================
    # 九、输出全企业模拟结果
    # ========================================================

    total_profit = total_revenue - total_cost

    if total_revenue > 0:

        gross_margin = (
            total_profit / total_revenue
        )

    else:

        gross_margin = Decimal("0")

    if total_demand > 0:

        fulfillment_rate = (
            total_sold / total_demand
        )

    else:

        fulfillment_rate = Decimal("0")

    print()
    print("【全企业销售模拟结果】")

    print(f"模拟天数：{total_days}")

    print(f"总需求量：{total_demand}")

    print(f"实际销量：{total_sold}")

    print(f"未满足需求：{total_unmet}")

    print(f"销售额：¥{money(total_revenue)}")

    print(f"销售成本：¥{money(total_cost)}")

    print(f"模拟毛利：¥{money(total_profit)}")

    print(
        f"模拟毛利率：{gross_margin * 100:.2f}%"
    )

    print(
        f"需求满足率：{fulfillment_rate * 100:.2f}%"
    )

    # ========================================================
    # 十、输出门店商品明细
    # ========================================================

    print()
    print_line()
    print("【门店商品销售明细】")
    print_line()

    for store in stores:

        print()
        print(f"门店：{store['store_name']}")

        print(
            f"{'商品名称':<12}"
            f"{'需求量':>8}"
            f"{'实际销量':>10}"
            f"{'缺货量':>8}"
            f"{'销售额':>12}"
            f"{'销售成本':>12}"
        )

        for product in products:

            key = (
                store["id"],
                product["id"]
            )

            result = detail_results[key]

            print(
                f"{result['product_name']:<12}"
                f"{str(result['demand']):>8}"
                f"{str(result['sold']):>10}"
                f"{str(result['unmet']):>8}"
                f"{money(result['revenue']):>12}"
                f"{money(result['cost']):>12}"
            )

    print()
    print_line()

    print("销售模拟完成！")

    print("注意：本次模拟仅在内存中扣减库存。")

    print("数据库中的库存和销售数据均未修改。")

    print_line()

    return {
        "total_demand": total_demand,
        "total_sold": total_sold,
        "total_unmet": total_unmet,
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "total_profit": total_profit,
        "gross_margin": gross_margin,
        "fulfillment_rate": fulfillment_rate,
        "details": detail_results,
    }


# ============================================================
# 十一、程序入口
# ============================================================

def main():

    # 将 backend 目录加入 Python 搜索路径
    backend_dir = Path(__file__).resolve().parents[1]

    sys.path.insert(
        0,
        str(backend_dir)
    )

    from app.core.database import SessionLocal

    db = SessionLocal()

    try:

        # 第一步：基础数据检查
        preview_basic_data(db)

        # 第二步：FEFO 逻辑测试
        test_fefo_allocation(db)

        # 第三步：销售模拟
        simulate_sales(db)

    finally:

        db.close()


if __name__ == "__main__":

    main()
USE bake_mind_ai;

-- =====================================================
-- BakeMind AI
-- 商品分类与商品基础数据初始化
-- 模拟企业：麦香时刻烘焙
-- 商品分类：5个
-- 商品数量：20个
-- =====================================================


-- 1. 获取企业ID
SET @enterprise_id = (
    SELECT id
    FROM enterprise
    WHERE enterprise_code = 'BAKEMIND_DEMO_001'
);


-- 2. 初始化商品分类
INSERT INTO product_category (
    enterprise_id,
    parent_id,
    category_name,
    category_code,
    sort_order,
    status
)
VALUES
(@enterprise_id, NULL, '面包类', 'BREAD', 1, 1),
(@enterprise_id, NULL, '蛋糕类', 'CAKE', 2, 1),
(@enterprise_id, NULL, '西点类', 'PASTRY', 3, 1),
(@enterprise_id, NULL, '饮品类', 'DRINK', 4, 1),
(@enterprise_id, NULL, '其他食品类', 'OTHER', 5, 1)

ON DUPLICATE KEY UPDATE
    id = id;


-- 3. 初始化商品信息
INSERT INTO product (
    enterprise_id,
    category_id,
    product_name,
    product_code,
    specification,
    unit,
    sale_price,
    cost_price,
    shelf_life_days,
    description,
    status
)

SELECT
    @enterprise_id,
    c.id,
    p.product_name,
    p.product_code,
    p.specification,
    p.unit,
    p.sale_price,
    p.cost_price,
    p.shelf_life_days,
    p.description,
    1

FROM (

    -- 面包类：6种
    SELECT
        'BREAD' AS category_code,
        '牛角包' AS product_name,
        'BREAD_001' AS product_code,
        '单个装' AS specification,
        '个' AS unit,
        12.00 AS sale_price,
        4.20 AS cost_price,
        2 AS shelf_life_days,
        '经典黄油牛角包，重点模拟临期库存积压场景' AS description

    UNION ALL

    SELECT 'BREAD', '原味吐司', 'BREAD_002',
           '450g/袋', '袋', 16.00, 5.20, 3,
           '基础早餐吐司，重点模拟销量增长和库存不足场景'

    UNION ALL

    SELECT 'BREAD', '全麦吐司', 'BREAD_003',
           '450g/袋', '袋', 19.00, 7.50, 3,
           '全麦面包，面向健康饮食消费群体'

    UNION ALL

    SELECT 'BREAD', '奶香餐包', 'BREAD_004',
           '6个/袋', '袋', 18.00, 6.80, 2,
           '小包装奶香餐包'

    UNION ALL

    SELECT 'BREAD', '红豆面包', 'BREAD_005',
           '单个装', '个', 10.00, 3.60, 2,
           '红豆馅软面包'

    UNION ALL

    SELECT 'BREAD', '芝士面包', 'BREAD_006',
           '单个装', '个', 14.00, 5.80, 2,
           '芝士夹心面包'

    -- 蛋糕类：4种
    UNION ALL

    SELECT 'CAKE', '草莓奶油蛋糕', 'CAKE_001',
           '6英寸', '个', 168.00, 82.00, 1,
           '新鲜草莓奶油蛋糕，重点模拟毛利率变化场景'

    UNION ALL

    SELECT 'CAKE', '巧克力蛋糕', 'CAKE_002',
           '6英寸', '个', 158.00, 72.00, 1,
           '巧克力奶油蛋糕'

    UNION ALL

    SELECT 'CAKE', '提拉米苏', 'CAKE_003',
           '单份装', '份', 22.00, 9.50, 2,
           '经典提拉米苏甜品'

    UNION ALL

    SELECT 'CAKE', '芝士蛋糕', 'CAKE_004',
           '单份装', '份', 25.00, 11.00, 2,
           '浓郁芝士蛋糕'

    -- 西点类：4种
    UNION ALL

    SELECT 'PASTRY', '蛋挞', 'PASTRY_001',
           '单个装', '个', 6.00, 2.10, 1,
           '经典葡式蛋挞'

    UNION ALL

    SELECT 'PASTRY', '泡芙', 'PASTRY_002',
           '单个装', '个', 9.00, 3.50, 1,
           '奶油夹心泡芙'

    UNION ALL

    SELECT 'PASTRY', '可颂三明治', 'PASTRY_003',
           '单个装', '个', 22.00, 9.00, 1,
           '可颂面包搭配新鲜馅料'

    UNION ALL

    SELECT 'PASTRY', '肉松卷', 'PASTRY_004',
           '单个装', '个', 13.00, 4.80, 2,
           '肉松夹心面包卷'

    -- 饮品类：3种
    UNION ALL

    SELECT 'DRINK', '美式咖啡', 'DRINK_001',
           '350ml', '杯', 15.00, 4.00, 1,
           '现制美式咖啡'

    UNION ALL

    SELECT 'DRINK', '拿铁咖啡', 'DRINK_002',
           '350ml', '杯', 22.00, 7.00, 1,
           '现制鲜奶拿铁'

    UNION ALL

    SELECT 'DRINK', '鲜榨橙汁', 'DRINK_003',
           '350ml', '杯', 18.00, 6.50, 1,
           '现制鲜榨橙汁'

    -- 其他食品类：3种
    UNION ALL

    SELECT 'OTHER', '曲奇饼干', 'OTHER_001',
           '200g/盒', '盒', 32.00, 12.00, 30,
           '独立包装曲奇饼干'

    UNION ALL

    SELECT 'OTHER', '坚果酥', 'OTHER_002',
           '180g/盒', '盒', 29.00, 11.00, 30,
           '坚果酥饼'

    UNION ALL

    SELECT 'OTHER', '蔓越莓饼干', 'OTHER_003',
           '200g/盒', '盒', 35.00, 13.00, 30,
           '蔓越莓风味饼干'

) AS p

JOIN product_category c
    ON c.enterprise_id = @enterprise_id
   AND c.category_code = p.category_code

ON DUPLICATE KEY UPDATE
    id = id;


-- =====================================================
-- 4. 数据验收
-- =====================================================

-- 检查分类数量
SELECT
    category_code,
    category_name,
    status
FROM product_category
WHERE enterprise_id = @enterprise_id
ORDER BY sort_order;


-- 检查商品数量及商品信息
SELECT
    p.id,
    c.category_name,
    p.product_name,
    p.product_code,
    p.sale_price,
    p.cost_price,
    p.shelf_life_days,
    p.status
FROM product p
JOIN product_category c
    ON p.category_id = c.id
WHERE p.enterprise_id = @enterprise_id
ORDER BY c.sort_order, p.product_code;


-- 检查分类和商品总数
SELECT
    (SELECT COUNT(*)
     FROM product_category
     WHERE enterprise_id = @enterprise_id) AS category_count,

    (SELECT COUNT(*)
     FROM product
     WHERE enterprise_id = @enterprise_id) AS product_count;


     
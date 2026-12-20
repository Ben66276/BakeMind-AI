-- =====================================================
-- BakeMind AI
-- 第三组：销售与经营数据表
-- MySQL 8.0+
-- =====================================================

USE bake_mind_ai;


-- =====================================================
-- 10. 促销活动表 promotion
-- =====================================================

CREATE TABLE promotion (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '促销活动ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT DEFAULT NULL COMMENT '适用门店ID，为空表示全企业',

    promotion_code VARCHAR(50) NOT NULL COMMENT '活动编码',
    promotion_name VARCHAR(100) NOT NULL COMMENT '活动名称',

    promotion_type VARCHAR(30) NOT NULL
        COMMENT '活动类型：DISCOUNT折扣，REDUCTION满减，SPECIAL特价',

    start_time DATETIME NOT NULL COMMENT '活动开始时间',
    end_time DATETIME NOT NULL COMMENT '活动结束时间',

    budget DECIMAL(12,2) DEFAULT NULL COMMENT '活动预算',

    status TINYINT NOT NULL DEFAULT 1
        COMMENT '状态：1未开始或进行中，0已停用，2已结束',

    description VARCHAR(500) DEFAULT NULL COMMENT '活动描述',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_enterprise_promotion_code
        (enterprise_id, promotion_code),

    INDEX idx_promotion_time (start_time, end_time),
    INDEX idx_promotion_store (store_id),

    CONSTRAINT fk_promotion_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_promotion_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT chk_promotion_time
        CHECK (end_time > start_time),

    CONSTRAINT chk_promotion_budget
        CHECK (budget IS NULL OR budget >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='促销活动表';


-- =====================================================
-- 11. 促销商品表 promotion_product
-- =====================================================

CREATE TABLE promotion_product (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '促销商品ID',

    promotion_id BIGINT NOT NULL COMMENT '促销活动ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',

    discount_type VARCHAR(20) NOT NULL
        COMMENT '优惠类型：RATE折扣，FIXED_PRICE固定促销价',

    discount_value DECIMAL(10,2) NOT NULL
        COMMENT '优惠值：RATE时表示折扣率，FIXED_PRICE时表示促销价格',

    min_sale_price DECIMAL(10,2) DEFAULT NULL
        COMMENT '最低允许销售价格',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_promotion_product
        (promotion_id, product_id),

    INDEX idx_promotion_product_product (product_id),

    CONSTRAINT fk_promotion_product_promotion
        FOREIGN KEY (promotion_id)
        REFERENCES promotion(id),

    CONSTRAINT fk_promotion_product_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT chk_promotion_discount
        CHECK (
            (discount_type = 'RATE'
                AND discount_value > 0
                AND discount_value <= 1)
            OR
            (discount_type = 'FIXED_PRICE'
                AND discount_value >= 0)
        ),

    CONSTRAINT chk_promotion_min_price
        CHECK (
            min_sale_price IS NULL
            OR min_sale_price >= 0
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='促销商品规则表';


-- =====================================================
-- 12. 销售订单表 sales_order
-- =====================================================

CREATE TABLE sales_order (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '订单ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',

    order_no VARCHAR(64) NOT NULL COMMENT '订单编号',

    order_time DATETIME NOT NULL COMMENT '订单时间',

    order_channel VARCHAR(30) NOT NULL DEFAULT 'OFFLINE'
        COMMENT '销售渠道：OFFLINE线下，ONLINE线上，DELIVERY外卖',

    total_amount DECIMAL(12,2) NOT NULL
        COMMENT '订单原始金额',

    discount_amount DECIMAL(12,2) NOT NULL DEFAULT 0
        COMMENT '订单优惠总金额',

    paid_amount DECIMAL(12,2) NOT NULL
        COMMENT '实际支付金额',

    payment_method VARCHAR(30) DEFAULT NULL
        COMMENT '支付方式',

    status TINYINT NOT NULL DEFAULT 1
        COMMENT '订单状态：1已完成，0已取消，2退款',

    operator_id BIGINT DEFAULT NULL COMMENT '操作用户ID',

    remark VARCHAR(255) DEFAULT NULL COMMENT '订单备注',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_enterprise_order_no
        (enterprise_id, order_no),

    INDEX idx_sales_store_time
        (store_id, order_time),

    INDEX idx_sales_enterprise_time
        (enterprise_id, order_time),

    CONSTRAINT fk_sales_order_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_sales_order_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_sales_order_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_sales_order_amount
        CHECK (
            total_amount >= 0
            AND discount_amount >= 0
            AND paid_amount >= 0
            AND discount_amount <= total_amount
            AND paid_amount <= total_amount
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='销售订单表';


-- =====================================================
-- 13. 订单明细表 sales_order_item
-- =====================================================

CREATE TABLE sales_order_item (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '订单明细ID',

    sales_order_id BIGINT NOT NULL COMMENT '所属订单ID',

    product_id BIGINT NOT NULL COMMENT '商品ID',

    promotion_id BIGINT DEFAULT NULL COMMENT '关联促销活动ID',

    quantity DECIMAL(12,3) NOT NULL COMMENT '销售数量',

    unit_price DECIMAL(10,2) NOT NULL COMMENT '实际销售单价',

    unit_cost DECIMAL(10,2) NOT NULL COMMENT '销售时商品单位成本',

    discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0
        COMMENT '该明细优惠金额',

    line_amount DECIMAL(12,2) NOT NULL
        COMMENT '该明细实际成交金额',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_order_item_order (sales_order_id),
    INDEX idx_order_item_product (product_id),
    INDEX idx_order_item_promotion (promotion_id),

    CONSTRAINT fk_order_item_order
        FOREIGN KEY (sales_order_id)
        REFERENCES sales_order(id),

    CONSTRAINT fk_order_item_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_order_item_promotion
        FOREIGN KEY (promotion_id)
        REFERENCES promotion(id),

    CONSTRAINT chk_order_item_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_order_item_amount
        CHECK (
            unit_price >= 0
            AND unit_cost >= 0
            AND discount_amount >= 0
            AND line_amount >= 0
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='销售订单明细表';


-- =====================================================
-- 14. 订单批次关联表 sales_order_item_batch
-- =====================================================

CREATE TABLE sales_order_item_batch (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '关联记录ID',

    sales_order_item_id BIGINT NOT NULL COMMENT '订单明细ID',

    inventory_batch_id BIGINT NOT NULL COMMENT '库存批次ID',

    quantity DECIMAL(12,3) NOT NULL COMMENT '该批次贡献的销售数量',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_order_item_batch
        (sales_order_item_id, inventory_batch_id),

    INDEX idx_item_batch_inventory
        (inventory_batch_id),

    CONSTRAINT fk_item_batch_order_item
        FOREIGN KEY (sales_order_item_id)
        REFERENCES sales_order_item(id),

    CONSTRAINT fk_item_batch_inventory
        FOREIGN KEY (inventory_batch_id)
        REFERENCES inventory_batch(id),

    CONSTRAINT chk_item_batch_quantity
        CHECK (quantity > 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='订单商品库存批次关联表';


-- =====================================================
-- 15. 损耗记录表 wastage_record
-- =====================================================

CREATE TABLE wastage_record (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '损耗记录ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',

    product_id BIGINT NOT NULL COMMENT '商品ID',

    inventory_batch_id BIGINT NOT NULL COMMENT '库存批次ID',

    wastage_no VARCHAR(64) NOT NULL COMMENT '损耗记录编号',

    wastage_type VARCHAR(30) NOT NULL
        COMMENT '损耗类型：EXPIRED过期，DAMAGED损坏，UNSOLD未售出，OTHER其他',

    quantity DECIMAL(12,3) NOT NULL COMMENT '损耗数量',

    unit_cost DECIMAL(10,2) NOT NULL COMMENT '损耗商品单位成本',

    wastage_amount DECIMAL(12,2) NOT NULL
        COMMENT '损耗金额',

    wastage_time DATETIME NOT NULL COMMENT '损耗发生时间',

    operator_id BIGINT DEFAULT NULL COMMENT '操作用户ID',

    remark VARCHAR(255) DEFAULT NULL COMMENT '损耗说明',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_wastage_no (wastage_no),

    INDEX idx_wastage_store_time
        (store_id, wastage_time),

    INDEX idx_wastage_product
        (product_id),

    INDEX idx_wastage_batch
        (inventory_batch_id),

    CONSTRAINT fk_wastage_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_wastage_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_wastage_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_wastage_inventory_batch
        FOREIGN KEY (inventory_batch_id)
        REFERENCES inventory_batch(id),

    CONSTRAINT fk_wastage_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_wastage_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_wastage_amount
        CHECK (
            unit_cost >= 0
            AND wastage_amount >= 0
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='商品损耗记录表';


-- =====================================================
-- 第三组建表完成
-- =====================================================
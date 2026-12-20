-- =====================================================
-- BakeMind AI
-- 第二组：商品与库存管理表
-- MySQL 8.0+
-- =====================================================

USE bake_mind_ai;


-- =====================================================
-- 5. 商品分类表 product_category
-- =====================================================

CREATE TABLE product_category (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '分类ID',
    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    parent_id BIGINT DEFAULT NULL COMMENT '父级分类ID',
    category_name VARCHAR(100) NOT NULL COMMENT '分类名称',
    category_code VARCHAR(50) NOT NULL COMMENT '分类编码',
    sort_order INT NOT NULL DEFAULT 0 COMMENT '排序',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1启用，0停用',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_enterprise_category_code
        (enterprise_id, category_code),

    INDEX idx_category_parent (parent_id),

    CONSTRAINT fk_category_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_category_parent
        FOREIGN KEY (parent_id)
        REFERENCES product_category(id)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='商品分类表';


-- =====================================================
-- 6. 商品表 product
-- =====================================================

CREATE TABLE product (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '商品ID',
    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    category_id BIGINT NOT NULL COMMENT '商品分类ID',

    product_name VARCHAR(100) NOT NULL COMMENT '商品名称',
    product_code VARCHAR(50) NOT NULL COMMENT '商品编码',

    specification VARCHAR(100) DEFAULT NULL COMMENT '商品规格',
    unit VARCHAR(20) NOT NULL DEFAULT '个' COMMENT '计量单位',

    sale_price DECIMAL(10,2) NOT NULL COMMENT '标准售价',
    cost_price DECIMAL(10,2) NOT NULL COMMENT '单位成本',

    shelf_life_days INT NOT NULL COMMENT '保质期天数',

    description VARCHAR(500) DEFAULT NULL COMMENT '商品描述',

    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1在售，0停售',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_enterprise_product_code
        (enterprise_id, product_code),

    INDEX idx_product_category (category_id),

    CONSTRAINT fk_product_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_product_category
        FOREIGN KEY (category_id)
        REFERENCES product_category(id),

    CONSTRAINT chk_product_price
        CHECK (sale_price >= 0 AND cost_price >= 0),

    CONSTRAINT chk_product_shelf_life
        CHECK (shelf_life_days > 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='商品信息表';


-- =====================================================
-- 7. 生产批次表 production_batch
-- =====================================================

CREATE TABLE production_batch (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '生产批次ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '生产门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',

    batch_no VARCHAR(50) NOT NULL COMMENT '生产批次编号',

    production_date DATETIME NOT NULL COMMENT '生产时间',
    planned_quantity DECIMAL(12,3) DEFAULT NULL COMMENT '计划生产数量',
    actual_quantity DECIMAL(12,3) NOT NULL COMMENT '实际生产数量',

    unit_cost DECIMAL(10,2) NOT NULL COMMENT '单位生产成本',

    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1完成，0取消',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_store_batch_no (store_id, batch_no),

    INDEX idx_production_product (product_id),
    INDEX idx_production_date (production_date),

    CONSTRAINT fk_production_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_production_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_production_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT chk_production_quantity
        CHECK (actual_quantity >= 0),

    CONSTRAINT chk_production_cost
        CHECK (unit_cost >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='商品生产批次表';


-- =====================================================
-- 8. 库存批次表 inventory_batch
-- =====================================================

CREATE TABLE inventory_batch (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '库存批次ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',
    production_batch_id BIGINT DEFAULT NULL COMMENT '来源生产批次ID',

    batch_no VARCHAR(50) NOT NULL COMMENT '库存批次编号',

    initial_quantity DECIMAL(12,3) NOT NULL COMMENT '初始入库数量',
    remaining_quantity DECIMAL(12,3) NOT NULL COMMENT '当前剩余数量',

    unit_cost DECIMAL(10,2) NOT NULL COMMENT '单位成本',

    production_date DATETIME DEFAULT NULL COMMENT '生产时间',
    expiry_date DATETIME NOT NULL COMMENT '到期时间',

    status TINYINT NOT NULL DEFAULT 1
        COMMENT '状态：1正常，0已清空，2已过期',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_store_inventory_batch
        (store_id, batch_no),

    INDEX idx_inventory_product (product_id),
    INDEX idx_inventory_expiry (expiry_date),
    INDEX idx_inventory_store_product (store_id, product_id),

    CONSTRAINT fk_inventory_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_inventory_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_inventory_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_inventory_production_batch
        FOREIGN KEY (production_batch_id)
        REFERENCES production_batch(id),

    CONSTRAINT chk_inventory_quantity
        CHECK (
            initial_quantity >= 0
            AND remaining_quantity >= 0
            AND remaining_quantity <= initial_quantity
        ),

    CONSTRAINT chk_inventory_cost
        CHECK (unit_cost >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='商品库存批次表';


-- =====================================================
-- 9. 库存流水表 inventory_transaction
-- =====================================================

CREATE TABLE inventory_transaction (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '库存流水ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',
    inventory_batch_id BIGINT DEFAULT NULL COMMENT '库存批次ID',

    transaction_no VARCHAR(64) NOT NULL COMMENT '流水编号',

    transaction_type VARCHAR(30) NOT NULL
        COMMENT '类型：PURCHASE入库、PRODUCTION生产入库、SALE销售、WASTAGE报废、ADJUSTMENT调整',

    quantity_change DECIMAL(12,3) NOT NULL
        COMMENT '库存变化数量：正数增加，负数减少',

    quantity_before DECIMAL(12,3) NOT NULL COMMENT '变化前库存',
    quantity_after DECIMAL(12,3) NOT NULL COMMENT '变化后库存',

    unit_cost DECIMAL(10,2) DEFAULT NULL COMMENT '单位成本',

    reference_type VARCHAR(30) DEFAULT NULL COMMENT '关联业务类型',
    reference_id BIGINT DEFAULT NULL COMMENT '关联业务ID',

    operator_id BIGINT DEFAULT NULL COMMENT '操作用户ID',

    remark VARCHAR(255) DEFAULT NULL COMMENT '备注',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_transaction_no (transaction_no),

    INDEX idx_transaction_store_product
        (store_id, product_id),

    INDEX idx_transaction_batch
        (inventory_batch_id),

    INDEX idx_transaction_created_at
        (created_at),

    CONSTRAINT fk_transaction_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_transaction_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_transaction_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_transaction_inventory_batch
        FOREIGN KEY (inventory_batch_id)
        REFERENCES inventory_batch(id),

    CONSTRAINT fk_transaction_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_transaction_quantity
        CHECK (
            quantity_before >= 0
            AND quantity_after >= 0
            AND quantity_change = quantity_after - quantity_before
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='库存变动流水表';


-- =====================================================
-- 第二组建表完成
-- =====================================================

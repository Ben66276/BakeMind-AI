-- =====================================================
-- BakeMind AI
-- 第四组：智能决策与 AI 对话表
-- MySQL 8.0+
-- =====================================================

USE bake_mind_ai;


-- =====================================================
-- 16. 智能定价建议表 pricing_recommendation
-- =====================================================

CREATE TABLE pricing_recommendation (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '定价建议ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',
    inventory_batch_id BIGINT NOT NULL COMMENT '库存批次ID',

    recommendation_no VARCHAR(64) NOT NULL COMMENT '建议编号',

    original_price DECIMAL(10,2) NOT NULL
        COMMENT '商品原始售价',

    current_quantity DECIMAL(12,3) NOT NULL
        COMMENT '当前批次剩余数量',

    days_to_expiry INT NOT NULL
        COMMENT '距离到期的天数',

    recommended_price DECIMAL(10,2) NOT NULL
        COMMENT '系统推荐价格',

    expected_sales_quantity DECIMAL(12,3) DEFAULT NULL
        COMMENT '推荐方案预计销量',

    expected_revenue DECIMAL(12,2) DEFAULT NULL
        COMMENT '推荐方案预计收入',

    expected_profit DECIMAL(12,2) DEFAULT NULL
        COMMENT '推荐方案预计利润',

    decision_reason TEXT DEFAULT NULL
        COMMENT '推荐原因及分析说明',

    algorithm_version VARCHAR(30) DEFAULT NULL
        COMMENT '定价算法版本',

    status TINYINT NOT NULL DEFAULT 0
        COMMENT '状态：0待处理，1已采纳，2已拒绝，3已过期',

    selected_price DECIMAL(10,2) DEFAULT NULL
        COMMENT '用户最终选择价格',

    operator_id BIGINT DEFAULT NULL
        COMMENT '操作用户ID',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_pricing_recommendation_no
        (recommendation_no),

    INDEX idx_pricing_store_product
        (store_id, product_id),

    INDEX idx_pricing_batch
        (inventory_batch_id),

    INDEX idx_pricing_created_at
        (created_at),

    CONSTRAINT fk_pricing_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_pricing_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_pricing_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_pricing_inventory_batch
        FOREIGN KEY (inventory_batch_id)
        REFERENCES inventory_batch(id),

    CONSTRAINT fk_pricing_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_pricing_values
        CHECK (
            original_price >= 0
            AND current_quantity >= 0
            AND recommended_price >= 0
            AND (expected_sales_quantity IS NULL
                OR expected_sales_quantity >= 0)
            AND (expected_revenue IS NULL
                OR expected_revenue >= 0)
            AND (selected_price IS NULL
                OR selected_price >= 0)
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='智能定价建议表';


-- =====================================================
-- 17. 定价方案选项表 pricing_option
-- =====================================================

CREATE TABLE pricing_option (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '方案ID',

    recommendation_id BIGINT NOT NULL
        COMMENT '所属定价建议ID',

    option_name VARCHAR(50) NOT NULL
        COMMENT '方案名称',

    candidate_price DECIMAL(10,2) NOT NULL
        COMMENT '候选销售价格',

    expected_sales_quantity DECIMAL(12,3) NOT NULL
        COMMENT '预计销量',

    expected_revenue DECIMAL(12,2) NOT NULL
        COMMENT '预计销售收入',

    expected_cost DECIMAL(12,2) NOT NULL
        COMMENT '预计商品成本',

    expected_gross_profit DECIMAL(12,2) NOT NULL
        COMMENT '预计毛利',

    expected_wastage_quantity DECIMAL(12,3) NOT NULL DEFAULT 0
        COMMENT '预计剩余报废数量',

    expected_wastage_loss DECIMAL(12,2) NOT NULL DEFAULT 0
        COMMENT '预计报废损失',

    is_recommended TINYINT NOT NULL DEFAULT 0
        COMMENT '是否为系统推荐方案：1是，0否',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_recommendation_price
        (recommendation_id, candidate_price),

    INDEX idx_pricing_option_recommendation
        (recommendation_id),

    CONSTRAINT fk_pricing_option_recommendation
        FOREIGN KEY (recommendation_id)
        REFERENCES pricing_recommendation(id),

    CONSTRAINT chk_pricing_option_values
        CHECK (
            candidate_price >= 0
            AND expected_sales_quantity >= 0
            AND expected_revenue >= 0
            AND expected_cost >= 0
            AND expected_wastage_quantity >= 0
            AND expected_wastage_loss >= 0
        ),

    CONSTRAINT chk_pricing_option_recommended
        CHECK (is_recommended IN (0, 1))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='智能定价候选方案表';


-- =====================================================
-- 18. 智能补货计划表 replenishment_plan
-- =====================================================

CREATE TABLE replenishment_plan (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '补货计划ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',

    plan_no VARCHAR(64) NOT NULL COMMENT '补货计划编号',

    plan_date DATE NOT NULL COMMENT '计划日期',

    current_stock DECIMAL(12,3) NOT NULL
        COMMENT '当前库存数量',

    in_transit_stock DECIMAL(12,3) NOT NULL DEFAULT 0
        COMMENT '在途库存数量',

    predicted_demand DECIMAL(12,3) NOT NULL
        COMMENT '预测需求数量',

    safety_stock DECIMAL(12,3) NOT NULL DEFAULT 0
        COMMENT '安全库存数量',

    suggested_quantity DECIMAL(12,3) NOT NULL
        COMMENT '建议补货数量',

    suggested_purchase_cost DECIMAL(12,2) DEFAULT NULL
        COMMENT '预计补货成本',

    forecast_days INT NOT NULL DEFAULT 1
        COMMENT '预测周期天数',

    algorithm_version VARCHAR(30) DEFAULT NULL
        COMMENT '预测算法版本',

    decision_reason TEXT DEFAULT NULL
        COMMENT '补货建议原因',

    status TINYINT NOT NULL DEFAULT 0
        COMMENT '状态：0待处理，1已采纳，2已拒绝，3已完成',

    actual_quantity DECIMAL(12,3) DEFAULT NULL
        COMMENT '实际补货数量',

    operator_id BIGINT DEFAULT NULL
        COMMENT '操作用户ID',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_replenishment_plan_no
        (plan_no),

    INDEX idx_replenishment_store_date
        (store_id, plan_date),

    INDEX idx_replenishment_product
        (product_id),

    CONSTRAINT fk_replenishment_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_replenishment_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_replenishment_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_replenishment_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_replenishment_values
        CHECK (
            current_stock >= 0
            AND in_transit_stock >= 0
            AND predicted_demand >= 0
            AND safety_stock >= 0
            AND suggested_quantity >= 0
            AND forecast_days > 0
            AND (actual_quantity IS NULL
                OR actual_quantity >= 0)
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='智能补货计划表';


-- =====================================================
-- 19. 智能生产计划表 production_plan
-- =====================================================

CREATE TABLE production_plan (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '生产计划ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NOT NULL COMMENT '所属门店ID',
    product_id BIGINT NOT NULL COMMENT '商品ID',

    plan_no VARCHAR(64) NOT NULL COMMENT '生产计划编号',

    plan_date DATE NOT NULL COMMENT '计划生产日期',

    predicted_demand DECIMAL(12,3) NOT NULL
        COMMENT '预计商品需求量',

    current_stock DECIMAL(12,3) NOT NULL
        COMMENT '当前库存数量',

    target_stock DECIMAL(12,3) NOT NULL DEFAULT 0
        COMMENT '目标库存数量',

    suggested_quantity DECIMAL(12,3) NOT NULL
        COMMENT '建议生产数量',

    actual_quantity DECIMAL(12,3) DEFAULT NULL
        COMMENT '实际生产数量',

    algorithm_version VARCHAR(30) DEFAULT NULL
        COMMENT '预测算法版本',

    decision_reason TEXT DEFAULT NULL
        COMMENT '生产建议原因',

    status TINYINT NOT NULL DEFAULT 0
        COMMENT '状态：0待处理，1已采纳，2已拒绝，3已完成',

    operator_id BIGINT DEFAULT NULL
        COMMENT '操作用户ID',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uk_production_plan_no
        (plan_no),

    INDEX idx_production_plan_store_date
        (store_id, plan_date),

    INDEX idx_production_plan_product
        (product_id),

    CONSTRAINT fk_production_plan_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_production_plan_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_production_plan_product
        FOREIGN KEY (product_id)
        REFERENCES product(id),

    CONSTRAINT fk_production_plan_operator
        FOREIGN KEY (operator_id)
        REFERENCES sys_user(id),

    CONSTRAINT chk_production_plan_values
        CHECK (
            predicted_demand >= 0
            AND current_stock >= 0
            AND target_stock >= 0
            AND suggested_quantity >= 0
            AND (actual_quantity IS NULL
                OR actual_quantity >= 0)
        )

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='智能生产计划表';


-- =====================================================
-- 20. AI 会话表 ai_conversation
-- =====================================================

CREATE TABLE ai_conversation (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '会话ID',

    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    user_id BIGINT NOT NULL COMMENT '所属用户ID',
    store_id BIGINT DEFAULT NULL COMMENT '关联门店ID',

    conversation_title VARCHAR(200) DEFAULT NULL
        COMMENT '会话标题',

    conversation_type VARCHAR(30) NOT NULL DEFAULT 'GENERAL'
        COMMENT '会话类型：GENERAL普通咨询，PRICING定价，INVENTORY库存，PRODUCTION生产',

    status TINYINT NOT NULL DEFAULT 1
        COMMENT '状态：1正常，0已关闭',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_conversation_user
        (user_id, updated_at),

    INDEX idx_conversation_enterprise
        (enterprise_id),

    CONSTRAINT fk_conversation_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_conversation_user
        FOREIGN KEY (user_id)
        REFERENCES sys_user(id),

    CONSTRAINT fk_conversation_store
        FOREIGN KEY (store_id)
        REFERENCES store(id)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='AI对话会话表';


-- =====================================================
-- 21. AI 消息表 ai_message
-- =====================================================

CREATE TABLE ai_message (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '消息ID',

    conversation_id BIGINT NOT NULL COMMENT '所属会话ID',

    sequence_no INT NOT NULL COMMENT '会话内消息顺序',

    role VARCHAR(20) NOT NULL
        COMMENT '消息角色：USER用户，ASSISTANT助手，SYSTEM系统，TOOL工具',

    message_type VARCHAR(30) NOT NULL DEFAULT 'TEXT'
        COMMENT '消息类型：TEXT文本，TOOL_CALL工具调用，TOOL_RESULT工具结果',

    content LONGTEXT NOT NULL COMMENT '消息内容',

    tool_name VARCHAR(100) DEFAULT NULL
        COMMENT '调用的工具名称',

    tool_arguments JSON DEFAULT NULL
        COMMENT '工具调用参数',

    token_count INT DEFAULT NULL
        COMMENT '本条消息Token数量',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uk_conversation_sequence
        (conversation_id, sequence_no),

    INDEX idx_message_created_at
        (created_at),

    CONSTRAINT fk_message_conversation
        FOREIGN KEY (conversation_id)
        REFERENCES ai_conversation(id),

    CONSTRAINT chk_message_sequence
        CHECK (sequence_no > 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='AI对话消息表';


-- =====================================================
-- 第四组建表完成
-- =====================================================
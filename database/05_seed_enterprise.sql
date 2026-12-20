
-- =====================================================
-- BakeMind AI
-- 第一批模拟数据：企业、门店、角色
-- =====================================================

USE bake_mind_ai;


-- =====================================================
-- 1. 创建模拟企业
-- =====================================================

INSERT INTO enterprise (
    enterprise_name,
    enterprise_code,
    contact_name,
    contact_phone,
    status
)
VALUES (
    '麦香时刻烘焙',
    'BAKEMIND_DEMO_001',
    '张经理',
    '13800000001',
    1
)
ON DUPLICATE KEY UPDATE
    id = LAST_INSERT_ID(id);


-- 获取企业ID
SET @enterprise_id = (
    SELECT id
    FROM enterprise
    WHERE enterprise_code = 'BAKEMIND_DEMO_001'
);


-- =====================================================
-- 2. 创建三家门店
-- =====================================================

INSERT INTO store (
    enterprise_id,
    store_name,
    store_code,
    address,
    contact_phone,
    status
)
VALUES
(
    @enterprise_id,
    '中央广场店',
    'STORE_001',
    '模拟地址：中央广场商业区',
    '13800000002',
    1
),
(
    @enterprise_id,
    '大学城店',
    'STORE_002',
    '模拟地址：大学城商业街',
    '13800000003',
    1
),
(
    @enterprise_id,
    '社区店',
    'STORE_003',
    '模拟地址：幸福社区商业街',
    '13800000004',
    1
)
ON DUPLICATE KEY UPDATE
    id = id;


-- =====================================================
-- 3. 初始化系统角色
-- =====================================================

INSERT INTO sys_role (
    role_name,
    role_code,
    description
)
VALUES
(
    '超级管理员',
    'SUPER_ADMIN',
    '负责系统管理和企业级配置'
),
(
    '总部运营人员',
    'HQ_OPERATOR',
    '负责企业经营分析和门店管理'
),
(
    '门店经理',
    'STORE_MANAGER',
    '负责所属门店的日常经营管理'
),
(
    '门店员工',
    'STORE_STAFF',
    '负责门店日常业务操作'
)
ON DUPLICATE KEY UPDATE
    id = id;


-- =====================================================
-- 4. 检查初始化结果
-- =====================================================

SELECT
    id,
    enterprise_name,
    enterprise_code,
    status
FROM enterprise
WHERE enterprise_code = 'BAKEMIND_DEMO_001';


SELECT
    id,
    store_name,
    store_code,
    enterprise_id,
    status
FROM store
WHERE enterprise_id = @enterprise_id
ORDER BY id;


SELECT
    id,
    role_name,
    role_code,
    description
FROM sys_role
ORDER BY id;

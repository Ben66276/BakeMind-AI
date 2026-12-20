-- =====================================================
-- BakeMind AI
-- 第一组：基础组织表
-- MySQL 8.0+
-- Database: bake_mind_ai
-- =====================================================

USE bake_mind_ai;

-- =====================================================
-- 1. 企业表 enterprise
-- =====================================================

CREATE TABLE enterprise (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '企业ID',
    enterprise_name VARCHAR(100) NOT NULL COMMENT '企业名称',
    enterprise_code VARCHAR(50) NOT NULL COMMENT '企业编码',
    contact_name VARCHAR(50) COMMENT '联系人',
    contact_phone VARCHAR(30) COMMENT '联系电话',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1启用，0停用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    UNIQUE KEY uk_enterprise_code (enterprise_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='企业信息表';


-- =====================================================
-- 2. 门店表 store
-- =====================================================

CREATE TABLE store (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '门店ID',
    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_name VARCHAR(100) NOT NULL COMMENT '门店名称',
    store_code VARCHAR(50) NOT NULL COMMENT '门店编码',
    address VARCHAR(255) COMMENT '门店地址',
    contact_phone VARCHAR(30) COMMENT '联系电话',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1营业，0停用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    UNIQUE KEY uk_enterprise_store_code (enterprise_id, store_code),

    CONSTRAINT fk_store_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='门店信息表';


-- =====================================================
-- 3. 角色表 sys_role
-- =====================================================

CREATE TABLE sys_role (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '角色ID',
    role_name VARCHAR(50) NOT NULL COMMENT '角色名称',
    role_code VARCHAR(50) NOT NULL COMMENT '角色编码',
    description VARCHAR(255) COMMENT '角色描述',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',

    UNIQUE KEY uk_role_code (role_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='系统角色表';


-- =====================================================
-- 4. 用户表 sys_user
-- =====================================================

CREATE TABLE sys_user (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    enterprise_id BIGINT NOT NULL COMMENT '所属企业ID',
    store_id BIGINT NULL COMMENT '所属门店ID，总部用户可为空',
    role_id BIGINT NOT NULL COMMENT '角色ID',
    username VARCHAR(50) NOT NULL COMMENT '登录账号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希值',
    real_name VARCHAR(50) COMMENT '真实姓名',
    phone VARCHAR(30) COMMENT '联系电话',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1启用，0停用',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    UNIQUE KEY uk_enterprise_username (enterprise_id, username),
    INDEX idx_user_store (store_id),

    CONSTRAINT fk_user_enterprise
        FOREIGN KEY (enterprise_id)
        REFERENCES enterprise(id),

    CONSTRAINT fk_user_store
        FOREIGN KEY (store_id)
        REFERENCES store(id),

    CONSTRAINT fk_user_role
        FOREIGN KEY (role_id)
        REFERENCES sys_role(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
COMMENT='系统用户表';


-- =====================================================
-- 第一组建表完成
-- =====================================================
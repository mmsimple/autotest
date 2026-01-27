-- 初始化测试数据
-- 创建测试表
CREATE TABLE IF NOT EXISTS test_products (
    id INT PRIMARY KEY,
    name VARCHAR(50),
    price DECIMAL(10, 2),
    category VARCHAR(50)
);

-- 插入测试数据（使用INSERT IGNORE避免重复键错误）
INSERT IGNORE INTO test_products (id, name, price, category) VALUES
(1, '产品A', 100.00, '电子产品'),
(2, '产品B', 200.00, '家居用品'),
(3, '产品C', 300.00, '办公用品');

-- 创建用户表
CREATE TABLE IF NOT EXISTS test_users (
    user_id INT PRIMARY KEY,
    username VARCHAR(50),
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 插入用户数据（使用INSERT IGNORE避免重复键错误）
INSERT IGNORE INTO test_users (user_id, username, email) VALUES
(1, 'test_user1', 'user1@example.com'),
(2, 'test_user2', 'user2@example.com');

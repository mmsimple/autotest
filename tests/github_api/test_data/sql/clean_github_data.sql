清理GitHub测试数据

-- 清理分支表
TRUNCATE TABLE IF EXISTS github_branches;

-- 清理仓库表
TRUNCATE TABLE IF EXISTS github_repos;

-- 清理用户表
TRUNCATE TABLE IF EXISTS github_users;

-- 清理导入表
TRUNCATE TABLE IF EXISTS github_users_import;

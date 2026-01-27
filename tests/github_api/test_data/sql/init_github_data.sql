-- 初始化GitHub测试数据

-- 创建GitHub用户表
CREATE TABLE IF NOT EXISTS github_users (
    id INT PRIMARY KEY,
    login VARCHAR(100) NOT NULL,
    type VARCHAR(50),
    name VARCHAR(100),
    company VARCHAR(100),
    blog VARCHAR(200),
    location VARCHAR(100),
    email VARCHAR(100),
    bio TEXT,
    public_repos INT,
    public_gists INT,
    followers INT,
    following INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- 创建GitHub仓库表
CREATE TABLE IF NOT EXISTS github_repos (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    full_name VARCHAR(200),
    owner_login VARCHAR(100),
    description TEXT,
    html_url VARCHAR(200),
    stargazers_count INT,
    forks_count INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- 创建GitHub分支表
CREATE TABLE IF NOT EXISTS github_branches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    repo_id INT,
    repo_name VARCHAR(100),
    branch_name VARCHAR(100),
    commit_sha VARCHAR(100),
    FOREIGN KEY (repo_id) REFERENCES github_repos(id)
);

-- 创建索引以提高查询性能
-- 使用ALTER TABLE添加索引，如果索引已存在会被忽略
ALTER TABLE github_users ADD INDEX IF NOT EXISTS idx_github_users_login (login);
ALTER TABLE github_repos ADD INDEX IF NOT EXISTS idx_github_repos_name (name);
ALTER TABLE github_repos ADD INDEX IF NOT EXISTS idx_github_repos_owner (owner_login);

-- 插入初始测试数据
INSERT IGNORE INTO github_users (id, login, type) VALUES
(583231, 'octocat', 'User'),
(1, 'mojombo', 'User');

-- 插入初始仓库数据
INSERT IGNORE INTO github_repos (id, name, full_name, owner_login) VALUES
(1296269, 'Hello-World', 'octocat/Hello-World', 'octocat'),
(11730377, 'git-consortium', 'octocat/git-consortium', 'octocat');

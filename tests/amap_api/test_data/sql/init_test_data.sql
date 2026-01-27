-- 初始化高德地图测试数据

-- 创建高德地图地理编码表
CREATE TABLE IF NOT EXISTS amap_geocode (
    id INT AUTO_INCREMENT PRIMARY KEY,
    address VARCHAR(200) NOT NULL,
    location VARCHAR(100),
    formatted_address VARCHAR(200),
    province VARCHAR(100),
    city VARCHAR(100),
    district VARCHAR(100),
    township VARCHAR(100),
    neighborhood VARCHAR(100),
    building VARCHAR(100),
    adcode VARCHAR(20),
    street VARCHAR(100),
    number VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建高德地图天气表
CREATE TABLE IF NOT EXISTS amap_weather (
    id INT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    citycode VARCHAR(20),
    weather VARCHAR(100),
    temperature VARCHAR(20),
    winddirection VARCHAR(50),
    windpower VARCHAR(50),
    humidity VARCHAR(20),
    reporttime VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建高德地图IP定位表
CREATE TABLE IF NOT EXISTS amap_ip_location (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ip VARCHAR(50) NOT NULL,
    province VARCHAR(100),
    city VARCHAR(100),
    adcode VARCHAR(20),
    rectangle VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


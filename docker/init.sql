-- Создание базовых таблиц
CREATE TABLE programs (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50),
    name VARCHAR(255)
);

CREATE TABLE disciplines (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255)
);

CREATE TABLE skill (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) UNIQUE -- UNIQUE, чтобы навыки не дублировались
);

CREATE TABLE vacancy (
    id SERIAL PRIMARY KEY,
    external_id VARCHAR(100) UNIQUE, -- ID с hh.ru, чтобы не парсить дважды
    title VARCHAR(255),
    salary_from INT,
    salary_to INT,
    currency VARCHAR(50),
    experience VARCHAR(100),
    url TEXT,
    parsed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание связующих таблиц (с FOREIGN KEY)
CREATE TABLE program_discipline (
    program_id INT REFERENCES programs(id) ON DELETE CASCADE,
    discipline_id INT REFERENCES disciplines(id) ON DELETE CASCADE,
    PRIMARY KEY (program_id, discipline_id)
);

CREATE TABLE vacancy_skill (
    vacancy_id INT REFERENCES vacancy(id) ON DELETE CASCADE,
    skill_id INT REFERENCES skill(id) ON DELETE CASCADE,
    PRIMARY KEY (vacancy_id, skill_id)
);

CREATE TABLE mapping (
    discipline_id INT REFERENCES disciplines(id) ON DELETE CASCADE,
    skill_id INT REFERENCES skill(id) ON DELETE CASCADE,
    PRIMARY KEY (discipline_id, skill_id)
);
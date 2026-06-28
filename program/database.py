import os
import psycopg2
from dotenv import load_dotenv

load_dotenv("././.env")

def get_connection():
    try:
        return psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )
    except Exception as e:
        print(f"Ошибка подключения к БД: {e}")
        return None

def save_vacancy_to_db(conn, details):
    """Сохраняет вакансию и ее навыки в БД"""
    cursor = conn.cursor()

    ext_id = details.get("id")
    title = details.get("name")
    url = details.get("alternate_url")
    experience = details.get("experience", {}).get("name")
    
    salary_from = None
    salary_to = None
    currency = None
    if details.get("salary"):
        salary_from = details["salary"].get("from")
        salary_to = details["salary"].get("to")
        currency = details["salary"].get("currency")
        
    skills = [s["name"] for s in details.get("key_skills",[])]

    try:
        cursor.execute("""
            INSERT INTO vacancy (external_id, title, salary_from, salary_to, currency, experience, url)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (external_id) DO NOTHING
            RETURNING id;
        """, (ext_id, title, salary_from, salary_to, currency, experience, url))
        
        result = cursor.fetchone()
        
        if result:
            db_vacancy_id = result[0]
            
            for skill_name in skills:
                cursor.execute("""
                    INSERT INTO skill (name) VALUES (%s)
                    ON CONFLICT (name) DO UPDATE SET name=EXCLUDED.name
                    RETURNING id;
                """, (skill_name,))
                db_skill_id = cursor.fetchone()[0]

                cursor.execute("""
                    INSERT INTO vacancy_skill (vacancy_id, skill_id)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING;
                """, (db_vacancy_id, db_skill_id))
                
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при сохранении вакансии: {e}")
    finally:
        cursor.close()

def get_programs():
    """Получает все образовательные программы вместе с ID"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:

        cur.execute("SELECT id, code, name FROM programs ORDER BY id DESC;")
        res = cur.fetchall()
    conn.close()
    return res

def update_program(program_id, code, name):
    """Обновляет данные программы по ID"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("""
            UPDATE programs 
            SET code = %s, name = %s 
            WHERE id = %s;
        """, (code, name, program_id))
    conn.commit()
    conn.close()
    return True

def delete_program(program_id):
    """Удаляет программу по ID"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("DELETE FROM programs WHERE id = %s;", (program_id,))
    conn.commit()
    conn.close()
    return True

def add_program(code, name):
    """Добавляет новую программу"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("INSERT INTO programs (code, name) VALUES (%s, %s)", (code, name))
    conn.commit()
    conn.close()
    return True

def get_disciplines():
    """Получает все дисциплины вместе с ID"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM disciplines ORDER BY id DESC;")
        res = cur.fetchall()
    conn.close()
    return res

def update_discipline(disc_id, name):
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("UPDATE disciplines SET name = %s WHERE id = %s;", (name, disc_id))
    conn.commit()
    conn.close()
    return True

def delete_discipline(disc_id):
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("DELETE FROM disciplines WHERE id = %s;", (disc_id,))
    conn.commit()
    conn.close()
    return True

def add_discipline(name):
    """Добавляет новую дисциплину"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("INSERT INTO disciplines (name) VALUES (%s)", (name,))
    conn.commit()
    conn.close()
    return True

def get_disciplines_for_program(program_id):
    """Возвращает названия дисциплин, включенных в программу"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:
        cur.execute("""
            SELECT d.name
            FROM program_discipline pd
            JOIN disciplines d ON pd.discipline_id = d.id
            WHERE pd.program_id = %s
            ORDER BY d.name;
        """, (program_id,))
        res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res

def save_program_disciplines(program_id, discipline_ids):
    """Обновляет состав дисциплин для выбранной программы"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("DELETE FROM program_discipline WHERE program_id = %s;", (program_id,))
        for disc_id in discipline_ids:
            cur.execute("""
                INSERT INTO program_discipline (program_id, discipline_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING;
            """, (program_id, disc_id))
    conn.commit()
    conn.close()
    return True

def get_all_program_disciplines():
    """Получает сводную таблицу: программа -> дисциплины"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:
        cur.execute("""
            SELECT
                p.code,
                p.name,
                COALESCE(string_agg(d.name, ', ' ORDER BY d.name), '') as disciplines
            FROM programs p
            LEFT JOIN program_discipline pd ON pd.program_id = p.id
            LEFT JOIN disciplines d ON d.id = pd.discipline_id
            GROUP BY p.id, p.code, p.name
            ORDER BY p.code, p.name;
        """)
        res = cur.fetchall()
    conn.close()
    return res

def get_skills():
    """Получает все навыки вместе с ID"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:
        cur.execute("SELECT id, name FROM skill ORDER BY id DESC;")
        res = cur.fetchall()
    conn.close()
    return res

def update_skill(skill_id, name):
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("UPDATE skill SET name = %s WHERE id = %s;", (name, skill_id))
    conn.commit()
    conn.close()
    return True

def delete_skill(skill_id):
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("DELETE FROM skill WHERE id = %s;", (skill_id,))
    conn.commit()
    conn.close()
    return True

def add_skill(name):
    """Добавляет новый навык (с защитой от дублей)"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO skill (name) VALUES (%s)
            ON CONFLICT (name) DO NOTHING;
        """, (name,))
    conn.commit()
    conn.close()
    return True

def add_skills_bulk(skill_names):
    """Добавляет список навыков и возвращает статистику сохранения"""
    cleaned_skills = []
    seen = set()

    for skill_name in skill_names:
        normalized_name = skill_name.strip()
        if not normalized_name:
            continue

        dedupe_key = normalized_name.lower()
        if dedupe_key in seen:
            continue

        seen.add(dedupe_key)
        cleaned_skills.append(normalized_name)

    if not cleaned_skills:
        return {"found": 0, "added": 0}

    conn = get_connection()
    if not conn:
        return {"found": len(cleaned_skills), "added": 0}

    added_count = 0
    with conn.cursor() as cur:
        cur.execute("SELECT LOWER(name) FROM skill;")
        existing_skill_names = {row[0] for row in cur.fetchall()}

        for skill_name in cleaned_skills:
            if skill_name.lower() in existing_skill_names:
                continue

            cur.execute("""
                INSERT INTO skill (name) VALUES (%s)
                ON CONFLICT (name) DO NOTHING
                RETURNING id;
            """, (skill_name,))
            if cur.fetchone():
                added_count += 1
                existing_skill_names.add(skill_name.lower())

    conn.commit()
    conn.close()
    return {"found": len(cleaned_skills), "added": added_count}

def get_all_mappings():
    """Получает красивый список: Дисциплина -> [Навык 1, Навык 2]"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:

        cur.execute("""
            SELECT d.name, string_agg(s.name, ', ') as skills
            FROM mapping m
            JOIN disciplines d ON m.discipline_id = d.id
            JOIN skill s ON m.skill_id = s.id
            GROUP BY d.name
            ORDER BY d.name;
        """)
        res = cur.fetchall()
    conn.close()
    return res

def get_skills_for_discipline(disc_id):
    """Возвращает список названий навыков, уже привязанных к конкретной дисциплине"""
    conn = get_connection()
    if not conn: return[]
    with conn.cursor() as cur:
        cur.execute("""
            SELECT s.name 
            FROM mapping m
            JOIN skill s ON m.skill_id = s.id
            WHERE m.discipline_id = %s;
        """, (disc_id,))
        res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res

def save_mapping(disc_id, skill_ids):
    """Обновляет маппинг: удаляет старые связи и пишет новые"""
    conn = get_connection()
    if not conn: return False
    with conn.cursor() as cur:
        cur.execute("DELETE FROM mapping WHERE discipline_id = %s;", (disc_id,))
        for s_id in skill_ids:
            cur.execute("INSERT INTO mapping (discipline_id, skill_id) VALUES (%s, %s);", (disc_id, s_id))
    conn.commit()
    conn.close()
    return True

def get_program_skills(program_id):
    """Получает итоговый профиль выпускника (все навыки по всем дисциплинам программы)"""
    conn = get_connection()
    if not conn: return []
    with conn.cursor() as cur:
        cur.execute("""
            SELECT DISTINCT s.name 
            FROM program_discipline pd
            JOIN mapping m ON pd.discipline_id = m.discipline_id
            JOIN skill s ON m.skill_id = s.id
            WHERE pd.program_id = %s;
        """, (program_id,))
        res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res

def get_vacancies_for_analytics(date_from, date_to):
    """Выгружает вакансии и их навыки за период, формируя словарь для аналитики"""
    conn = get_connection()
    if not conn: return {}
    
    vacancies_grouped = {}
    with conn.cursor() as cur:
        cur.execute("""
            SELECT v.title, v.salary_from, v.salary_to, array_remove(array_agg(s.name), NULL) as skills
            FROM vacancy v
            LEFT JOIN vacancy_skill vs ON v.id = vs.vacancy_id
            LEFT JOIN skill s ON vs.skill_id = s.id
            WHERE v.parsed_at::date >= %s AND v.parsed_at::date <= %s
            GROUP BY v.id;
        """, (date_from, date_to))
        
        for row in cur.fetchall():
            title, sal_from, sal_to, skills = row[0], row[1], row[2], row[3]
            salary = None
            if sal_from and sal_to: salary = (sal_from + sal_to) / 2
            elif sal_from: salary = sal_from
            elif sal_to: salary = sal_to
                
            if title not in vacancies_grouped:
                vacancies_grouped[title] = []
                
            vacancies_grouped[title].append({
                "salary": salary,
                "skills": skills if skills else []
            })
            
    conn.close()
    return vacancies_grouped

def get_iddisciplines_for_program(program_id):
    """Получает ID дисциплин, привязанных к программе"""
    conn = get_connection()
    if not conn: return []
    with conn.cursor() as cur:
        cur.execute("SELECT discipline_id FROM program_discipline WHERE program_id = %s;", (program_id,))
        res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res
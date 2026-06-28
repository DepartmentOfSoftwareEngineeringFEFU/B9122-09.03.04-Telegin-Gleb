import streamlit as st
import pandas as pd
import time
import datetime
import io

from database import (
    get_programs, add_program, delete_program, update_program,
    get_disciplines, add_discipline, delete_discipline, update_discipline,
    get_skills, add_skill, add_skills_bulk, delete_skill, update_skill,
    get_all_mappings, get_skills_for_discipline, save_mapping,
    get_disciplines_for_program, save_program_disciplines, get_all_program_disciplines,
    get_program_skills, get_vacancies_for_analytics, get_connection, save_vacancy_to_db
)
from parser import HHParser, calculate_analytics, render_html_report

st.set_page_config(page_title="Анализ вакансий", page_icon="📊", layout="wide")

st.sidebar.title("Анализ IT-вакансий")
menu = st.sidebar.radio("Навигация",["Справочники", "Аналитика и сбор"])

it_roles_list = [
    "Программист, разработчик", "DevOps-инженер", "Тестировщик", 
    "Руководитель группы разработки", "Технический писатель", "Гейм-дизайнер",
    "BI-аналитик, аналитик данных", "Дата-сайентист", "Системный аналитик", 
    "Бизнес-аналитик", "Продуктовый аналитик", "Маркетолог-аналитик", "Аналитик",
    "Системный администратор", "Системный инженер", "Сетевой инженер", 
    "Специалист технической поддержки", "Специалист по информационной безопасности",
    "Менеджер продукта", "Руководитель проектов", "Директор по информационным технологиям (CIO)", 
    "Технический директор (CTO)", "Руководитель отдела аналитики", "Методолог",
    "Дизайнер, художник", "Арт-директор, креативный директор", "SMM-менеджер, контент-менеджер",
    "Инженер слаботочных систем/Инженер связи", "Инженер-электроник, инженер-электронщик",
    "Оператор ПК, оператор базы данных"
]

it_roles_dict = {
    "Все IT-профессии": None,
    "BI-аналитик, аналитик данных": 156,
    "DevOps-инженер": 160,
    "SMM-менеджер, контент-менеджер": 3,
    "Аналитик": 10,
    "Арт-директор, креативный директор": 12,
    "Бизнес-аналитик": 150,
    "Гейм-дизайнер": 25,
    "Дата-сайентист": 165,
    "Дизайнер, художник": 34,
    "Директор по информационным технологиям (CIO)": 36,
    "Инженер слаботочных систем/Инженер связи": 178,
    "Инженер-электроник, инженер-электронщик": 169,
    "Маркетолог-аналитик": 163,
    "Менеджер продукта": 73,
    "Методолог": 155,
    "Оператор ПК, оператор базы данных": 84,
    "Программист, разработчик": 96,
    "Продуктовый аналитик": 164,
    "Руководитель группы разработки": 104,
    "Руководитель отдела аналитики": 157,
    "Руководитель проектов": 107,
    "Сетевой инженер": 112,
    "Системный администратор": 113,
    "Системный аналитик": 148,
    "Системный инженер": 114,
    "Специалист по информационной безопасности": 116,
    "Специалист технической поддержки": 121,
    "Тестировщик": 124,
    "Технический директор (CTO)": 125,
    "Технический писатель": 126
}

def generate_excel(report_data):

    df_export = pd.DataFrame(report_data)
    df_export['core_skills'] = df_export['core_skills'].apply(lambda x: ", ".join(x))
    df_export['missing_skills'] = df_export['missing_skills'].apply(lambda x: ", ".join(x))
    
    df_export = df_export.rename(columns={
        'group': 'Группа вакансий',
        'count': 'Найдено вакансий',
        'avg_salary': 'Средняя ЗП (руб)',
        'core_skills': 'Ядро навыков',
        'missing_skills': 'Дефицит навыков',
        'match_pct': 'Совпадение (%)'
    })
    
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_export.to_excel(writer, index=False, sheet_name='Аналитика рынка')
        worksheet = writer.sheets['Аналитика рынка']
        
        for col in worksheet.columns:
            max_length = 0
            column_letter = col[0].column_letter
            
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except: pass
            worksheet.column_dimensions[column_letter].width = max_length + 2

    return output.getvalue()

if menu == "Справочники":
    st.header("Управление справочниками")
    st.write("Настройка направлений подготовки, дисциплин, навыков и правил перевода.")
    
    tab_prog, tab_prog_disc, tab_disc, tab_skill, tab_map = st.tabs([
        "Программы", 
        "Дисциплины программы",
        "Дисциплины", 
        "Навыки", 
        "Транслятор"
    ])
    
    with tab_prog:
        st.subheader("Образовательные программы")
        
        with st.form("add_prog_form"):
            col1, col2 = st.columns([1, 3])
            with col1:
                new_code = st.text_input("Шифр (напр. 09.03.04)")
            with col2:
                new_name = st.text_input("Название направления")
            
            if st.form_submit_button("Добавить программу"):
                if new_code and new_name:
                    add_program(new_code, new_name)
                    st.success("Программа успешно добавлена!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.warning("Заполните оба поля!")

        programs_data = get_programs()
        
        if programs_data:
            with st.expander("Редактировать / Удалить программу"):
                prog_dict = {f"{row[1]} {row[2]}": {"id": row[0], "code": row[1], "name": row[2]} for row in programs_data}
                
                selected_prog = st.selectbox("Выберите программу для изменения:", list(prog_dict.keys()))
                
                if selected_prog:
                    curr_data = prog_dict[selected_prog]

                    col_edit1, col_edit2 = st.columns([1, 3])
                    with col_edit1:
                        edit_code = st.text_input("Шифр", value=curr_data["code"])
                    with col_edit2:
                        edit_name = st.text_input("Название", value=curr_data["name"])

                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        if st.button("Сохранить изменения", type="primary", use_container_width=True):
                            update_program(curr_data["id"], edit_code, edit_name)
                            st.success("Изменения сохранены!")
                            time.sleep(0.5)
                            st.rerun()
                    with col_btn2:
                        if st.button("Удалить программу", use_container_width=True):
                            delete_program(curr_data["id"])
                            st.success("Программа удалена!")
                            time.sleep(0.5)
                            st.rerun()

            df_prog = pd.DataFrame(programs_data, columns=["ID", "Шифр", "Направление подготовки"])
            st.dataframe(df_prog[["Шифр", "Направление подготовки"]], width='stretch', hide_index=True)
        else:
            st.info("В базе пока нет образовательных программ.")

    with tab_prog_disc:
        st.subheader("Дисциплины образовательной программы")
        st.info("Выберите программу обучения и отметьте дисциплины, которые входят в ее учебный план.")

        programs_data = get_programs()
        disc_data = get_disciplines()

        if not programs_data or not disc_data:
            st.warning("Для настройки состава программы необходимо добавить хотя бы одну программу и одну дисциплину в справочники")
        else:
            program_dict = {f"{row[1]} {row[2]}": row[0] for row in programs_data}
            disc_dict = {row[1]: row[0] for row in disc_data}

            selected_program_name = st.selectbox(
                "1. Выберите образовательную программу:",
                list(program_dict.keys()),
                key="program_disc_program_select"
            )
            program_id = program_dict[selected_program_name]

            current_disciplines = get_disciplines_for_program(program_id)

            selected_disc_names = st.multiselect(
                "2. Выберите дисциплины, входящие в программу:",
                options=list(disc_dict.keys()),
                default=current_disciplines,
                placeholder="Начните вводить название дисциплины или выберите из списка...",
                key="program_disc_disciplines_multiselect"
            )

            if st.button("Сохранить состав программы", type="primary", use_container_width=True, key="save_program_disciplines"):
                selected_disc_ids = [disc_dict[name] for name in selected_disc_names]
                save_program_disciplines(program_id, selected_disc_ids)
                st.success(f"Состав дисциплин для программы '{selected_program_name}' сохранен!")
                time.sleep(0.5)
                st.rerun()

        st.write("---")
        st.write("#### Дисциплины по программам")
        program_disciplines_data = get_all_program_disciplines()

        if program_disciplines_data:
            df_program_disciplines = pd.DataFrame(
                program_disciplines_data,
                columns=["Шифр", "Программа", "Дисциплины"]
            )
            st.dataframe(df_program_disciplines, width="stretch", hide_index=True)
        else:
            st.info("Связи программ с дисциплинами пока не настроены.")

    with tab_disc:
        st.subheader("Справочник дисциплин")

        with st.form("add_disc_form"):
            new_disc = st.text_input("Название новой дисциплины")
            if st.form_submit_button("Добавить дисциплину"):
                if new_disc:
                    add_discipline(new_disc)
                    st.success("Дисциплина добавлена!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.warning("Введите название!")

        disc_data = get_disciplines()
        
        if disc_data:

            with st.expander("Редактировать / Удалить дисциплину"):
                disc_dict = {row[1]: {"id": row[0], "name": row[1]} for row in disc_data}
                
                selected_disc = st.selectbox("Выберите дисциплину для изменения:", list(disc_dict.keys()))
                
                if selected_disc:
                    curr_data = disc_dict[selected_disc]
                    
                    edit_disc_name = st.text_input("Название дисциплины", value=curr_data["name"])
                    
                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        if st.button("Сохранить изменения", key="save_disc", type="primary", use_container_width=True):
                            update_discipline(curr_data["id"], edit_disc_name)
                            st.success("Изменения сохранены!")
                            time.sleep(0.5)
                            st.rerun()
                    with col_btn2:
                        if st.button("Удалить дисциплину", key="del_disc", use_container_width=True):
                            delete_discipline(curr_data["id"])
                            st.success("Дисциплина удалена!")
                            time.sleep(0.5)
                            st.rerun()

            df_disc = pd.DataFrame(disc_data, columns=["ID", "Академическая дисциплина"])
            st.dataframe(df_disc[["Академическая дисциплина"]], width='stretch', hide_index=True)
        else:
            st.info("Справочник дисциплин пуст.")
                
    with tab_skill:
        st.subheader("Справочник навыков")
        col_manual, col_auto = st.columns(2)

        with col_manual:
            st.info("Ручное добавление навыка")
            with st.form("add_skill_form"):
                new_skill = st.text_input("Название нового навыка")
                if st.form_submit_button("Добавить вручную"):
                    if new_skill:
                        add_skill(new_skill)
                        st.success("Навык сохранен!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.warning("Введите название!")

                    
        with col_auto:
            st.info("Автоматическое добавление")
            with st.form("auto_skill_form"):
                keyword_skills = st.text_input("Ключевое слово (например, 'Java')", value="Программист")
                if st.form_submit_button("Собрать популярные навыки", type="primary"):
                    if not keyword_skills.strip():
                        st.warning("Введите ключевое слово для поиска вакансий.")
                    else:
                        parser = HHParser()
                        collected_skills = []
                        processed_count = 0

                        with st.spinner("Собираем 50 вакансий с hh.ru и извлекаем навыки..."):
                            vacancies = parser.get_vacancies(keyword_skills.strip(), limit=50)

                            progress = st.progress(0)
                            total_vacancies = len(vacancies)

                            for index, vacancy in enumerate(vacancies, start=1):
                                details = parser.get_vacancy_details(vacancy["id"])
                                if details:
                                    processed_count += 1
                                    collected_skills.extend([
                                        skill["name"]
                                        for skill in details.get("key_skills", [])
                                        if skill.get("name")
                                    ])

                                if total_vacancies:
                                    progress.progress(index / total_vacancies)
                                time.sleep(0.2)

                            save_stats = add_skills_bulk(collected_skills)

                        if not vacancies:
                            error_details = f" Детали: {parser.last_error}" if parser.last_error else ""
                            st.warning(f"По этому запросу вакансии не найдены или hh.ru не ответил.{error_details}")
                        elif save_stats["found"] == 0:
                            st.info(f"Обработано вакансий: {processed_count}. В них не указаны ключевые навыки.")
                        else:
                            st.success(
                                f"Готово: обработано вакансий: {processed_count}; "
                                f"уникальных навыков найдено: {save_stats['found']}; "
                                f"новых добавлено: {save_stats['added']}."
                            )
                            time.sleep(0.5)
                            st.rerun()

        st.write("---")

        skill_data = get_skills()
        
        if skill_data:

            with st.expander("Редактировать / Удалить навык"):
                skill_dict = {row[1]: {"id": row[0], "name": row[1]} for row in skill_data}
                
                selected_skill = st.selectbox("Выберите навык для изменения:", list(skill_dict.keys()))
                
                if selected_skill:
                    curr_data = skill_dict[selected_skill]
                    
                    edit_skill_name = st.text_input("Название навыка", value=curr_data["name"])
                    
                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        if st.button("Сохранить изменения", key="save_skill", type="primary", use_container_width=True):
                            update_skill(curr_data["id"], edit_skill_name)
                            st.success("Изменения сохранены!")
                            time.sleep(0.5)
                            st.rerun()
                    with col_btn2:
                        if st.button("Удалить навык", key="del_skill", use_container_width=True):
                            delete_skill(curr_data["id"])
                            st.success("Навык удален!")
                            time.sleep(0.5)
                            st.rerun()

            df_skill = pd.DataFrame(skill_data, columns=["ID", "Наименование навыка"])
            st.dataframe(df_skill[["Наименование навыка"]], width='stretch', hide_index=True)
        else:
            st.info("Навыков в базе пока нет.")

    with tab_map:
        st.subheader("Транслятор")

        disc_data = get_disciplines()
        skill_data = get_skills()
        
        if not disc_data or not skill_data:
            st.warning("Для настройки транслятора необходимо добавить хотя бы одну дисциплину и один навык в справочниках")
        else:
            disc_dict = {row[1]: row[0] for row in disc_data}
            skill_dict = {row[1]: row[0] for row in skill_data}
            
            selected_disc_name = st.selectbox("1. Выберите академическую дисциплину:", list(disc_dict.keys()))
            disc_id = disc_dict[selected_disc_name]

            current_skills = get_skills_for_discipline(disc_id)

            selected_skills_names = st.multiselect(
                "2. Выберите навыки, которые дает эта дисциплина:", 
                options=list(skill_dict.keys()), 
                default=current_skills,
                placeholder="Начните вводить навык или выберите из списка..."
            )
            
            if st.button("Сохранить правило", type="primary", use_container_width=True):

                selected_skill_ids = [skill_dict[name] for name in selected_skills_names]
                save_mapping(disc_id, selected_skill_ids)
                st.success(f"Навыки успешно привязаны к дисциплине '{selected_disc_name}'!")
                time.sleep(0.5)
                st.rerun()

        st.write("---")
        st.write("#### Действующие правила перевода")
        mappings_data = get_all_mappings()
        
        if mappings_data:
            df_map = pd.DataFrame(mappings_data, columns=["Академическая дисциплина", "Связанные рыночные навыки"])
            
            df_map.set_index("Академическая дисциплина", inplace=True)
            
            st.table(df_map)
        else:
            st.info("Правил маппинга пока нет.")

elif menu == "Аналитика и сбор":
    if "report_data" not in st.session_state:
        st.session_state.report_data = None
        st.session_state.student_profile = None

    col1, col2 = st.columns([4, 1])
    with col1:
        st.header("Аналитика и сбор вакансий")
        st.write("Настройте параметры запроса к API для формирования отчета.")
    
    with col2:
        export_btn_placeholder = st.empty()

    programs_data = get_programs()
    prog_dict = {f"{row[1]} {row[2]}": row[0] for row in programs_data} if programs_data else {}

    with st.container():
        st.subheader("Параметры анализа")
        with st.form("analytics_form"):
            if not prog_dict:
                st.error("Сначала добавьте программы в Справочниках!")
                program = None
            else:
                program = st.selectbox("Выберите направление подготовки (поиск по вводу):", list(prog_dict.keys()))
            
            col_role, col_period = st.columns(2)
            with col_role:
                role = st.selectbox("IT-роль (Каталог API):", it_roles_dict.keys())
            with col_period:
                today = datetime.date.today()
                month_ago = today - datetime.timedelta(days=30)
                period = st.date_input("Период публикации вакансий:", value=(month_ago, today), max_value=today, format="DD.MM.YYYY")
            
            submitted = st.form_submit_button("Обновить данные и пересчитать", type="primary")

    if submitted and program:
        if len(period) == 2:
            date_from, date_to = period
            program_id = prog_dict[program]
            
            with st.spinner(f'Сбор и анализ вакансий за период с {date_from.strftime("%d.%m.%Y")} по {date_to.strftime("%d.%m.%Y")}...'):

                parser = HHParser()
                conn = get_connection()
                role_keywords = it_roles_dict
                keyword = role_keywords.get(role, "IT")
                
                new_vacancies = parser.get_vacancies(keyword, date_from=date_from, date_to=date_to, limit=50, role_id=it_roles_dict[role])
                if new_vacancies and conn:
                    for vac in new_vacancies:
                        details = parser.get_vacancy_details(vac['id'])
                        if details:
                            save_vacancy_to_db(conn, details)
                        time.sleep(0.2)
                    conn.close()

                student_profile = get_program_skills(program_id)
                db_vacancies = get_vacancies_for_analytics(date_from, date_to)
                
                if student_profile and db_vacancies:
                    st.session_state.report_data = calculate_analytics(db_vacancies, student_profile)
                    st.session_state.student_profile = student_profile
                else:
                    st.session_state.report_data = None
                    st.warning("Нет данных для анализа (пустой профиль студента или нет вакансий).")
        else:
            st.error("Пожалуйста, выберите начальную и конечную дату в календаре!")

    if st.session_state.report_data:
        excel_data = generate_excel(st.session_state.report_data)
        
        export_btn_placeholder.download_button(
            label="⬇ Скачать отчет (.xlsx)",
            data=excel_data,
            file_name=f"Analytics_{datetime.date.today()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            width="stretch"
        )

        st.success("Данные успешно собраны и проанализированы!")
        st.subheader("Сформированный отчет по рынку труда")
        st.write(f"**Анализируемый профиль выпускника:** {', '.join(st.session_state.student_profile)}")
        
        html_report = render_html_report(st.session_state.report_data)
        st.markdown(html_report, unsafe_allow_html=True)
    else:
        export_btn_placeholder.button("⬇ Экспорт отчета (.xlsx)", disabled=True, width="stretch")

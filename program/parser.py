import requests
import time
from dotenv import load_dotenv, set_key
import os
from pathlib import Path

load_dotenv("././.env")
env_file = Path('././.env')

class HHParser:

    def __init__(self):

        self.base_url = "https://api.hh.ru/vacancies"
        app_name = f"VacancyAnalyzer/1.0 ({os.getenv("EMAIL")})"
        self.headers = {
            "User-Agent": app_name,
            "Accept": "application/json",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Connection": "keep-alive",
            "Authorization": "Bearer " + os.getenv("HH_ACCESS_TOKEN")
        }
        self.last_error = None
        self.last_response_text = None

    def _save_error_response(self, response):
        self.last_response_text = response.text
        self.last_error = (
            f"Ошибка API hh.ru: {response.status_code}\n"
            f"URL: {response.url}\n"
            f"Ответ:\n{response.text}"
        )
        print(self.last_error)

    def get_vacancies(self, keyword, date_from=None, date_to=None, role_id=None, limit=100):

        vacancies_data =[]
        per_page = 50
        pages = limit // per_page + (1 if limit % per_page > 0 else 0)

        for page in range(pages):
            params = {
                "text": keyword,
                "per_page": per_page,
                "page": page,
                "area": 113,
                "search_field": "name",
            }

            if date_from: params["date_from"] = date_from.strftime("%Y-%m-%d")
            if date_to: params["date_to"] = date_to.strftime("%Y-%m-%d")
            if role_id: params["professional_role"] = role_id

            try:
                response = requests.get(self.base_url, params=params, headers=self.headers, timeout=15)
            except requests.RequestException as e:
                self.last_error = f"Ошибка подключения к hh.ru: {e}"
                self.last_response_text = None
                print(self.last_error)
                break
            
            if response.status_code == 200:
                data = response.json()
                items = data.get("items", [])
                vacancies_data.extend(items)
                
                if data.get("pages", 0) <= page + 1:
                    break
                time.sleep(0.5)
            else:
                self._save_error_response(response=response)
                print("Не получилось сделать запрос на все вакансии")
                self._save_error_response
                return None

        return vacancies_data[:limit]

    def get_vacancy_details(self, vacancy_id):

        url = f"{self.base_url}/{vacancy_id}"
        try:
            response = requests.get(url, headers=self.headers, timeout=15)
        except requests.RequestException as e:
            self.last_error = f"Ошибка подключения к hh.ru: {e}"
            self.last_response_text = None
            print(self.last_error)
            return None
        
        if response.status_code == 200:
            return response.json()
        else:
            print("Не получилось сделать запрос на все вакансии")
        return None
    
def calculate_analytics(vacancies_grouped, student_skills):

    report_data = []
    
    for group_name, vac_list in vacancies_grouped.items():
        total_vacs = len(vac_list)
        if total_vacs == 0: continue
            
        skill_counter = {}
        salaries = []
        
        for vac in vac_list:
            if vac.get('salary'):
                salaries.append(vac['salary'])
            for skill in vac.get('skills', []):
                skill_counter[skill] = skill_counter.get(skill, 0) + 1
                
        core_skills = []
        for skill, count in skill_counter.items():
            if (count / total_vacs) >= 0.8:
                core_skills.append(skill)
                
        if not core_skills:
            continue 
            
        missing_skills = [s for s in core_skills if s not in student_skills]
        covered_skills = [s for s in core_skills if s in student_skills]
        
        match_pct = int((len(covered_skills) / len(core_skills)) * 100)
        avg_salary = int(sum(salaries) / len(salaries)) if salaries else 0
        
        report_data.append({
            "group": group_name,
            "count": total_vacs,
            "avg_salary": avg_salary,
            "core_skills": core_skills,
            "missing_skills": missing_skills,
            "match_pct": match_pct
        })
        
    return sorted(report_data, key=lambda x: x['match_pct'], reverse=True)

def render_html_report(report_data):
    """Генерирует HTML-код без отступов слева, чтобы избежать превращения в блок кода в Markdown"""
    html = "<style>"
    html += ".report-table { width: 100%; border-collapse: collapse; margin-top: 15px; background: white; font-family: sans-serif; }"
    html += ".report-table th, .report-table td { padding: 14px; text-align: left; border-bottom: 1px solid #eee; vertical-align: top; }"
    html += ".report-table th { background-color: #f8f9fa; font-weight: 600; color: #2c3e50; font-size: 0.9rem; }"
    html += ".sub-text { font-size: 0.85rem; color: #7f8c8d; margin-top: 4px; display: block; }"
    html += ".skills-container { display: flex; flex-direction: column; gap: 6px; }"
    html += ".skills-container.two-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }"
    html += ".skill-tag { background-color: #e0e6ed; padding: 5px 8px; border-radius: 4px; font-size: 0.85rem; color: #2c3e50; display: inline-block; margin-right: 4px; }"
    html += ".skill-tag.missing { background-color: #fadbd8; color: #c0392b; border: 1px solid #f5b7b1; }"
    html += ".pct-badge { padding: 6px 12px; border-radius: 20px; font-weight: bold; text-align: center; display: inline-block; min-width: 65px; font-size: 0.9rem;}"
    html += ".pct-high { background-color: #d4efdf; color: #1e8449; border: 1px solid #a9dfbf; }"
    html += ".pct-medium { background-color: #fcf3cf; color: #b7950b; border: 1px solid #f9e79f; }"
    html += ".pct-low { background-color: #fadbd8; color: #c0392b; border: 1px solid #f5b7b1; }"
    html += "</style>"

    html += "<table class='report-table'>"
    html += "<thead><tr>"
    html += "<th>Группа вакансий</th>"
    html += "<th>Статистика группы</th>"
    html += "<th>Ядро навыков (>=80%)</th>"
    html += "<th>Дефицит навыков</th>"
    html += "<th style='text-align: center;'>Совпадение</th>"
    html += "</tr></thead><tbody>"

    for row in report_data:
        salary_str = f"{row['avg_salary']:,} ₽".replace(",", " ") if row['avg_salary'] else "Не указана"
        core_cols_class = "two-cols" if len(row['core_skills']) > 5 else ""
        
        core_skills_html = "".join([f"<span class='skill-tag'>{s}</span>" for s in row['core_skills']])
        
        if not row['missing_skills']:
            missing_html = "<span class='sub-text' style='color: #27ae60;'>Все навыки покрыты</span>"
        else:
            missing_html = "".join([f"<span class='skill-tag missing'>{s}</span>" for s in row['missing_skills']])
            missing_html = f"<div class='skills-container'>{missing_html}</div>"

        pct = row['match_pct']
        if pct >= 80: pct_class = "pct-high"
        elif pct >= 60: pct_class = "pct-medium"
        else: pct_class = "pct-low"

        html += "<tr>"
        html += f"<td><strong>{row['group']}</strong></td>"
        html += f"<td><span class='sub-text'>Найдено вакансий: <strong>{row['count']}</strong></span><span class='sub-text'>Ср. ЗП: <strong>{salary_str}</strong></span></td>"
        html += f"<td><div class='skills-container {core_cols_class}'>{core_skills_html}</div></td>"
        html += f"<td>{missing_html}</td>"
        html += f"<td style='text-align: center;'><span class='pct-badge {pct_class}'>{pct}%</span></td>"
        html += "</tr>"
        
    html += "</tbody></table>"
    return html
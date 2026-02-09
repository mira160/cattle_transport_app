"""
🐄 СИСТЕМА ПЛАНИРОВАНИЯ ПЕРЕВОЗОК КРС
Простой веб-интерфейс для логистов
Запуск: python app.py
Открыть: http://localhost:5000
"""

import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
import os

app = Flask(__name__)
app.secret_key = 'cattle-transport-secret-key-2024'

# ============================================================================
# БАЗОВЫЕ СПРАВОЧНИКИ ИЗ ТЗ (будут в БД, пока в памяти)
# ============================================================================

# 1. Транспорт (Таблица из ТЗ)
TRANSPORT_TYPES = [
    {"id": 1, "name": "Контейнер", "short": "15т", "capacity_kg": 14000},
    {"id": 2, "name": "Спец.прицеп 1-этажный (14м)", "short": "18т", "capacity_kg": 17000},
    {"id": 3, "name": "Спец.прицеп 1-этажный (16м)", "short": "24т", "capacity_kg": 23000},
    {"id": 4, "name": "Спец.прицеп 2-этажный (пицеоль)", "short": "ГАЗ", "capacity_kg": 4500},
    {"id": 5, "name": "Спец.прицеп 2-этажный (меррит)", "short": "ДФ", "capacity_kg": 4500},
    {"id": 6, "name": "IPV", "short": "МАЗ", "capacity_kg": 11000},
    {"id": 7, "name": "ДФ", "short": "ОДАЗ", "capacity_kg": 11000},
    {"id": 8, "name": "Газон", "short": "пц", "capacity_kg": 16000}
]

# 2. Технические группы животных (п.2 ТЗ)
ANIMAL_GROUPS = [
    "КОРОВЫ СТЕЛЬН.", "НЕТЕЛИ", "ТЕЛКИ.РЕМ.", "КОРОВЫ.ОТК.", 
    "ТЕЛКИ.ДОР.", "ТЕЛКИ.ОТК.", "КОРОВЫ НЕСТЕЛЬН.", "ТЕЛКИ.РЕМ.ДОР.",
    "ТЕЛКИ.ПОД.", "БЫКИ", "БЫКИ.ОТК.", "БЫЧКИ.ДОР", "БЫЧКИ.ОТК.",
    "БЫЧКИ.ПОД.", "БЫЧКИ.РЕМ.", "БЫЧКИ.РЕМ.ДОР."
]

# 3. Виды перемещений (п.7 ТЗ)
MOVE_TYPES = [
    "товарный убой", "вывоз на поля/с полей", "межферменные",
    "сан. брак", "тех. брак", "продажа"
]

# 4. Фермы (первые 10 для примера, в реальности 94)
FARMS = [
    {"id": 1, "name": "Кретово", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 2, "name": "Молодовое", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 3, "name": "Осотское", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 4, "name": "Работьково", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 5, "name": "Юшково", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 6, "name": "Куприно", "subdivision": "БРАСОВО", "work_start": "08:00", "work_end": "17:00"},
    {"id": 7, "name": "Наумово", "subdivision": "КАЛУГА 1", "work_start": "08:00", "work_end": "17:00"},
    {"id": 8, "name": "Клюксы", "subdivision": "КАЛУГА 1", "work_start": "08:00", "work_end": "17:00"},
    {"id": 9, "name": "Алексеевка", "subdivision": "КАЛУГА 1", "work_start": "08:00", "work_end": "17:00"},
    {"id": 10, "name": "Утешево", "subdivision": "КАЛУГА 1", "work_start": "08:00", "work_end": "17:00"}
]

# 5. Статические точки (бойни, фидлоты и т.д.)
STATIC_POINTS = [
    {"id": 101, "name": "БПСЖ", "type": "Бойня", "description": "Бойня КРС"},
    {"id": 102, "name": "Фидлот Орел", "type": "Откорм", "description": "Откормочная площадка"},
    {"id": 103, "name": "Фидлот Брянск", "type": "Откорм", "description": "Откормочная площадка"},
    {"id": 104, "name": "Фидлот Севск", "type": "Откорм", "description": "Откормочная площадка"},
    {"id": 105, "name": "Мойка", "type": "Мойка", "description": "Пункт мойки транспорта"}
]

# ============================================================================
# ГЛОБАЛЬНЫЕ ДАННЫЕ (пока в памяти, потом в БД)
# ============================================================================

# Транспорт на сегодня
daily_transport = []

# Заявки на сегодня
transport_requests = []

# Результаты планирования
plan_results = []

# ============================================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================================

def get_current_date():
    """Получаем текущую дату в формате ДД.ММ.ГГГГ"""
    return datetime.now().strftime("%d.%m.%Y")

def get_day_of_week():
    """Получаем день недели на русском"""
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    return days[datetime.now().weekday()]

# ============================================================================
# ВЕБ-МАРШРУТЫ (СТРАНИЦЫ)
# ============================================================================

@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html',
                         current_date=get_current_date(),
                         day_of_week=get_day_of_week(),
                         transport_count=len(daily_transport),
                         requests_count=len(transport_requests))

@app.route('/transport')
def transport_page():
    """Страница ввода транспорта"""
    return render_template('transport.html',
                         transport_types=TRANSPORT_TYPES)

@app.route('/requests')
def requests_page():
    """Страница ввода заявок"""
    return render_template('requests.html',
                         farms=FARMS,
                         animal_groups=ANIMAL_GROUPS,
                         move_types=MOVE_TYPES,
                         static_points=STATIC_POINTS)

@app.route('/plan')
def plan_page():
    """Страница планирования и результатов"""
    return render_template('plan.html',
                         plan_results=plan_results,
                         current_date=get_current_date(),
                         day_of_week=get_day_of_week())

# ============================================================================
# API-МАРШРУТЫ (обработка данных)
# ============================================================================

@app.route('/api/save_transport', methods=['POST'])
def save_transport():
    """Сохранение данных о транспорте"""
    try:
        data = request.json
        global daily_transport
        
        # Очищаем старые данные
        daily_transport = []
        
        # Сохраняем новые
        for item in data:
            if item['quantity'] > 0:
                transport_type = next((t for t in TRANSPORT_TYPES if t['short'] == item['type']), None)
                if transport_type:
                    for _ in range(item['quantity']):
                        daily_transport.append({
                            'type': item['type'],
                            'name': transport_type['name'],
                            'capacity': transport_type['capacity_kg']
                        })
        
        return jsonify({
            'success': True,
            'message': f'Сохранено {len(daily_transport)} единиц транспорта',
            'count': len(daily_transport)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/add_request', methods=['POST'])
def add_request():
    """Добавление новой заявки"""
    try:
        data = request.json
        global transport_requests
        
        # Создаём ID для заявки
        request_id = len(transport_requests) + 1
        
        # Добавляем заявку
        transport_requests.append({
            'id': request_id,
            'farm': data.get('farm'),
            'animal_group': data.get('animal_group'),
            'quantity': int(data.get('quantity', 0)),
            'avg_weight': int(data.get('avg_weight', 0)),
            'move_type': data.get('move_type'),
            'destination': data.get('destination', ''),
            'total_weight': int(data.get('quantity', 0)) * int(data.get('avg_weight', 0))
        })
        
        return jsonify({
            'success': True,
            'message': 'Заявка добавлена',
            'request_id': request_id,
            'total_count': len(transport_requests)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/generate_plan', methods=['POST'])
def generate_plan():
    """Генерация плана перевозок"""
    try:
        global plan_results
        
        # ПРОСТАЯ ЛОГИКА ПЛАНИРОВАНИЯ (пока заглушка)
        # В следующих версиях здесь будет OR-Tools
        
        if len(daily_transport) == 0:
            return jsonify({
                'success': False,
                'error': 'Не указан транспорт на сегодня'
            }), 400
        
        if len(transport_requests) == 0:
            return jsonify({
                'success': False,
                'error': 'Нет заявок на перевозку'
            }), 400
        
        # Создаём простой план (заглушка)
        plan_results = []
        vehicle_counter = 1
        
        for i, vehicle in enumerate(daily_transport[:5]):  # Первые 5 машин
            if i < len(transport_requests):
                request = transport_requests[i]
                plan_results.append({
                    'vehicle_id': f'ТС{vehicle_counter}',
                    'vehicle_type': vehicle['type'],
                    'route': f"{request['farm']} → {request.get('destination', 'БПСЖ')}",
                    'animals': f"{request['quantity']} {request['animal_group']}",
                    'total_weight': f"{request['total_weight']/1000:.1f}т",
                    'load_time': '8:00',
                    'arrival_time': '12:00',
                    'move_type': request['move_type'],
                    'status': 'запланировано'
                })
                vehicle_counter += 1
        
        return jsonify({
            'success': True,
            'message': f'Создан план для {len(plan_results)} транспортных средств',
            'plan_count': len(plan_results)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/export_excel')
def export_excel():
    """Экспорт плана в Excel (заглушка)"""
    # В следующих версиях здесь будет генерация Excel
    return jsonify({
        'success': True,
        'message': 'Экспорт в Excel будет реализован в следующей версии',
        'file_url': '#'
    })
# ============================================================================
# КАРТА БИОБЕЗОПАСНОСТИ
# ============================================================================

@app.route('/biosecurity_map')
def biosecurity_map():
    """Страница с картой биобезопасности"""
    return render_template('biosecurity_map.html')

@app.route('/api/get_farm_coordinates')
def get_farm_coordinates():
    """API для получения координат ферм для карты"""
    return jsonify(farmCoordinates)

@app.route('/api/get_static_points')
def get_static_points():
    """API для получения статических точек"""
    return jsonify(staticPoints)

@app.route('/api/get_subdivisions')
def get_subdivisions():
    """API для получения подразделений"""
    subdivisions_data = {}
    for sub_name, farms in subdivisions.items():
        subdivisions_data[sub_name] = {
            'count': len(farms),
            'farms': [f['name'] for f in farms[:5]]  # первые 5 ферм для примера
        }
    return jsonify(subdivisions_data)
# ============================================================================
# ЗАПУСК ПРИЛОЖЕНИЯ
# ============================================================================

if __name__ == '__main__':
    # Создаём папку для шаблонов, если её нет
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    print("=" * 60)
    print("🐄 СИСТЕМА ПЛАНИРОВАНИЯ ПЕРЕВОЗОК КРС")
    print("=" * 60)
    print(f"Дата: {get_current_date()} ({get_day_of_week()})")
    print("Запуск приложения...")
    print("Откройте в браузере: http://localhost:5000")
    print("=" * 60)
    
    app.run(debug=True, port=5000)
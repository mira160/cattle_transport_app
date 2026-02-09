import os
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
from datetime import datetime, timedelta
import json

# Импортируем наши модели и утилиты
from models import db, init_db, Transport, AnimalGroup, Farm, TransportRequest, Route, RoutePoint, BioSecurityRule
from planning_algorithm import PlanGenerator
from utils.data_processor import DataProcessor
from utils.export_excel import ExcelExporter

app = Flask(__name__)
CORS(app)

# Конфигурация
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///transport.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

# Инициализация базы данных
db.init_app(app)

# Создаем папки если их нет
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/data', exist_ok=True)
os.makedirs('static/js', exist_ok=True)
os.makedirs('static/css', exist_ok=True)

@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')

@app.route('/planning')
def planning():
    """Страница планирования"""
    return render_template('planning.html')

@app.route('/results')
def results():
    """Страница результатов"""
    return render_template('results.html')

# API endpoints

@app.route('/api/transports', methods=['GET', 'POST'])
def transports():
    """API для работы с транспортом"""
    if request.method == 'GET':
        transports = Transport.query.all()
        return jsonify([t.to_dict() for t in transports])
    elif request.method == 'POST':
        data = request.json
        transport = Transport(
            vehicle_type=data['vehicle_type'],
            short_name=data.get('short_name'),
            tonnage=data['tonnage'],
            capacity_matrix=data.get('capacity_matrix', {})
        )
        db.session.add(transport)
        db.session.commit()
        return jsonify(transport.to_dict()), 201

@app.route('/api/animal-groups', methods=['GET'])
def animal_groups():
    """API для получения технологических групп"""
    groups = AnimalGroup.query.all()
    return jsonify([g.to_dict() for g in groups])

@app.route('/api/farms', methods=['GET'])
def farms():
    """API для получения объектов"""
    farms = Farm.query.all()
    return jsonify([f.to_dict() for f in farms])

@app.route('/api/requests', methods=['GET', 'POST'])
def transport_requests():
    """API для работы с заявками"""
    if request.method == 'GET':
        date_str = request.args.get('date')
        if date_str:
            try:
                date = datetime.strptime(date_str, '%Y-%m-%d').date()
                requests = TransportRequest.query.filter_by(date=date).all()
            except:
                requests = TransportRequest.query.all()
        else:
            requests = TransportRequest.query.all()
        return jsonify([r.to_dict() for r in requests])
    elif request.method == 'POST':
        data = request.json
        # Здесь должна быть валидация данных
        request_obj = TransportRequest(
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            farm_from_id=data['farm_from_id'],
            farm_to_id=data['farm_to_id'],
            animal_group_id=data['animal_group_id'],
            quantity=data['quantity'],
            avg_weight=data.get('avg_weight'),
            total_weight=data.get('total_weight'),
            transport_type=data['transport_type'],
            priority=data.get('priority', 1)
        )
        db.session.add(request_obj)
        db.session.commit()
        return jsonify(request_obj.to_dict()), 201

@app.route('/api/plan', methods=['POST'])
def create_plan():
    """API для создания плана перевозок"""
    data = request.json
    date_str = data.get('date')
    if not date_str:
        return jsonify({'error': 'Date is required'}), 400
    
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # Получаем заявки на указанную дату
        requests = TransportRequest.query.filter_by(date=date, status='pending').all()
        
        # Получаем доступный транспорт
        transports = Transport.query.filter_by(is_available=True).all()
        
        # Создаем планировщик
        planner = PlanGenerator(requests, transports)
        
        # Генерируем план
        plan = planner.generate_plan()
        
        # Сохраняем план в базу данных
        saved_routes = []
        for route_data in plan['routes']:
            route = Route(
                date=date,
                transport_id=route_data['transport_id'],
                start_time=datetime.strptime(route_data['start_time'], '%H:%M').time(),
                total_distance=route_data['total_distance'],
                total_animals=route_data['total_animals'],
                total_weight=route_data['total_weight']
            )
            db.session.add(route)
            db.session.flush()  # Получаем ID для route
            
            # Добавляем точки маршрута
            for point_data in route_data['points']:
                point = RoutePoint(
                    route_id=route.id,
                    farm_id=point_data['farm_id'],
                    request_id=point_data.get('request_id'),
                    sequence=point_data['sequence'],
                    action=point_data['action'],
                    scheduled_time=datetime.strptime(point_data['scheduled_time'], '%H:%M').time(),
                    quantity=point_data['quantity'],
                    weight=point_data['weight'],
                    loading_time=point_data.get('loading_time', 40)
                )
                db.session.add(point)
            
            saved_routes.append(route)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Plan created with {len(saved_routes)} routes',
            'routes': [r.to_dict() for r in saved_routes]
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/<date>', methods=['GET'])
def export_plan(date):
    """Экспорт плана в Excel"""
    try:
        date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        
        # Получаем маршруты на указанную дату
        routes = Route.query.filter_by(date=date_obj).all()
        
        if not routes:
            return jsonify({'error': 'No routes found for this date'}), 404
        
        # Экспортируем в Excel
        exporter = ExcelExporter()
        filepath = exporter.export_routes(routes, date_obj)
        
        return send_file(
            filepath,
            as_attachment=True,
            download_name=f'transport_plan_{date}.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload-data', methods=['POST'])
def upload_data():
    """Загрузка данных из Excel файла"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.endswith(('.xlsx', '.xls')):
        try:
            # Сохраняем файл
            filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Обрабатываем данные
            processor = DataProcessor(filepath)
            result = processor.process_and_save(db)
            
            return jsonify({
                'success': True,
                'message': 'Data uploaded successfully',
                'stats': result
            })
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        return jsonify({'error': 'Invalid file format. Please upload Excel file.'}), 400
    # Добавляем после существующих endpoints в app.py

@app.route('/api/reports', methods=['GET'])
def get_reports():
    """API для получения отчетов"""
    try:
        date_from_str = request.args.get('date_from')
        date_to_str = request.args.get('date_to')
        report_type = request.args.get('type', 'summary')
        
        # Преобразуем даты
        date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else date.today()
        date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else date.today()
        
        if report_type == 'summary':
            # Сводный отчет по дням
            reports = db.session.query(
                Route.date,
                db.func.count(Route.id).label('routes'),
                db.func.sum(Route.total_animals).label('animals'),
                db.func.sum(Route.total_weight).label('weight'),
                db.func.sum(Route.total_distance).label('distance')
            ).filter(
                Route.date.between(date_from, date_to)
            ).group_by(Route.date).order_by(Route.date).all()
            
            # Форматируем данные для диаграммы
            chart_data = {
                'labels': [r.date.strftime('%d.%m') for r in reports],
                'animals': [r.animals or 0 for r in reports],
                'routes': [r.routes or 0 for r in reports]
            }
            
            # Топ ферм
            top_farms = db.session.query(
                Farm.name,
                db.func.count(RoutePoint.id).label('activity')
            ).join(RoutePoint, Farm.id == RoutePoint.farm_id)\
             .join(Route, RoutePoint.route_id == Route.id)\
             .filter(Route.date.between(date_from, date_to))\
             .group_by(Farm.name)\
             .order_by(db.desc('activity'))\
             .limit(5).all()
            
            # Виды перевозок
            transport_types = db.session.query(
                TransportRequest.transport_type,
                db.func.count(TransportRequest.id).label('count')
            ).filter(
                TransportRequest.date.between(date_from, date_to)
            ).group_by(TransportRequest.transport_type).all()
            
            return jsonify({
                'daily_summary': [
                    {
                        'date': r.date.strftime('%d.%m.%Y'),
                        'routes': r.routes,
                        'animals': r.animals or 0,
                        'weight': r.weight or 0,
                        'distance': r.distance or 0,
                        'transports': r.routes,  # упрощенно
                        'load_percent': 85,  # можно рассчитать
                        'efficiency': 90     # можно рассчитать
                    } for r in reports
                ],
                'chart_data': chart_data,
                'top_farms': {
                    'names': [f.name for f in top_farms],
                    'values': [f.activity for f in top_farms]
                },
                'transport_types': {
                    'names': [t.transport_type for t in transport_types],
                    'values': [t.count for t in transport_types]
                },
                'total_animals': sum(r.animals or 0 for r in reports),
                'total_weight': sum(r.weight or 0 for r in reports),
                'total_transports': len(set([r.id for r in reports])),
                'avg_load': 85  # можно рассчитать
            })
            
        elif report_type == 'transport':
            # Отчет по транспорту
            transport_stats = db.session.query(
                Transport.short_name,
                Transport.vehicle_type,
                db.func.count(Route.id).label('trips'),
                db.func.sum(Route.total_animals).label('animals'),
                db.func.sum(Route.total_weight).label('weight'),
                db.func.sum(Route.total_distance).label('distance')
            ).join(Route, Transport.id == Route.transport_id)\
             .filter(Route.date.between(date_from, date_to))\
             .group_by(Transport.id).all()
            
            return jsonify({
                'transport_stats': [
                    {
                        'name': t.short_name or f"Транспорт {t.vehicle_type}",
                        'type': t.vehicle_type,
                        'trips': t.trips,
                        'animals': t.animals or 0,
                        'weight': t.weight or 0,
                        'distance': t.distance or 0,
                        'load_percent': round((t.animals or 0) / (t.trips * 25) * 100) if t.trips > 0 else 0,  # 25 - средняя вместимость
                        'downtime': 15  # можно рассчитать
                    } for t in transport_stats
                ]
            })
            
        elif report_type == 'farms':
            # Отчет по фермам
            farm_stats = []
            farms = Farm.query.all()
            
            for farm in farms:
                # Отправлено с фермы
                sent = db.session.query(
                    db.func.sum(TransportRequest.quantity)
                ).filter(
                    TransportRequest.farm_from_id == farm.id,
                    TransportRequest.date.between(date_from, date_to)
                ).scalar() or 0
                
                # Принято на ферму
                received = db.session.query(
                    db.func.sum(TransportRequest.quantity)
                ).filter(
                    TransportRequest.farm_to_id == farm.id,
                    TransportRequest.date.between(date_from, date_to)
                ).scalar() or 0
                
                # Маршруты через ферму
                routes_count = db.session.query(
                    db.func.count(RoutePoint.id)
                ).join(Route, RoutePoint.route_id == Route.id)\
                 .filter(
                    RoutePoint.farm_id == farm.id,
                    Route.date.between(date_from, date_to)
                 ).scalar() or 0
                
                if sent > 0 or received > 0 or routes_count > 0:
                    farm_stats.append({
                        'name': farm.name,
                        'type': farm.type,
                        'sent': sent,
                        'received': received,
                        'balance': received - sent,
                        'weight': (sent + received) * 350,  # упрощенно
                        'routes': routes_count,
                        'activity': min(100, routes_count * 10)  # упрощенно
                    })
            
            return jsonify({
                'farm_stats': farm_stats
            })
            
        else:
            return jsonify({'error': 'Unknown report type'}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    """API для получения уведомлений"""
    # Здесь можно реализовать логику уведомлений
    # Пока возвращаем тестовые данные
    notifications = [
        {
            'id': 1,
            'title': 'Новые заявки',
            'message': 'Поступило 5 новых заявок на перевозку',
            'type': 'info',
            'read': False,
            'created_at': datetime.now().isoformat()
        },
        {
            'id': 2,
            'title': 'План готов',
            'message': 'План перевозок на сегодня сгенерирован',
            'type': 'success',
            'read': True,
            'created_at': datetime.now().isoformat()
        }
    ]
    return jsonify(notifications)

@app.route('/api/export-report', methods=['GET'])
def export_report():
    """Экспорт отчета в Excel"""
    try:
        date_from_str = request.args.get('date_from')
        date_to_str = request.args.get('date_to')
        report_type = request.args.get('type', 'summary')
        
        date_from = datetime.strptime(date_from_str, '%Y-%m-%d').date() if date_from_str else date.today()
        date_to = datetime.strptime(date_to_str, '%Y-%m-%d').date() if date_to_str else date.today()
        
        # Получаем данные отчета
        reports = get_reports_data(date_from, date_to, report_type)
        
        # Экспортируем в Excel
        exporter = ExcelExporter()
        filepath = exporter.export_report(reports, date_from, date_to, report_type)
        
        return send_file(
            filepath,
            as_attachment=True,
            download_name=f'report_{report_type}_{date_from}_{date_to}.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/settings', methods=['GET', 'POST'])
def app_settings():
    """API для работы с настройками приложения"""
    if request.method == 'GET':
        # Возвращаем текущие настройки
        settings = {
            'work_start': '08:00',
            'work_end': '20:00',
            'loading_time': 40,
            'avg_speed': 60,
            'bio_security_enabled': True,
            'auto_optimize': True,
            'default_vehicle_capacity': 25
        }
        return jsonify(settings)
    
    elif request.method == 'POST':
        # Сохраняем настройки
        data = request.json
        # Здесь можно сохранить в базу данных или файл
        return jsonify({'success': True, 'message': 'Настройки сохранены'})

def get_reports_data(date_from, date_to, report_type):
    """Получение данных для отчета"""
    # Это упрощенная версия, в реальном приложении здесь будет сложная логика
    return {
        'date_from': date_from,
        'date_to': date_to,
        'report_type': report_type,
        'generated_at': datetime.now()
    }

@app.route('/api/initialize', methods=['POST'])
def initialize_data():
    """Инициализация начальных данных"""
    try:
        # Инициализируем базу данных
        with app.app_context():
            init_db()
            
            # Загружаем данные по умолчанию
            processor = DataProcessor('static/data/default_data.xlsx')
            processor.load_default_data(db)
            
            return jsonify({
                'success': True,
                'message': 'Database initialized with default data'
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True, port=5000)
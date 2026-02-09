import pandas as pd
from datetime import datetime, timedelta
import math
from geopy.distance import geodesic
import itertools

class PlanGenerator:
    """Класс для генерации плана перевозок"""
    
    def __init__(self, requests, transports, config=None):
        """
        Инициализация планировщика
        
        Args:
            requests: список заявок на перевозку
            transports: список доступного транспорта
            config: конфигурационные параметры
        """
        self.requests = requests
        self.transports = transports
        self.config = config or self._default_config()
        
        # Кэши для расчетов
        self.distance_cache = {}
        self.time_cache = {}
        
    def _default_config(self):
        """Конфигурация по умолчанию"""
        return {
            'loading_time': 40,  # минут на погрузку
            'avg_speed': 60,     # средняя скорость км/ч
            'work_start': 8,     # начало рабочего дня
            'work_end': 20,      # конец рабочего дня
            'max_route_time': 12,  # максимальное время маршрута (часы)
            'bio_security_rules': self._default_bio_rules(),
            'capacity_matrix': self._load_capacity_matrix()
        }
    
    def _default_bio_rules(self):
        """Правила биобезопасности по умолчанию"""
        return {
            # from -> to: allowed
            (1, 1): True,  # чистая -> чистая
            (1, 2): True,  # чистая -> низкий риск
            (1, 3): True,  # чистая -> высокий риск
            (1, 4): False, # чистая -> внутренний очаг
            (1, 5): False, # чистая -> ГОС очаг
            
            (2, 1): False, # низкий риск -> чистая
            (2, 2): True,
            (2, 3): True,
            (2, 4): False,
            (2, 5): False,
            
            (3, 1): False, # высокий риск -> чистая
            (3, 2): False,
            (3, 3): True,
            (3, 4): True,
            (3, 5): False,
            
            (4, 1): False, # внутренний очаг -> чистая
            (4, 2): False,
            (4, 3): True,
            (4, 4): True,
            (4, 5): True,
            
            (5, 1): False, # ГОС очаг -> чистая
            (5, 2): False,
            (5, 3): False,
            (5, 4): True,
            (5, 5): True,
            
            # Особые правила из ТЗ:
            # - животные могут ехать на бойню с любых ферм
            # - фидлоты работают как чистые фермы
        }
    
    def _load_capacity_matrix(self):
        """Загрузка матрицы вместимости из ТЗ"""
        # Это упрощенная версия, полная матрица должна загружаться из файла
        return {
            '15т': {
                'name': 'Контейнер',
                'matrix': {
                    '150': 50,
                    '150-200': 44,
                    '200-250': 40,
                    '250-300': 36,
                    '300-350': 30,
                    '350-400': 28,
                    '400-450': 24,
                    '450-500': 22,
                    '500-550': 20,
                    '550-600': 20,
                    '600-650': 18,
                    '650-700': 17,
                    '700-750': 16,
                    '750-800': 15,
                    '800-850': 14,
                    '850-900': 13,
                    '900-950': 12,
                    '950-1000': 12
                }
            },
            # ... другие типы транспорта
        }
    
    def calculate_distance(self, farm1, farm2):
        """Расчет расстояния между двумя объектами"""
        if not farm1.coordinates or not farm2.coordinates:
            return 100  # значение по умолчанию, если координат нет
        
        cache_key = f"{farm1.id}_{farm2.id}"
        if cache_key in self.distance_cache:
            return self.distance_cache[cache_key]
        
        try:
            coords1 = tuple(map(float, farm1.coordinates.split(',')))
            coords2 = tuple(map(float, farm2.coordinates.split(',')))
            distance = geodesic(coords1, coords2).kilometers
        except:
            distance = 100  # значение по умолчанию при ошибке
        
        self.distance_cache[cache_key] = distance
        return distance
    
    def calculate_travel_time(self, distance):
        """Расчет времени в пути"""
        return distance / self.config['avg_speed']  # в часах
    
    def get_vehicle_capacity(self, vehicle_type, weight_category):
        """Получение вместимости транспорта для весовой категории"""
        if vehicle_type in self.config['capacity_matrix']:
            matrix = self.config['capacity_matrix'][vehicle_type]['matrix']
            
            # Определяем весовую категорию
            for cat_range, capacity in matrix.items():
                if '-' in cat_range:
                    min_w, max_w = map(int, cat_range.split('-'))
                    if min_w <= weight_category <= max_w:
                        return capacity
                elif weight_category <= int(cat_range):
                    return capacity
        
        return 20  # значение по умолчанию
    
    def check_bio_security(self, from_farm, to_farm, transport_type='animal'):
        """Проверка правил биобезопасности"""
        from_level = from_farm.bio_security_level or 1
        to_level = to_farm.bio_security_level or 1
        
        # Особые правила из ТЗ:
        # 1. Животные могут ехать на бойню с любых ферм
        if to_farm.type == 'slaughterhouse' and transport_type == 'animal':
            return True, 'Разрешено: животные на бойню'
        
        # 2. Фидлоты работают как чистые фермы
        if to_farm.type == 'feedlot':
            to_level = 1
        
        # Проверка стандартных правил
        rule_key = (from_level, to_level)
        if rule_key in self.config['bio_security_rules']:
            return self.config['bio_security_rules'][rule_key], 'Стандартное правило'
        
        return False, 'Запрещено: нет правила'
    
    def optimize_route(self, requests, vehicle):
        """Оптимизация маршрута для одного транспортного средства"""
        if not requests:
            return []
        
        # Группируем заявки по конечному пункту назначения
        destinations = {}
        for req in requests:
            if req.farm_to_id not in destinations:
                destinations[req.farm_to_id] = []
            destinations[req.farm_to_id].append(req)
        
        # Создаем начальные маршруты для каждого направления
        routes = []
        for dest_id, dest_requests in destinations.items():
            route = self._build_route_for_destination(dest_requests, vehicle)
            if route:
                routes.append(route)
        
        # Объединяем маршруты если возможно
        optimized_routes = self._merge_routes(routes, vehicle)
        
        return optimized_routes
    
    def _build_route_for_destination(self, requests, vehicle):
        """Построение маршрута для одного направления"""
        if not requests:
            return None
        
        # Сортируем заявки по удаленности от конечного пункта
        destination = requests[0].farm_to
        
        # Группируем по исходным фермам
        source_farms = {}
        for req in requests:
            if req.farm_from_id not in source_farms:
                source_farms[req.farm_from_id] = []
            source_farms[req.farm_from_id].append(req)
        
        # Строим маршрут от самой дальней фермы
        route_points = []
        current_time = self.config['work_start']
        
        # Находим самую дальнюю ферму от конечного пункта
        distances = []
        for farm_id, farm_requests in source_farms.items():
            farm = farm_requests[0].farm_from
            dist = self.calculate_distance(farm, destination)
            distances.append((dist, farm_id, farm_requests))
        
        distances.sort(reverse=True)  # от самой дальней
        
        total_animals = 0
        total_weight = 0
        
        for dist, farm_id, farm_requests in distances:
            farm = farm_requests[0].farm_from
            
            # Проверяем вместимость
            for req in farm_requests:
                weight_cat = req.avg_weight or 350
                capacity = self.get_vehicle_capacity(vehicle.vehicle_type, weight_cat)
                
                if total_animals + req.quantity <= capacity:
                    # Добавляем точку погрузки
                    route_points.append({
                        'farm': farm,
                        'request': req,
                        'action': 'loading',
                        'quantity': req.quantity,
                        'weight': req.total_weight or req.quantity * (req.avg_weight or 350),
                        'scheduled_time': current_time
                    })
                    
                    total_animals += req.quantity
                    total_weight += req.total_weight or req.quantity * (req.avg_weight or 350)
                    
                    # Добавляем время погрузки
                    current_time += self.config['loading_time'] / 60  # в часах
                    
                    # Помечаем заявку как обработанную
                    req._processed = True
        
        # Добавляем точку выгрузки
        if route_points:
            # Расчет времени до конечного пункта от последней фермы
            last_farm = route_points[-1]['farm']
            travel_time = self.calculate_travel_time(
                self.calculate_distance(last_farm, destination)
            )
            current_time += travel_time
            
            route_points.append({
                'farm': destination,
                'action': 'unloading',
                'quantity': total_animals,
                'weight': total_weight,
                'scheduled_time': current_time
            })
        
        return {
            'points': route_points,
            'total_animals': total_animals,
            'total_weight': total_weight,
            'total_distance': sum(
                self.calculate_distance(route_points[i]['farm'], route_points[i+1]['farm'])
                for i in range(len(route_points)-1)
            ) if len(route_points) > 1 else 0
        }
    
    def _merge_routes(self, routes, vehicle):
        """Объединение маршрутов если они пересекаются"""
        if len(routes) <= 1:
            return routes
        
        merged_routes = []
        used_routes = set()
        
        for i, route1 in enumerate(routes):
            if i in used_routes:
                continue
            
            best_merge = None
            best_savings = 0
            
            for j, route2 in enumerate(routes):
                if i == j or j in used_routes:
                    continue
                
                # Пытаемся объединить маршруты
                merged = self._try_merge_routes(route1, route2, vehicle)
                if merged:
                    # Расчет экономии расстояния
                    original_distance = route1['total_distance'] + route2['total_distance']
                    savings = original_distance - merged['total_distance']
                    
                    if savings > best_savings:
                        best_savings = savings
                        best_merge = (j, merged)
            
            if best_merge:
                j, merged_route = best_merge
                merged_routes.append(merged_route)
                used_routes.update([i, j])
            else:
                merged_routes.append(route1)
                used_routes.add(i)
        
        return merged_routes
    
    def _try_merge_routes(self, route1, route2, vehicle):
        """Попытка объединения двух маршрутов"""
        # Проверяем, есть ли общие точки
        route1_farms = {point['farm'].id for point in route1['points']}
        route2_farms = {point['farm'].id for point in route2['points']}
        
        common_farms = route1_farms.intersection(route2_farms)
        if not common_farms:
            return None
        
        # Проверяем вместимость
        total_animals = route1['total_animals'] + route2['total_animals']
        total_weight = route1['total_weight'] + route2['total_weight']
        
        # Упрощенная проверка вместимости
        if total_animals > 100:  # максимальная вместимость
            return None
        
        # Объединяем точки маршрута
        all_points = route1['points'] + route2['points']
        
        # Сортируем по времени
        all_points.sort(key=lambda x: x['scheduled_time'])
        
        # Пересчитываем расстояния
        total_distance = 0
        for i in range(len(all_points) - 1):
            total_distance += self.calculate_distance(
                all_points[i]['farm'],
                all_points[i+1]['farm']
            )
        
        return {
            'points': all_points,
            'total_animals': total_animals,
            'total_weight': total_weight,
            'total_distance': total_distance
        }
    
    def generate_plan(self):
        """Генерация полного плана перевозок"""
        plan = {
            'date': datetime.now().date().isoformat(),
            'routes': [],
            'summary': {
                'total_routes': 0,
                'total_animals': 0,
                'total_weight': 0,
                'total_distance': 0,
                'vehicle_utilization': 0
            }
        }
        
        # Фильтруем необработанные заявки
        unprocessed_requests = [r for r in self.requests if not hasattr(r, '_processed')]
        
        # Распределяем транспортные средства
        for vehicle in self.transports:
            if not vehicle.is_available:
                continue
            
            # Выбираем заявки для этого транспортного средства
            vehicle_requests = []
            remaining_capacity = 100  # начальное значение
            
            for req in unprocessed_requests[:]:  # копируем список
                # Проверяем биобезопасность
                allowed, reason = self.check_bio_security(
                    req.farm_from, 
                    req.farm_to,
                    req.transport_type
                )
                
                if not allowed:
                    continue
                
                # Проверяем вместимость
                weight_cat = req.avg_weight or 350
                capacity = self.get_vehicle_capacity(vehicle.vehicle_type, weight_cat)
                
                if req.quantity <= remaining_capacity:
                    vehicle_requests.append(req)
                    remaining_capacity -= req.quantity
                    unprocessed_requests.remove(req)
            
            if vehicle_requests:
                # Оптимизируем маршрут для этого транспортного средства
                routes = self.optimize_route(vehicle_requests, vehicle)
                
                for route in routes:
                    # Форматируем время
                    formatted_points = []
                    current_time = self.config['work_start']
                    
                    for point in route['points']:
                        # Форматируем время
                        hours = int(current_time)
                        minutes = int((current_time - hours) * 60)
                        time_str = f"{hours:02d}:{minutes:02d}"
                        
                        formatted_point = {
                            'farm_id': point['farm'].id,
                            'farm_name': point['farm'].name,
                            'action': point['action'],
                            'quantity': point['quantity'],
                            'weight': point['weight'],
                            'scheduled_time': time_str,
                            'loading_time': self.config['loading_time'] if point['action'] == 'loading' else 0
                        }
                        
                        if 'request' in point:
                            formatted_point['request_id'] = point['request'].id
                        
                        formatted_points.append(formatted_point)
                        
                        # Увеличиваем время для следующей точки
                        if point['action'] == 'loading':
                            current_time += self.config['loading_time'] / 60
                        else:
                            # Время движения до следующей точки
                            current_time += 0.5  # упрощенно
                    
                    # Создаем запись маршрута
                    route_data = {
                        'transport_id': vehicle.id,
                        'transport_type': vehicle.vehicle_type,
                        'transport_name': vehicle.short_name or f"ТС{vehicle.id}",
                        'start_time': f"{self.config['work_start']:02d}:00",
                        'points': formatted_points,
                        'total_animals': route['total_animals'],
                        'total_weight': route['total_weight'],
                        'total_distance': round(route['total_distance'], 1)
                    }
                    
                    plan['routes'].append(route_data)
                    
                    # Обновляем сводку
                    plan['summary']['total_routes'] += 1
                    plan['summary']['total_animals'] += route['total_animals']
                    plan['summary']['total_weight'] += route['total_weight']
                    plan['summary']['total_distance'] += route['total_distance']
        
        # Расчет утилизации транспорта
        if self.transports:
            used_vehicles = len([v for v in self.transports if v.is_available])
            plan['summary']['vehicle_utilization'] = round(
                plan['summary']['total_routes'] / used_vehicles * 100, 1
            ) if used_vehicles > 0 else 0
        
        return plan
import re
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

class DataValidator:
    """Класс для валидации данных"""
    
    @staticmethod
    def validate_farm_name(name: str) -> Tuple[bool, str]:
        """Валидация названия фермы"""
        if not name or len(name.strip()) == 0:
            return False, "Название фермы не может быть пустым"
        
        if len(name) > 200:
            return False, "Название фермы слишком длинное (макс. 200 символов)"
        
        # Проверка на запрещенные символы
        if re.search(r'[<>{}[\]|\\^~`]', name):
            return False, "Название содержит запрещенные символы"
        
        return True, "OK"
    
    @staticmethod
    def validate_coordinates(coord_str: str) -> Tuple[bool, str]:
        """Валидация координат"""
        if not coord_str:
            return False, "Координаты не указаны"
        
        try:
            parts = coord_str.split(',')
            if len(parts) != 2:
                return False, "Неверный формат координат. Ожидается: широта,долгота"
            
            lat = float(parts[0].strip())
            lon = float(parts[1].strip())
            
            if not (-90 <= lat <= 90):
                return False, "Широта должна быть в диапазоне от -90 до 90"
            
            if not (-180 <= lon <= 180):
                return False, "Долгота должна быть в диапазоне от -180 до 180"
            
            return True, "OK"
            
        except ValueError:
            return False, "Координаты должны быть числами"
    
    @staticmethod
    def validate_animal_quantity(quantity: Any) -> Tuple[bool, str]:
        """Валидация количества животных"""
        try:
            qty = int(quantity)
            if qty <= 0:
                return False, "Количество животных должно быть положительным числом"
            if qty > 1000:
                return False, "Количество животных слишком велико (макс. 1000)"
            return True, "OK"
        except (ValueError, TypeError):
            return False, "Количество животных должно быть целым числом"
    
    @staticmethod
    def validate_weight(weight: Any, is_avg: bool = True) -> Tuple[bool, str]:
        """Валидация веса животного"""
        try:
            w = float(weight)
            
            if is_avg:
                # Средний вес
                if w < 50:
                    return False, "Средний вес слишком маленький (мин. 50 кг)"
                if w > 1000:
                    return False, "Средний вес слишком большой (макс. 1000 кг)"
            else:
                # Общий вес
                if w < 0:
                    return False, "Вес не может быть отрицательным"
                if w > 50000:
                    return False, "Вес слишком большой (макс. 50000 кг)"
            
            return True, "OK"
        except (ValueError, TypeError):
            return False, "Вес должен быть числом"
    
    @staticmethod
    def validate_date(date_str: str) -> Tuple[bool, str]:
        """Валидация даты"""
        try:
            if isinstance(date_str, date):
                return True, "OK"
            
            # Попробуем разные форматы
            formats = ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y']
            
            for fmt in formats:
                try:
                    datetime.strptime(date_str, fmt)
                    return True, "OK"
                except ValueError:
                    continue
            
            return False, "Неверный формат даты. Используйте ГГГГ-ММ-ДД, ДД.ММ.ГГГГ или ДД/ММ/ГГГГ"
            
        except Exception:
            return False, "Неверный формат даты"
    
    @staticmethod
    def validate_time(time_str: str) -> Tuple[bool, str]:
        """Валидация времени"""
        try:
            if isinstance(time_str, datetime):
                return True, "OK"
            
            datetime.strptime(time_str, '%H:%M')
            return True, "OK"
            
        except ValueError:
            return False, "Неверный формат времени. Используйте ЧЧ:ММ"
    
    @staticmethod
    def validate_transport_type(t_type: str) -> Tuple[bool, str]:
        """Валидация типа перевозки"""
        valid_types = [
            'tovarnyj_uboj', 'mezhfermennye', 'vyvoz_s_polej',
            'san_brak', 'teh_brak', 'prodazha'
        ]
        
        if t_type not in valid_types:
            return False, f"Неверный тип перевозки. Допустимые значения: {', '.join(valid_types)}"
        
        return True, "OK"
    
    @staticmethod
    def validate_priority(priority: Any) -> Tuple[bool, str]:
        """Валидация приоритета"""
        try:
            p = int(priority)
            if not 1 <= p <= 5:
                return False, "Приоритет должен быть в диапазоне от 1 до 5"
            return True, "OK"
        except (ValueError, TypeError):
            return False, "Приоритет должен быть целым числом"
    
    @staticmethod
    def validate_bio_security_level(level: Any) -> Tuple[bool, str]:
        """Валидация уровня биобезопасности"""
        try:
            lvl = int(level)
            if not 1 <= lvl <= 5:
                return False, "Уровень биобезопасности должен быть в диапазоне от 1 до 5"
            return True, "OK"
        except (ValueError, TypeError):
            return False, "Уровень биобезопасности должен быть целым числом"
    
    @staticmethod
    def validate_transport_data(data: Dict) -> Tuple[bool, str, Dict]:
        """Валидация данных транспорта"""
        errors = {}
        
        # Проверка типа транспорта
        valid_types = ['15т', '18т', '24т', 'ГАЗ', 'ДФ', 'МАЗ', 'ОДАЗ', 'пц']
        if 'vehicle_type' not in data or data['vehicle_type'] not in valid_types:
            errors['vehicle_type'] = f"Неверный тип транспорта. Допустимые значения: {', '.join(valid_types)}"
        
        # Проверка тонажа
        if 'tonnage' in data:
            try:
                tonnage = int(data['tonnage'])
                if tonnage <= 0:
                    errors['tonnage'] = "Тонаж должен быть положительным числом"
            except (ValueError, TypeError):
                errors['tonnage'] = "Тонаж должен быть целым числом"
        
        return len(errors) == 0, "OK" if not errors else "Ошибки валидации", errors
    
    @staticmethod
    def validate_transport_request(data: Dict) -> Tuple[bool, str, Dict]:
        """Валидация заявки на перевозку"""
        errors = {}
        
        # Проверка даты
        if 'date' in data:
            valid, msg = DataValidator.validate_date(data['date'])
            if not valid:
                errors['date'] = msg
        
        # Проверка количества
        if 'quantity' in data:
            valid, msg = DataValidator.validate_animal_quantity(data['quantity'])
            if not valid:
                errors['quantity'] = msg
        
        # Проверка среднего веса
        if 'avg_weight' in data:
            valid, msg = DataValidator.validate_weight(data['avg_weight'], is_avg=True)
            if not valid:
                errors['avg_weight'] = msg
        
        # Проверка типа перевозки
        if 'transport_type' in data:
            valid, msg = DataValidator.validate_transport_type(data['transport_type'])
            if not valid:
                errors['transport_type'] = msg
        
        # Проверка приоритета
        if 'priority' in data:
            valid, msg = DataValidator.validate_priority(data['priority'])
            if not valid:
                errors['priority'] = msg
        
        return len(errors) == 0, "OK" if not errors else "Ошибки валидации", errors
    
    @staticmethod
    def validate_farm_data(data: Dict) -> Tuple[bool, str, Dict]:
        """Валидация данных фермы"""
        errors = {}
        
        # Проверка названия
        if 'name' in data:
            valid, msg = DataValidator.validate_farm_name(data['name'])
            if not valid:
                errors['name'] = msg
        
        # Проверка координат
        if 'coordinates' in data and data['coordinates']:
            valid, msg = DataValidator.validate_coordinates(data['coordinates'])
            if not valid:
                errors['coordinates'] = msg
        
        # Проверка уровня биобезопасности
        if 'bio_security_level' in data:
            valid, msg = DataValidator.validate_bio_security_level(data['bio_security_level'])
            if not valid:
                errors['bio_security_level'] = msg
        
        # Проверка типа объекта
        valid_types = ['farm', 'feedlot', 'slaughterhouse', 'washing', 'factory', 'utilization']
        if 'type' in data and data['type'] not in valid_types:
            errors['type'] = f"Неверный тип объекта. Допустимые значения: {', '.join(valid_types)}"
        
        return len(errors) == 0, "OK" if not errors else "Ошибки валидации", errors


class BioSecurityValidator:
    """Класс для проверки правил биобезопасности"""
    
    @staticmethod
    def check_animal_transport(from_level: int, to_level: int, 
                               from_type: str = None, to_type: str = None) -> Tuple[bool, str]:
        """Проверка возможности перевозки животных"""
        
        # Особые правила из ТЗ:
        # 1. Животные могут ехать на бойню с любых ферм
        if to_type == 'slaughterhouse':
            return True, "Разрешено: животные могут ехать на бойню с любых ферм"
        
        # 2. Фидлоты работают как чистые фермы (1 группа)
        if to_type == 'feedlot':
            to_level = 1
        
        # Стандартные правила
        if from_level == 1:
            # Чистая ферма
            if to_level in [1, 2, 3]:
                return True, "Разрешено"
            elif to_level == 4:
                return False, "Запрещено: с чистой фермы на внутренний очаг"
            elif to_level == 5:
                return False, "Запрещено: с чистой фермы на ГОС очаг"
        
        elif from_level == 2:
            # Низкий риск
            if to_level in [2, 3]:
                return True, "Разрешено"
            elif to_level == 1:
                return False, "Требуется согласование ОЖ"
            elif to_level in [4, 5]:
                return False, "Запрещено"
        
        elif from_level == 3:
            # Высокий риск
            if to_level == 3:
                return True, "Разрешено"
            elif to_level in [1, 2]:
                return False, "Требуется согласование ОЖ"
            elif to_level in [4, 5]:
                return False, "Запрещено"
        
        elif from_level == 4:
            # Внутренний очаг
            if to_level in [3, 4]:
                return True, "Разрешено"
            elif to_level == 5:
                return True, "Разрешено с ограничениями"
            elif to_level in [1, 2]:
                return False, "Запрещено"
        
        elif from_level == 5:
            # ГОС очаг
            if to_level == 5:
                return True, "Разрешено"
            elif to_level == 4:
                return True, "Разрешено с ограничениями"
            elif to_level in [1, 2, 3]:
                return False, "Запрещено"
        
        return False, "Неизвестное правило"
    
    @staticmethod
    def check_vehicle_transport(from_level: int, to_level: int, 
                                vehicle_type: str = None) -> Tuple[bool, str]:
        """Проверка возможности перемещения транспорта"""
        
        # Разные правила для разных типов транспорта
        if vehicle_type in ['truposovozka', 'dead']:
            # Труповозка - особые правила
            if to_level in [4, 5]:
                return True, "Разрешено с обязательной мойкой на ВСУЗ"
            else:
                return False, "Запрещено посещение чистых ферм"
        
        elif vehicle_type in ['feed', 'kormovoz']:
            # Кормовоз
            if from_level in [1, 2, 3] and to_level in [1, 2, 3]:
                return True, "Разрешено с мойкой при выезде"
            elif from_level in [4, 5] or to_level in [4, 5]:
                return False, "Запрещено без специального разрешения"
        
        elif vehicle_type in ['washing', 'moika']:
            # Мойка
            return True, "Разрешено"
        
        # Общие правила для остального транспорта
        if from_level == to_level:
            return True, "Разрешено"
        
        if from_level < to_level:
            # Перемещение от чистых к грязным
            if to_level - from_level <= 1:
                return True, "Разрешено с мойкой при выезде"
            else:
                return False, "Запрещено"
        else:
            # Перемещение от грязных к чистым
            return False, "Запрещено: требуется полная мойка и дезинфекция"
    
    @staticmethod
    def get_washing_requirements(from_level: int, to_level: int, 
                                 vehicle_type: str = None) -> List[str]:
        """Получение требований к мойке транспорта"""
        requirements = []
        
        if from_level in [4, 5] or to_level in [4, 5]:
            requirements.append("Полная мойка и дезинфекция на специальной мойке")
            requirements.append("Экспозиция 120 минут")
        
        elif from_level != to_level:
            requirements.append("Мойка при выезде с фермы")
        
        if vehicle_type == 'animal':
            requirements.append("Обработка колесной базы")
        
        if from_level == 5 or to_level == 5:
            requirements.append("Специальная обработка по протоколу ГОС")
        
        return requirements


class CapacityCalculator:
    """Класс для расчетов вместимости и загрузки"""
    
    @staticmethod
    def calculate_vehicle_capacity(vehicle_type: str, weight_category: int) -> int:
        """Расчет вместимости транспорта для весовой категории"""
        # Матрица вместимости из ТЗ (упрощенная версия)
        capacity_matrix = {
            '15т': {
                'ranges': [
                    (0, 150, 50),
                    (150, 200, 44),
                    (200, 250, 40),
                    (250, 300, 36),
                    (300, 350, 30),
                    (350, 400, 28),
                    (400, 450, 24),
                    (450, 500, 22),
                    (500, 550, 20),
                    (550, 600, 20),
                    (600, 650, 18),
                    (650, 700, 17),
                    (700, 750, 16),
                    (750, 800, 15),
                    (800, 850, 14),
                    (850, 900, 13),
                    (900, 950, 12),
                    (950, 1000, 12)
                ]
            },
            # ... другие типы транспорта
        }
        
        if vehicle_type not in capacity_matrix:
            return 20  # значение по умолчанию
        
        for min_w, max_w, capacity in capacity_matrix[vehicle_type]['ranges']:
            if min_w <= weight_category <= max_w:
                return capacity
        
        # Если весовая категория больше максимальной
        return capacity_matrix[vehicle_type]['ranges'][-1][2]
    
    @staticmethod
    def calculate_required_vehicles(total_animals: int, vehicle_capacity: int, 
                                   available_vehicles: int = None) -> Dict:
        """Расчет необходимого количества транспортных средств"""
        required = math.ceil(total_animals / vehicle_capacity)
        
        result = {
            'required': required,
            'vehicle_capacity': vehicle_capacity,
            'total_animals': total_animals,
            'utilization_percent': (total_animals / (required * vehicle_capacity)) * 100
        }
        
        if available_vehicles is not None:
            result['available'] = available_vehicles
            result['deficit'] = max(0, required - available_vehicles)
            result['sufficient'] = required <= available_vehicles
        
        return result
    
    @staticmethod
    def optimize_loading(animals_by_weight: Dict[int, int], 
                        vehicle_capacities: Dict[str, int]) -> List[Dict]:
        """Оптимизация загрузки животных разного веса"""
        # Сортируем животных по весу (от тяжелых к легким)
        sorted_animals = sorted(animals_by_weight.items(), key=lambda x: x[0], reverse=True)
        
        loads = []
        remaining_animals = dict(sorted_animals)
        
        # Пытаемся загружать тяжелых животных в подходящий транспорт
        for vehicle_type, capacity in vehicle_capacities.items():
            while True:
                # Находим самых тяжелых животных, которых можно загрузить
                possible_loads = []
                
                for weight, count in list(remaining_animals.items()):
                    if count > 0:
                        animal_capacity = CapacityCalculator.calculate_vehicle_capacity(vehicle_type, weight)
                        can_load = min(count, animal_capacity)
                        
                        if can_load > 0:
                            possible_loads.append((weight, can_load, animal_capacity))
                
                if not possible_loads:
                    break
                
                # Выбираем оптимальную загрузку
                if possible_loads:
                    # Предпочитаем загружать более тяжелых животных
                    possible_loads.sort(key=lambda x: x[0], reverse=True)
                    weight, to_load, animal_capacity = possible_loads[0]
                    
                    loads.append({
                        'vehicle_type': vehicle_type,
                        'animal_weight': weight,
                        'quantity': to_load,
                        'capacity': animal_capacity,
                        'utilization': (to_load / animal_capacity) * 100
                    })
                    
                    remaining_animals[weight] -= to_load
                    if remaining_animals[weight] <= 0:
                        del remaining_animals[weight]
        
        return loads
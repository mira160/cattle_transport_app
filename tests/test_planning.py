import unittest
import sys
import os

# Добавляем путь к проекту
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models import Transport, AnimalGroup, Farm, TransportRequest
from planning_algorithm import PlanGenerator
from utils.validators import DataValidator, BioSecurityValidator, CapacityCalculator
from datetime import datetime, date

class TestDataValidator(unittest.TestCase):
    """Тесты валидатора данных"""
    
    def test_validate_farm_name(self):
        """Тест валидации названия фермы"""
        # Корректные названия
        self.assertTrue(DataValidator.validate_farm_name("Ферма 1")[0])
        self.assertTrue(DataValidator.validate_farm_name("Фидлот Брянск")[0])
        
        # Некорректные названия
        self.assertFalse(DataValidator.validate_farm_name("")[0])
        self.assertFalse(DataValidator.validate_farm_name("   ")[0])
        self.assertFalse(DataValidator.validate_farm_name("a" * 201)[0])
        self.assertFalse(DataValidator.validate_farm_name("Ферма<script>")[0])
    
    def test_validate_coordinates(self):
        """Тест валидации координат"""
        # Корректные координаты
        self.assertTrue(DataValidator.validate_coordinates("53.123456,35.654321")[0])
        self.assertTrue(DataValidator.validate_coordinates("-12.345, 45.678")[0])
        
        # Некорректные координаты
        self.assertFalse(DataValidator.validate_coordinates("")[0])
        self.assertFalse(DataValidator.validate_coordinates("53.123")[0])
        self.assertFalse(DataValidator.validate_coordinates("53.123,35.456,12.789")[0])
        self.assertFalse(DataValidator.validate_coordinates("abc,def")[0])
        self.assertFalse(DataValidator.validate_coordinates("100.0,35.0")[0])  # Широта > 90
        self.assertFalse(DataValidator.validate_coordinates("53.0,200.0")[0])  # Долгота > 180
    
    def test_validate_animal_quantity(self):
        """Тест валидации количества животных"""
        # Корректные значения
        self.assertTrue(DataValidator.validate_animal_quantity(10)[0])
        self.assertTrue(DataValidator.validate_animal_quantity("50")[0])
        self.assertTrue(DataValidator.validate_animal_quantity(1000)[0])
        
        # Некорректные значения
        self.assertFalse(DataValidator.validate_animal_quantity(0)[0])
        self.assertFalse(DataValidator.validate_animal_quantity(-5)[0])
        self.assertFalse(DataValidator.validate_animal_quantity(1001)[0])
        self.assertFalse(DataValidator.validate_animal_quantity("abc")[0])
        self.assertFalse(DataValidator.validate_animal_quantity(None)[0])
    
    def test_validate_weight(self):
        """Тест валидации веса"""
        # Корректные средние веса
        self.assertTrue(DataValidator.validate_weight(150, is_avg=True)[0])
        self.assertTrue(DataValidator.validate_weight("350.5", is_avg=True)[0])
        self.assertTrue(DataValidator.validate_weight(1000, is_avg=True)[0])
        
        # Некорректные средние веса
        self.assertFalse(DataValidator.validate_weight(49, is_avg=True)[0])
        self.assertFalse(DataValidator.validate_weight(1001, is_avg=True)[0])
        
        # Корректные общие веса
        self.assertTrue(DataValidator.validate_weight(5000, is_avg=False)[0])
        self.assertTrue(DataValidator.validate_weight(0, is_avg=False)[0])
        
        # Некорректные общие веса
        self.assertFalse(DataValidator.validate_weight(-100, is_avg=False)[0])
    
    def test_validate_date(self):
        """Тест валидации даты"""
        # Корректные даты
        self.assertTrue(DataValidator.validate_date("2024-01-15")[0])
        self.assertTrue(DataValidator.validate_date("15.01.2024")[0])
        self.assertTrue(DataValidator.validate_date(date(2024, 1, 15))[0])
        
        # Некорректные даты
        self.assertFalse(DataValidator.validate_date("2024-13-01")[0])
        self.assertFalse(DataValidator.validate_date("32.01.2024")[0])
        self.assertFalse(DataValidator.validate_date("abc")[0])


class TestBioSecurityValidator(unittest.TestCase):
    """Тесты валидатора биобезопасности"""
    
    def test_animal_transport_to_slaughterhouse(self):
        """Тест: животные могут ехать на бойню с любых ферм"""
        # С фермы 1 группы
        allowed, reason = BioSecurityValidator.check_animal_transport(
            from_level=1, to_level=1, to_type='slaughterhouse'
        )
        self.assertTrue(allowed)
        self.assertIn("бойню", reason)
        
        # С фермы 5 группы (ГОС очаг)
        allowed, reason = BioSecurityValidator.check_animal_transport(
            from_level=5, to_level=1, to_type='slaughterhouse'
        )
        self.assertTrue(allowed)
        self.assertIn("бойню", reason)
    
    def test_animal_transport_to_feedlot(self):
        """Тест: фидлоты работают как чистые фермы"""
        allowed, reason = BioSecurityValidator.check_animal_transport(
            from_level=1, to_level=1, to_type='feedlot'
        )
        self.assertTrue(allowed)
        
        # С фермы 2 группы на фидлот
        allowed, reason = BioSecurityValidator.check_animal_transport(
            from_level=2, to_level=1, to_type='feedlot'
        )
        self.assertFalse(allowed)
        self.assertIn("Требуется согласование", reason)
    
    def test_standard_rules(self):
        """Тест стандартных правил"""
        # Чистая -> чистая
        allowed, reason = BioSecurityValidator.check_animal_transport(1, 1)
        self.assertTrue(allowed)
        
        # Чистая -> ГОС очаг
        allowed, reason = BioSecurityValidator.check_animal_transport(1, 5)
        self.assertFalse(allowed)
        
        # Внутренний очаг -> высокий риск
        allowed, reason = BioSecurityValidator.check_animal_transport(4, 3)
        self.assertTrue(allowed)
        
        # ГОС очаг -> чистая
        allowed, reason = BioSecurityValidator.check_animal_transport(5, 1)
        self.assertFalse(allowed)
    
    def test_washing_requirements(self):
        """Тест требований к мойке"""
        # С фермы 4 группы
        requirements = BioSecurityValidator.get_washing_requirements(4, 1, 'animal')
        self.assertIn("Полная мойка", requirements[0])
        self.assertIn("Обработка колесной базы", requirements[1])
        
        # Смена уровня
        requirements = BioSecurityValidator.get_washing_requirements(2, 3, 'animal')
        self.assertIn("Мойка при выезде", requirements[0])
        
        # Тот же уровень
        requirements = BioSecurityValidator.get_washing_requirements(1, 1, 'animal')
        self.assertEqual(len(requirements), 1)  # Только обработка колес


class TestCapacityCalculator(unittest.TestCase):
    """Тесты калькулятора вместимости"""
    
    def test_vehicle_capacity(self):
        """Тест расчета вместимости транспорта"""
        # Легкие животные
        capacity = CapacityCalculator.calculate_vehicle_capacity('15т', 100)
        self.assertEqual(capacity, 50)
        
        # Средний вес
        capacity = CapacityCalculator.calculate_vehicle_capacity('15т', 350)
        self.assertEqual(capacity, 30)
        
        # Тяжелые животные
        capacity = CapacityCalculator.calculate_vehicle_capacity('15т', 800)
        self.assertEqual(capacity, 14)
        
        # Вес больше максимального
        capacity = CapacityCalculator.calculate_vehicle_capacity('15т', 1200)
        self.assertEqual(capacity, 12)
    
    def test_required_vehicles(self):
        """Тест расчета необходимого транспорта"""
        # Без ограничения по доступности
        result = CapacityCalculator.calculate_required_vehicles(
            total_animals=100,
            vehicle_capacity=25
        )
        self.assertEqual(result['required'], 4)
        self.assertAlmostEqual(result['utilization_percent'], 100.0)
        
        # С ограничением по доступности (достаточно)
        result = CapacityCalculator.calculate_required_vehicles(
            total_animals=100,
            vehicle_capacity=25,
            available_vehicles=5
        )
        self.assertTrue(result['sufficient'])
        self.assertEqual(result['deficit'], 0)
        
        # С ограничением по доступности (недостаточно)
        result = CapacityCalculator.calculate_required_vehicles(
            total_animals=100,
            vehicle_capacity=25,
            available_vehicles=3
        )
        self.assertFalse(result['sufficient'])
        self.assertEqual(result['deficit'], 1)


class TestPlanningAlgorithm(unittest.TestCase):
    """Тесты алгоритма планирования"""
    
    def setUp(self):
        """Настройка тестовых данных"""
        # Создаем тестовые объекты
        self.farm1 = type('Farm', (), {
            'id': 1,
            'name': 'Ферма 1',
            'type': 'farm',
            'coordinates': '53.0,35.0',
            'bio_security_level': 1
        })()
        
        self.farm2 = type('Farm', (), {
            'id': 2,
            'name': 'Фидлот Брянск',
            'type': 'feedlot',
            'coordinates': '53.1,35.1',
            'bio_security_level': 1
        })()
        
        self.farm3 = type('Farm', (), {
            'id': 3,
            'name': 'БПСЖ',
            'type': 'slaughterhouse',
            'coordinates': '53.2,35.2',
            'bio_security_level': 1
        })()
        
        # Создаем тестовые заявки
        self.request1 = type('Request', (), {
            'id': 1,
            'farm_from': self.farm1,
            'farm_to': self.farm2,
            'quantity': 20,
            'avg_weight': 350,
            'total_weight': 7000,
            'transport_type': 'mezhfermennye'
        })()
        
        self.request2 = type('Request', (), {
            'id': 2,
            'farm_from': self.farm1,
            'farm_to': self.farm3,
            'quantity': 15,
            'avg_weight': 450,
            'total_weight': 6750,
            'transport_type': 'tovarnyj_uboj'
        })()
        
        # Создаем тестовый транспорт
        self.transport = type('Transport', (), {
            'id': 1,
            'vehicle_type': '15т',
            'short_name': 'тс1',
            'tonnage': 14000,
            'is_available': True
        })()
    
    def test_plan_generator_initialization(self):
        """Тест инициализации планировщика"""
        planner = PlanGenerator([self.request1], [self.transport])
        self.assertIsNotNone(planner)
        self.assertEqual(len(planner.requests), 1)
        self.assertEqual(len(planner.transports), 1)
    
    def test_distance_calculation(self):
        """Тест расчета расстояния"""
        planner = PlanGenerator([], [])
        
        # Тестовые координаты (Москва - Санкт-Петербург примерно)
        farm1 = type('Farm', (), {'coordinates': '55.7558,37.6173'})()
        farm2 = type('Farm', (), {'coordinates': '59.9343,30.3351'})()
        
        distance = planner.calculate_distance(farm1, farm2)
        self.assertGreater(distance, 600)  # Расстояние > 600 км
        self.assertLess(distance, 650)     # Расстояние < 650 км
        
        # Тест с отсутствующими координатами
        farm3 = type('Farm', (), {'coordinates': None})()
        distance = planner.calculate_distance(farm1, farm3)
        self.assertEqual(distance, 100)  # Значение по умолчанию
    
    def test_bio_security_check(self):
        """Тест проверки биобезопасности"""
        planner = PlanGenerator([], [])
        
        # Проверка особых правил
        allowed, reason = planner.check_bio_security(
            self.farm1,  # ферма 1 группы
            self.farm3,  # бойня
            'animal'
        )
        self.assertTrue(allowed)
        self.assertIn("бойню", reason)
        
        # Проверка стандартных правил
        farm4 = type('Farm', (), {
            'bio_security_level': 4,
            'type': 'farm'
        })()
        
        allowed, reason = planner.check_bio_security(
            self.farm1,  # чистая ферма
            farm4,       # внутренний очаг
            'animal'
        )
        self.assertFalse(allowed)
    
    def test_plan_generation(self):
        """Тест генерации плана"""
        planner = PlanGenerator([self.request1, self.request2], [self.transport])
        plan = planner.generate_plan()
        
        self.assertIn('routes', plan)
        self.assertIn('summary', plan)
        self.assertIsInstance(plan['routes'], list)
        self.assertIsInstance(plan['summary'], dict)
        
        # Проверяем, что план содержит необходимые поля
        self.assertIn('total_routes', plan['summary'])
        self.assertIn('total_animals', plan['summary'])
        self.assertIn('total_weight', plan['summary'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
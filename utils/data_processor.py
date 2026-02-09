import pandas as pd
import os
import json
from datetime import datetime

class DataProcessor:
    """Класс для обработки и загрузки данных"""
    
    def __init__(self, filepath):
        self.filepath = filepath
        self.dataframes = {}
    
    def load_excel(self):
        """Загрузка данных из Excel файла"""
        try:
            # Читаем все листы
            xls = pd.ExcelFile(self.filepath)
            for sheet_name in xls.sheet_names:
                self.dataframes[sheet_name] = pd.read_excel(xls, sheet_name)
            return True
        except Exception as e:
            print(f"Error loading Excel file: {e}")
            return False
    
    def process_and_save(self, db):
        """Обработка и сохранение данных в базу"""
        if not self.load_excel():
            return {'error': 'Failed to load Excel file'}
        
        stats = {
            'transports': 0,
            'animal_groups': 0,
            'farms': 0,
            'requests': 0
        }
        
        try:
            # Обработка транспорта
            if 'Транспорт' in self.dataframes:
                stats['transports'] = self._process_transports(db)
            
            # Обработка групп животных
            if 'Группы животных' in self.dataframes:
                stats['animal_groups'] = self._process_animal_groups(db)
            
            # Обработка ферм
            if 'Фермы' in self.dataframes:
                stats['farms'] = self._process_farms(db)
            
            # Обработка заявок
            if 'Заявки' in self.dataframes:
                stats['requests'] = self._process_requests(db)
            
            return stats
            
        except Exception as e:
            db.session.rollback()
            return {'error': str(e)}
    
    def _process_transports(self, db):
        """Обработка данных транспорта"""
        from models import Transport
        
        df = self.dataframes['Транспорт']
        count = 0
        
        for _, row in df.iterrows():
            transport = Transport(
                vehicle_type=str(row.get('Вид транспорта', '')),
                short_name=str(row.get('Краткое имя', '')),
                tonnage=int(row.get('Тонаж', 0)) if pd.notna(row.get('Тонаж')) else 0,
                capacity_matrix=self._parse_capacity_matrix(row)
            )
            db.session.add(transport)
            count += 1
        
        db.session.commit()
        return count
    
    def _parse_capacity_matrix(self, row):
        """Парсинг матрицы вместимости из строки"""
        matrix = {}
        # Здесь должна быть логика парсинга матрицы из ТЗ
        # Это упрощенная версия
        return matrix
    
    def _process_animal_groups(self, db):
        """Обработка технологических групп животных"""
        from models import AnimalGroup
        
        df = self.dataframes['Группы животных']
        count = 0
        
        for _, row in df.iterrows():
            group = AnimalGroup(
                name=str(row.get('Название', '')),
                code=str(row.get('Код', '')),
                description=str(row.get('Описание', ''))
            )
            db.session.add(group)
            count += 1
        
        db.session.commit()
        return count
    
    def _process_farms(self, db):
        """Обработка данных ферм"""
        from models import Farm
        
        df = self.dataframes['Фермы']
        count = 0
        
        for _, row in df.iterrows():
            # Определяем тип объекта
            name = str(row.get('Название', ''))
            obj_type = 'farm'
            
            if 'фидлот' in name.lower():
                obj_type = 'feedlot'
            elif 'бойн' in name.lower() or 'БПСЖ' in name:
                obj_type = 'slaughterhouse'
            elif 'мойк' in name.lower():
                obj_type = 'washing'
            elif 'завод' in name.lower():
                obj_type = 'factory'
            
            # Определяем график работы
            working_hours = {'start': 8, 'end': 17}
            if obj_type in ['feedlot', 'slaughterhouse', 'washing']:
                working_hours = {'start': 0, 'end': 24}
            
            farm = Farm(
                name=name,
                type=obj_type,
                coordinates=self._get_coordinates(row),
                working_hours=working_hours,
                bio_security_level=int(row.get('Уровень_биобезопасности', 1)) if pd.notna(row.get('Уровень_биобезопасности')) else 1
            )
            db.session.add(farm)
            count += 1
        
        db.session.commit()
        return count
    
    def _get_coordinates(self, row):
        """Получение координат из строки"""
        # В реальном приложении здесь должна быть логика
        # получения координат из базы или геокодирования
        lat = row.get('Широта')
        lon = row.get('Долгота')
        
        if pd.notna(lat) and pd.notna(lon):
            return f"{lat},{lon}"
        return None
    
    def _process_requests(self, db):
        """Обработка заявок на перевозку"""
        from models import TransportRequest, Farm, AnimalGroup
        from datetime import datetime
        
        df = self.dataframes['Заявки']
        count = 0
        
        # Получаем справочники для связей
        farms = {farm.name: farm.id for farm in Farm.query.all()}
        groups = {group.name: group.id for group in AnimalGroup.query.all()}
        
        for _, row in df.iterrows():
            # Пропускаем пустые строки
            if pd.isna(row.get('Дата')) or pd.isna(row.get('Откуда')):
                continue
            
            # Находим фермы
            from_farm_name = str(row.get('Откуда', ''))
            to_farm_name = str(row.get('Куда', ''))
            
            from_farm_id = farms.get(from_farm_name)
            to_farm_id = farms.get(to_farm_name)
            
            if not from_farm_id or not to_farm_id:
                continue
            
            # Находим группу животных
            group_name = str(row.get('Группа_животных', ''))
            group_id = groups.get(group_name)
            
            if not group_id:
                continue
            
            # Определяем вид перевозки
            transport_type = self._determine_transport_type(row)
            
            # Парсим дату
            try:
                if isinstance(row['Дата'], datetime):
                    date = row['Дата'].date()
                else:
                    date = datetime.strptime(str(row['Дата']), '%d.%m.%Y').date()
            except:
                date = datetime.now().date()
            
            request = TransportRequest(
                date=date,
                farm_from_id=from_farm_id,
                farm_to_id=to_farm_id,
                animal_group_id=group_id,
                quantity=int(row.get('Количество', 0)) if pd.notna(row.get('Количество')) else 0,
                avg_weight=float(row.get('Средний_вес', 350)) if pd.notna(row.get('Средний_вес')) else 350,
                transport_type=transport_type,
                priority=int(row.get('Приоритет', 1)) if pd.notna(row.get('Приоритет')) else 1
            )
            
            # Расчет общего веса
            if request.avg_weight and request.quantity:
                request.total_weight = request.avg_weight * request.quantity
            
            db.session.add(request)
            count += 1
        
        db.session.commit()
        return count
    
    def _determine_transport_type(self, row):
        """Определение вида перевозки"""
        transport_type = str(row.get('Вид_перевозки', '')).lower()
        
        if 'товарн' in transport_type or 'убой' in transport_type:
            return 'tovarnyj_uboj'
        elif 'межферм' in transport_type:
            return 'mezhfermennye'
        elif 'вывоз' in transport_type or 'пол' in transport_type:
            return 'vyvoz_s_polej'
        elif 'сан' in transport_type:
            return 'san_brak'
        elif 'тех' in transport_type:
            return 'teh_brak'
        elif 'продаж' in transport_type:
            return 'prodazha'
        else:
            return 'mezhfermennye'
    
    def load_default_data(self, db):
        """Загрузка данных по умолчанию"""
        # Здесь должна быть загрузка стандартных данных
        # Например, транспорт, группы животных, правила биобезопасности
        
        try:
            # Загружаем группы животных из ТЗ
            animal_groups = [
                "КОРОВЫ СТЕЛЬН.",
                "НЕТЕЛИ",
                "ТЕЛКИ.РЕМ.",
                "КОРОВЫ.ОТК.",
                "ТЕЛКИ.ДОР.",
                "ТЕЛКИ.ОТК.",
                "КОРОВЫ НЕСТЕЛЬН.",
                "ТЕЛКИ.РЕМ.ДОР.",
                "ТЕЛКИ.ПОД.",
                "БЫКИ",
                "БЫКИ.ОТК.",
                "БЫЧКИ.ДОР",
                "БЫЧКИ.ОТК.",
                "БЫЧКИ.ПОД.",
                "БЫЧКИ.РЕМ.",
                "БЫЧКИ.РЕМ.ДОР."
            ]
            
            from models import AnimalGroup
            
            for i, group_name in enumerate(animal_groups, 1):
                group = AnimalGroup(
                    name=group_name,
                    code=f"GR{i:03d}",
                    description=f"Технологическая группа: {group_name}"
                )
                db.session.add(group)
            
            db.session.commit()
            return True
            
        except Exception as e:
            print(f"Error loading default data: {e}")
            db.session.rollback()
            return False
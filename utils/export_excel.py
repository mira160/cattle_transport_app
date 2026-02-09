import pandas as pd
from datetime import datetime
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

class ExcelExporter:
    """Класс для экспорта данных в Excel формат из ТЗ"""
    
    def __init__(self):
        self.output_dir = 'static/exports'
        os.makedirs(self.output_dir, exist_ok=True)
    
    def export_routes(self, routes, date):
        """Экспорт плана перевозок в Excel"""
        # Создаем рабочую книгу
        wb = Workbook()
        ws = wb.active
        ws.title = f"План {date}"
        
        # Форматирование
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Заголовки как в ТЗ
        headers = [
            "День нед.", "Дата", "отлич.признак рейса", "Ферма", "Линия отгрузки",
            "Время отправки", "Наименование", "Кол-во голов к отгрузке",
            "Средний вес", "Поставщик", "КМ", "Время прибытия", "Пункт доставки", "Комментарии"
        ]
        
        # Записываем заголовки
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        
        # Определяем день недели
        days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        day_of_week = days[date.weekday()]
        
        row = 2
        for route in routes:
            transport = route.transport
            route_points = sorted(route.route_points, key=lambda x: x.sequence)
            
            current_time = datetime.combine(date, route.start_time) if route.start_time else datetime.combine(date, datetime.min.time())
            
            for i, point in enumerate(route_points):
                # Форматируем время
                time_str = current_time.strftime("%H:%M")
                
                # Расчет времени прибытия
                travel_time = 0
                if i < len(route_points) - 1:
                    # Упрощенный расчет времени в пути
                    travel_time = 0.5  # 30 минут между точками
                
                arrival_time = current_time + pd.Timedelta(minutes=travel_time*60)
                arrival_str = arrival_time.strftime("%H:%M")
                
                # Определяем комментарий
                comment = self._get_comment(point.action, point.farm.type if point.farm else "")
                
                # Определяем вид перевозки
                transport_type = "Межферменные"
                if point.request and point.request.transport_type:
                    transport_type = self._translate_transport_type(point.request.transport_type)
                
                # Записываем данные
                ws.cell(row=row, column=1, value=day_of_week).border = border
                ws.cell(row=row, column=2, value=date.strftime("%d.%m.%Y")).border = border
                ws.cell(row=row, column=3, value=transport.vehicle_type if transport else "").border = border
                ws.cell(row=row, column=4, value=point.farm.name if point.farm else "").border = border
                ws.cell(row=row, column=5, value=transport.short_name if transport else "").border = border
                ws.cell(row=row, column=6, value=time_str).border = border
                
                # Наименование животных
                animal_name = ""
                if point.request and point.request.animal_group:
                    animal_name = point.request.animal_group.name
                ws.cell(row=row, column=7, value=animal_name).border = border
                
                ws.cell(row=row, column=8, value=point.quantity or 0).border = border
                
                # Средний вес
                avg_weight = 0
                if point.request and point.request.avg_weight:
                    avg_weight = point.request.avg_weight
                elif point.weight and point.quantity:
                    avg_weight = point.weight / point.quantity
                ws.cell(row=row, column=9, value=avg_weight).border = border
                
                ws.cell(row=row, column=10, value="БМК").border = border  # Поставщик
                ws.cell(row=row, column=11, value=0).border = border  # КМ - можно рассчитать
                ws.cell(row=row, column=12, value=arrival_str).border = border
                
                # Пункт доставки
                delivery_point = ""
                if point.action == 'unloading' and point.farm:
                    delivery_point = point.farm.name
                elif i < len(route_points) - 1 and route_points[i+1].farm:
                    delivery_point = route_points[i+1].farm.name
                ws.cell(row=row, column=13, value=delivery_point).border = border
                
                ws.cell(row=row, column=14, value=comment).border = border
                
                row += 1
                current_time = arrival_time + pd.Timedelta(minutes=point.loading_time or 40)
        
        # Автоподбор ширины столбцов
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Сохраняем файл
        filename = f"transport_plan_{date.strftime('%Y%m%d')}_{datetime.now().strftime('%H%M%S')}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        wb.save(filepath)
        
        return filepath
    
    def _get_comment(self, action, farm_type):
        """Получение комментария в зависимости от действия и типа фермы"""
        if action == 'loading':
            return "Погрузка"
        elif action == 'unloading':
            if farm_type == 'slaughterhouse':
                return "ТОВАР.УБОЙ."
            elif farm_type == 'feedlot':
                return "Межфермерные"
            else:
                return "Выгрузка"
        return ""
    
    def _translate_transport_type(self, transport_type):
        """Перевод типа перевозки на русский"""
        translations = {
            'tovarnyj_uboj': 'ТОВАР.УБОЙ.',
            'mezhfermennye': 'Межферменные',
            'vyvoz_s_polej': 'Вывоз с полей',
            'san_brak': 'Сан. брак',
            'teh_brak': 'Тех. брак',
            'prodazha': 'Продажа'
        }
        return translations.get(transport_type, transport_type)
    
    def export_summary_report(self, routes, date):
        """Экспорт сводного отчета"""
        wb = Workbook()
        
        # Лист 1: Сводка
        ws_summary = wb.active
        ws_summary.title = "Сводка"
        
        # Заголовок
        ws_summary.merge_cells('A1:F1')
        title_cell = ws_summary['A1']
        title_cell.value = f"Сводный отчет по перевозкам животных на {date.strftime('%d.%m.%Y')}"
        title_cell.font = Font(size=14, bold=True)
        title_cell.alignment = Alignment(horizontal="center")
        
        # Данные
        summary_data = [
            ["Показатель", "Значение"],
            ["Всего маршрутов", len(routes)],
            ["Всего животных", sum(r.total_animals or 0 for r in routes)],
            ["Общий вес, кг", sum(r.total_weight or 0 for r in routes)],
            ["Общее расстояние, км", sum(r.total_distance or 0 for r in routes)],
            ["Использовано транспортных средств", len(set(r.transport_id for r in routes if r.transport_id))]
        ]
        
        for row_idx, row_data in enumerate(summary_data, 3):
            for col_idx, value in enumerate(row_data, 1):
                ws_summary.cell(row=row_idx, column=col_idx, value=value)
        
        # Лист 2: Детали по транспорту
        ws_transport = wb.create_sheet("Транспорт")
        
        transport_headers = ["Транспорт", "Тип", "Маршруты", "Животные", "Вес, кг", "Расстояние, км"]
        for col, header in enumerate(transport_headers, 1):
            ws_transport.cell(row=1, column=col, value=header)
        
        # Группируем по транспорту
        transport_stats = {}
        for route in routes:
            transport_name = route.transport.short_name if route.transport else f"ТС{route.transport_id}"
            if transport_name not in transport_stats:
                transport_stats[transport_name] = {
                    'type': route.transport.vehicle_type if route.transport else '',
                    'routes': 0,
                    'animals': 0,
                    'weight': 0,
                    'distance': 0
                }
            
            transport_stats[transport_name]['routes'] += 1
            transport_stats[transport_name]['animals'] += route.total_animals or 0
            transport_stats[transport_name]['weight'] += route.total_weight or 0
            transport_stats[transport_name]['distance'] += route.total_distance or 0
        
        row = 2
        for transport_name, stats in transport_stats.items():
            ws_transport.cell(row=row, column=1, value=transport_name)
            ws_transport.cell(row=row, column=2, value=stats['type'])
            ws_transport.cell(row=row, column=3, value=stats['routes'])
            ws_transport.cell(row=row, column=4, value=stats['animals'])
            ws_transport.cell(row=row, column=5, value=stats['weight'])
            ws_transport.cell(row=row, column=6, value=stats['distance'])
            row += 1
        
        # Сохраняем файл
        filename = f"summary_report_{date.strftime('%Y%m%d')}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        wb.save(filepath)
        
        return filepath
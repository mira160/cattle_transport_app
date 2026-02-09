from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import JSON

db = SQLAlchemy()

class Transport(db.Model):
    """Модель транспортного средства"""
    __tablename__ = 'transports'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_type = db.Column(db.String(50), nullable=False)  # '15т', '18т', '24т' и т.д.
    short_name = db.Column(db.String(20))  # 'тс1', 'тс2' и т.д.
    tonnage = db.Column(db.Integer)
    capacity_matrix = db.Column(JSON)  # Матрица вместимости по весовым категориям
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Transport {self.short_name} ({self.vehicle_type})>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_type': self.vehicle_type,
            'short_name': self.short_name,
            'tonnage': self.tonnage,
            'capacity_matrix': self.capacity_matrix,
            'is_available': self.is_available
        }


class AnimalGroup(db.Model):
    """Модель технологической группы животных"""
    __tablename__ = 'animal_groups'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)  # 'КОРОВЫ СТЕЛЬН.', 'НЕТЕЛИ' и т.д.
    code = db.Column(db.String(20), unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<AnimalGroup {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'description': self.description
        }


class Farm(db.Model):
    """Модель объекта (ферма, фидлот и т.д.)"""
    __tablename__ = 'farms'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    type = db.Column(db.String(50))  # 'farm', 'feedlot', 'slaughterhouse', 'washing'
    coordinates = db.Column(db.String(100))  # 'lat,lon'
    working_hours = db.Column(JSON)  # {'start': 8, 'end': 17}
    bio_security_level = db.Column(db.Integer)  # Уровень биобезопасности 1-5
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Farm {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'coordinates': self.coordinates,
            'working_hours': self.working_hours,
            'bio_security_level': self.bio_security_level
        }


class TransportRequest(db.Model):
    """Модель заявки на перевозку"""
    __tablename__ = 'transport_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    farm_from_id = db.Column(db.Integer, db.ForeignKey('farms.id'))
    farm_to_id = db.Column(db.Integer, db.ForeignKey('farms.id'))
    animal_group_id = db.Column(db.Integer, db.ForeignKey('animal_groups.id'))
    quantity = db.Column(db.Integer, nullable=False)
    avg_weight = db.Column(db.Float)  # Средний вес одной головы
    total_weight = db.Column(db.Float)  # Общий вес
    transport_type = db.Column(db.String(50))  # 'tovarnyj_uboj', 'mezhfermennye' и т.д.
    priority = db.Column(db.Integer, default=1)  # Приоритет 1-5
    status = db.Column(db.String(20), default='pending')  # pending, assigned, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Связи
    farm_from = db.relationship('Farm', foreign_keys=[farm_from_id])
    farm_to = db.relationship('Farm', foreign_keys=[farm_to_id])
    animal_group = db.relationship('AnimalGroup')
    
    def __repr__(self):
        return f'<TransportRequest {self.id} ({self.date})>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat() if self.date else None,
            'farm_from': self.farm_from.to_dict() if self.farm_from else None,
            'farm_to': self.farm_to.to_dict() if self.farm_to else None,
            'animal_group': self.animal_group.to_dict() if self.animal_group else None,
            'quantity': self.quantity,
            'avg_weight': self.avg_weight,
            'total_weight': self.total_weight,
            'transport_type': self.transport_type,
            'priority': self.priority,
            'status': self.status
        }


class Route(db.Model):
    """Модель маршрута/рейса"""
    __tablename__ = 'routes'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    transport_id = db.Column(db.Integer, db.ForeignKey('transports.id'))
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    total_distance = db.Column(db.Float)  # в км
    total_animals = db.Column(db.Integer)
    total_weight = db.Column(db.Float)
    status = db.Column(db.String(20), default='planned')  # planned, in_progress, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Связи
    transport = db.relationship('Transport')
    route_points = db.relationship('RoutePoint', backref='route', lazy=True)
    
    def __repr__(self):
        return f'<Route {self.id} ({self.date})>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat() if self.date else None,
            'transport': self.transport.to_dict() if self.transport else None,
            'start_time': str(self.start_time) if self.start_time else None,
            'end_time': str(self.end_time) if self.end_time else None,
            'total_distance': self.total_distance,
            'total_animals': self.total_animals,
            'total_weight': self.total_weight,
            'status': self.status,
            'route_points': [rp.to_dict() for rp in self.route_points] if self.route_points else []
        }


class RoutePoint(db.Model):
    """Точка маршрута (погрузка/выгрузка)"""
    __tablename__ = 'route_points'
    
    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('routes.id'))
    farm_id = db.Column(db.Integer, db.ForeignKey('farms.id'))
    request_id = db.Column(db.Integer, db.ForeignKey('transport_requests.id'))
    sequence = db.Column(db.Integer)  # Порядковый номер в маршруте
    action = db.Column(db.String(20))  # 'loading', 'unloading'
    scheduled_time = db.Column(db.Time)
    actual_time = db.Column(db.Time)
    quantity = db.Column(db.Integer)
    weight = db.Column(db.Float)
    loading_time = db.Column(db.Integer)  # Время на погрузку в минутах
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Связи
    farm = db.relationship('Farm')
    request = db.relationship('TransportRequest')
    
    def __repr__(self):
        return f'<RoutePoint {self.id} ({self.action})>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'sequence': self.sequence,
            'action': self.action,
            'scheduled_time': str(self.scheduled_time) if self.scheduled_time else None,
            'actual_time': str(self.actual_time) if self.actual_time else None,
            'quantity': self.quantity,
            'weight': self.weight,
            'loading_time': self.loading_time,
            'farm': self.farm.to_dict() if self.farm else None
        }


class BioSecurityRule(db.Model):
    """Правила биобезопасности"""
    __tablename__ = 'bio_security_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    from_level = db.Column(db.Integer)  # Уровень от 1 до 5
    to_level = db.Column(db.Integer)    # Уровень от 1 до 5
    is_allowed = db.Column(db.Boolean, default=False)
    requires_washing = db.Column(db.Boolean, default=True)
    special_conditions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<BioSecurityRule {self.from_level}->{self.to_level}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'from_level': self.from_level,
            'to_level': self.to_level,
            'is_allowed': self.is_allowed,
            'requires_washing': self.requires_washing,
            'special_conditions': self.special_conditions
        }


# Создаем таблицы
def init_db():
    db.create_all()
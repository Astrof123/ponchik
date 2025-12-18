from src.core.validator import Validator
from src.core.common import common
from datetime import datetime


class StorageDto:
    """
    DTO для операций со складом
    """
    
    def __init__(self):
        self.__storage_id: str = ""
        self.__name: str = ""
        self.__created_date: datetime = None
        
    @property
    def storage_id(self) -> str:
        return self.__storage_id
    
    @storage_id.setter
    def storage_id(self, value: str):
        Validator.validate(value, str)
        self.__storage_id = value
        
    @property
    def name(self) -> str:
        return self.__name
    
    @name.setter
    def name(self, value: str):
        Validator.validate(value, str)
        self.__name = value
        
    @property
    def created_date(self) -> datetime:
        return self.__created_date
    
    @created_date.setter
    def created_date(self, value: datetime):
        Validator.validate(value, datetime)
        self.__created_date = value
    
    @staticmethod
    def from_dict(data: dict) -> 'StorageDto':
        """Создать DTO из словаря с использованием setattr"""
        dto = StorageDto()
        
        # Получаем все поля DTO
        fields = common.get_fields(dto)
        
        # Устанавливаем поля через setattr
        for field in fields:
            if field in data:
                try:
                    setattr(dto, field, data[field])
                except Exception:
                    continue
        
        # Обрабатываем специальные поля
        if 'created_date' in data and data['created_date']:
            try:
                dto.created_date = datetime.fromisoformat(data['created_date'])
            except ValueError:
                pass
        
        return dto
    
    def to_dict(self) -> dict:
        """Преобразовать DTO в словарь"""
        result = {}
        fields = common.get_fields(self)
        
        for field in fields:
            try:
                value = getattr(self, field)
                if isinstance(value, datetime):
                    result[field] = value.isoformat()
                else:
                    result[field] = value
            except Exception:
                continue
        
        return result
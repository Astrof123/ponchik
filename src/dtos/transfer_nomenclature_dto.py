from src.core.validator import Validator
from src.core.common import common
from datetime import datetime   


class TransferNomenclatureDto:
    """
    DTO для переноса номенклатуры между складами
    """
    
    def __init__(self):
        self.__nomenclature_id: str = ""
        self.__from_storage_id: str = ""
        self.__to_storage_id: str = ""
        self.__quantity: float = 0.0
        self.__unit_measurement_id: str = ""
        self.__transfer_date: datetime = None
        self.__comment: str = ""
        
    @property
    def nomenclature_id(self) -> str:
        return self.__nomenclature_id
    
    @nomenclature_id.setter
    def nomenclature_id(self, value: str):
        Validator.validate(value, str)
        self.__nomenclature_id = value
        
    @property
    def from_storage_id(self) -> str:
        return self.__from_storage_id
    
    @from_storage_id.setter
    def from_storage_id(self, value: str):
        Validator.validate(value, str)
        self.__from_storage_id = value
        
    @property
    def to_storage_id(self) -> str:
        return self.__to_storage_id
    
    @to_storage_id.setter
    def to_storage_id(self, value: str):
        Validator.validate(value, str)
        self.__to_storage_id = value
        
    @property
    def quantity(self) -> float:
        return self.__quantity
    
    @quantity.setter
    def quantity(self, value: float):
        Validator.validate(value, (int, float))
        self.__quantity = float(value)
        
    @property
    def unit_measurement_id(self) -> str:
        return self.__unit_measurement_id
    
    @unit_measurement_id.setter
    def unit_measurement_id(self, value: str):
        Validator.validate(value, str)
        self.__unit_measurement_id = value
        
    @property
    def transfer_date(self) -> datetime:
        return self.__transfer_date
    
    @transfer_date.setter
    def transfer_date(self, value: datetime):
        Validator.validate(value, datetime)
        self.__transfer_date = value
        
    @property
    def comment(self) -> str:
        return self.__comment
    
    @comment.setter
    def comment(self, value: str):
        Validator.validate(value, str)
        self.__comment = value
    
    @staticmethod
    def from_dict(data: dict) -> 'TransferNomenclatureDto':
        """Создать DTO из словаря с использованием setattr"""
        dto = TransferNomenclatureDto()
        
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
        if 'transfer_date' in data and data['transfer_date']:
            try:
                dto.transfer_date = datetime.fromisoformat(data['transfer_date'])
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
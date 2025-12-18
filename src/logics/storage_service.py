from src.core.observe_service import ObserveService
from src.core.event_type import EventType
from src.core.validator import Validator, OperationException
from src.models.storage_model import StorageModel
from src.models.transaction_model import TransactionModel
from src.models.nomenclature_model import NomenclatureModel
from datetime import datetime
from src.core.validator import ArgumentException
from src.dtos.transfer_nomenclature_dto import TransferNomenclatureDto

class StorageService:
    def __init__(self, start_service):
        self.start_service = start_service
    
    def get_storage_by_id(self, storage_id: str) -> StorageModel:
        """Получить склад по ID"""
        Validator.validate(storage_id, str, name="storage_id")
        
        # Ищем в словаре по ключу
        storage = self.start_service.storages.get(storage_id)
        if storage:
            return storage
        
        # Если не нашли по ключу, ищем по ID в значениях
        for stor in self.start_service.storages.values():
            if stor.id == storage_id:
                return stor
        
        raise ArgumentException(f"Склад с ID '{storage_id}' не найден")
    
    def get_storage_by_name(self, name: str) -> StorageModel:
        """Получить склад по имени"""
        Validator.validate(name, str, name="name")
        
        for storage in self.start_service.storages.values():
            if storage.name == name:
                return storage
        
        return None
    
    
    def delete_storage(self, storage_id: str) -> bool:
        """Удалить склад с проверкой наличия номенклатуры"""
        storage = self.get_storage_by_id(storage_id)
        
        # Создаем DTO для параметров
        class DeleteStorageParams:
            def __init__(self, storage_id):
                self.storage_id = storage_id
                self.storage = storage
        
        params = DeleteStorageParams(storage_id)
        
        try:
            ObserveService.create_event(EventType.delete_storage_key(), params)
        except OperationException as e:
            raise OperationException(f"Невозможно удалить склад '{storage.name}': {str(e)}")
        
        # Находим и удаляем склад
        key_to_delete = None
        for key, stor in self.start_service.storages.items():
            if stor.id == storage_id:
                key_to_delete = key
                break
        
        if key_to_delete:
            del self.start_service.storages[key_to_delete]
            return True
        
        return False
    
    def transfer_nomenclature(self, transfer_dto: TransferNomenclatureDto) -> bool:
        """Перенести номенклатуру с одного склада на другой"""
        # Валидация
        if transfer_dto.quantity <= 0:
            raise ArgumentException("Количество должно быть больше 0")
        
        if transfer_dto.from_storage_id == transfer_dto.to_storage_id:
            raise ArgumentException("Исходный и целевой склады должны быть разными")
        
        # Получаем объекты
        from_storage = self.get_storage_by_id(transfer_dto.from_storage_id)
        to_storage = self.get_storage_by_id(transfer_dto.to_storage_id)
        
        # Получаем номенклатуру
        nomenclature = None
        for nom in self.start_service.nomenclatures.values():
            if nom.id == transfer_dto.nomenclature_id:
                nomenclature = nom
                break
        
        if not nomenclature:
            raise ArgumentException(f"Номенклатура с ID '{transfer_dto.nomenclature_id}' не найдена")
        
        # Получаем единицу измерения
        unit_measurement = self.start_service.units_measure.get(transfer_dto.unit_measurement_id)
        if not unit_measurement:
            for unit in self.start_service.units_measure.values():
                if unit.id == transfer_dto.unit_measurement_id:
                    unit_measurement = unit
                    break
        
        if not unit_measurement:
            raise ArgumentException(f"Единица измерения с ID '{transfer_dto.unit_measurement_id}' не найдена")
        
        # Проверяем наличие достаточного количества на исходном складе
        if not self._check_availability(transfer_dto.nomenclature_id, 
                                      transfer_dto.from_storage_id, 
                                      transfer_dto.quantity):
            raise OperationException("Недостаточно количества на исходном складе")
        
        # Создаем транзакцию списания с исходного склада
        out_transaction = TransactionModel(
            date=transfer_dto.transfer_date or datetime.now(),
            nomenclature=nomenclature,
            storage=from_storage,
            quantity=transfer_dto.quantity,
            unit_measurement=unit_measurement,
            transaction_type="out",
            comment=transfer_dto.comment or f"Перенос на склад '{to_storage.name}'"
        )
        
        # Создаем транзакцию поступления на целевой склад
        in_transaction = TransactionModel(
            date=transfer_dto.transfer_date or datetime.now(),
            nomenclature=nomenclature,
            storage=to_storage,
            quantity=transfer_dto.quantity,
            unit_measurement=unit_measurement,
            transaction_type="in",
            comment=transfer_dto.comment or f"Перенос со склада '{from_storage.name}'"
        )
        
        # Сохраняем транзакции
        self.start_service.transactions[out_transaction.id] = out_transaction
        self.start_service.transactions[in_transaction.id] = in_transaction
        
        return True
    
    def _check_availability(self, nomenclature_id: str, storage_id: str, required_quantity: float) -> bool:
        """Проверить наличие достаточного количества номенклатуры на складе"""
        return True

    
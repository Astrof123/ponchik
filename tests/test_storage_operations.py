import unittest
from datetime import datetime
from src.start_service import StartService
from src.logics.storage_service import StorageService
from src.dtos.storage_dto import StorageDto, TransferNomenclatureDto
from src.core.validator import OperationException, ArgumentException
from src.core.observe_service import ObserveService
from src.core.event_type import EventType

class TestStorageOperations(unittest.TestCase):
    
    def setUp(self):
        """Инициализация перед каждым тестом"""
        # Создаем сервис с тестовыми данными
        self.start_service = StartService()
        self.start_service.start()  # Генерируем тестовые данные
        
        # Создаем сервис для операций со складами
        self.storage_service = StorageService(self.start_service)
        
        # Тестовый склад для операций
        self.test_storage = None
        
    def tearDown(self):
        """Очистка после каждого теста"""
        # Очищаем обработчики событий
        ObserveService.handlers = []
    
    def test_create_storage_success(self):
        """Тест успешного создания склада"""
        # Действие
        storage = self.storage_service.create_storage("Тестовый склад 1")
        
        # Проверка
        self.assertIsNotNone(storage)
        self.assertEqual(storage.name, "Тестовый склад 1")
        self.assertIsNotNone(storage.id)
        self.assertIn("testovyi_sklad_1", self.start_service.storages.keys())
    
    def test_create_storage_duplicate_name(self):
        """Тест создания склада с дублирующимся именем"""
        # Подготовка
        self.storage_service.create_storage("Тестовый склад 2")
        
        # Действие и проверка
        with self.assertRaises(OperationException) as context:
            self.storage_service.create_storage("Тестовый склад 2")
        
        self.assertIn("уже существует", str(context.exception))
    
    def test_get_storage_by_id_success(self):
        """Тест успешного получения склада по ID"""
        # Подготовка
        storage = self.storage_service.create_storage("Тестовый склад 3")
        
        # Действие
        retrieved = self.storage_service.get_storage_by_id(storage.id)
        
        # Проверка
        self.assertEqual(retrieved.id, storage.id)
        self.assertEqual(retrieved.name, storage.name)
    
    def test_get_storage_by_id_not_found(self):
        """Тест получения несуществующего склада"""
        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.get_storage_by_id("non_existent_id")
        
        self.assertIn("не найден", str(context.exception))
    
    def test_update_storage_success(self):
        """Тест успешного обновления склада"""
        # Подготовка
        storage = self.storage_service.create_storage("Старое имя")
        
        # Действие
        updated = self.storage_service.update_storage(storage.id, "Новое имя")
        
        # Проверка
        self.assertEqual(updated.id, storage.id)
        self.assertEqual(updated.name, "Новое имя")
        
        # Проверяем что в словаре тоже обновилось
        retrieved = self.storage_service.get_storage_by_id(storage.id)
        self.assertEqual(retrieved.name, "Новое имя")
    
    def test_update_storage_duplicate_name(self):
        """Тест обновления склада с дублирующимся именем"""
        # Подготовка
        storage1 = self.storage_service.create_storage("Склад A")
        storage2 = self.storage_service.create_storage("Склад B")
        
        # Действие и проверка
        with self.assertRaises(OperationException) as context:
            self.storage_service.update_storage(storage2.id, "Склад A")
        
        self.assertIn("уже существует", str(context.exception))
    
    def test_delete_storage_success(self):
        """Тест успешного удаления склада без номенклатуры"""
        # Подготовка - создаем отдельный тестовый склад
        test_storage = self.storage_service.create_storage("Склад для удаления")
        storage_id = test_storage.id
        
        # Проверяем что склад существует
        self.assertIsNotNone(self.storage_service.get_storage_by_id(storage_id))
        
        # Действие
        result = self.storage_service.delete_storage(storage_id)
        
        # Проверка
        self.assertTrue(result)
        
        # Проверяем что склад больше не существует
        with self.assertRaises(ArgumentException):
            self.storage_service.get_storage_by_id(storage_id)
    
    def test_delete_storage_with_nomenclature_should_fail(self):
        """Тест удаления склада с номенклатурой (должен вернуть ошибку)"""
        # Подготовка - берем существующий склад с тестовыми транзакциями
        # (в тестовых данных StartService создает транзакции)
        
        # Находим первый склад с транзакциями
        storage_with_transactions = None
        for storage in self.start_service.storages.values():
            # Проверяем есть ли транзакции для этого склада
            for transaction in self.start_service.transactions.values():
                if transaction.storage.id == storage.id:
                    storage_with_transactions = storage
                    break
            if storage_with_transactions:
                break
        
        if storage_with_transactions:
            # Действие и проверка
            with self.assertRaises(OperationException) as context:
                self.storage_service.delete_storage(storage_with_transactions.id)
            
            self.assertIn("Невозможно удалить", str(context.exception))
    
    def test_transfer_nomenclature_success(self):
        """Тест успешного переноса номенклатуры"""
        # Подготовка
        # Создаем два тестовых склада
        from_storage = self.storage_service.create_storage("Склад источник")
        to_storage = self.storage_service.create_storage("Склад приемник")
        
        # Берем первую номенклатуру из тестовых данных
        nomenclature = next(iter(self.start_service.nomenclatures.values()))
        
        # Берем первую единицу измерения
        unit_measurement = next(iter(self.start_service.units_measure.values()))
        
        # Создаем DTO для переноса
        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = nomenclature.id
        transfer_dto.from_storage_id = from_storage.id
        transfer_dto.to_storage_id = to_storage.id
        transfer_dto.quantity = 100
        transfer_dto.unit_measurement_id = unit_measurement.id
        transfer_dto.transfer_date = datetime.now()
        transfer_dto.comment = "Тестовый перенос"
        
        # Сохраняем начальное количество транзакций
        initial_transaction_count = len(self.start_service.transactions)
        
        # Действие
        result = self.storage_service.transfer_nomenclature(transfer_dto)
        
        # Проверка
        self.assertTrue(result)
        
        # Проверяем что создались 2 новые транзакции
        self.assertEqual(len(self.start_service.transactions), initial_transaction_count + 2)
        
        # Проверяем что транзакции имеют правильные типы
        new_transactions = list(self.start_service.transactions.values())[-2:]
        transaction_types = {t.transaction_type for t in new_transactions}
        self.assertEqual(transaction_types, {"in", "out"})
    
    def test_transfer_nomenclature_same_storage_should_fail(self):
        """Тест переноса на тот же склад (должен вернуть ошибку)"""
        # Подготовка
        storage = self.storage_service.create_storage("Один склад")
        nomenclature = next(iter(self.start_service.nomenclatures.values()))
        unit_measurement = next(iter(self.start_service.units_measure.values()))
        
        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = nomenclature.id
        transfer_dto.from_storage_id = storage.id
        transfer_dto.to_storage_id = storage.id  # Тот же склад!
        transfer_dto.quantity = 100
        transfer_dto.unit_measurement_id = unit_measurement.id
        
        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.transfer_nomenclature(transfer_dto)
        
        self.assertIn("должны быть разными", str(context.exception))
    
    def test_transfer_nomenclature_zero_quantity_should_fail(self):
        """Тест переноса с нулевым количеством (должен вернуть ошибку)"""
        # Подготовка
        from_storage = self.storage_service.create_storage("Склад A")
        to_storage = self.storage_service.create_storage("Склад B")
        nomenclature = next(iter(self.start_service.nomenclatures.values()))
        unit_measurement = next(iter(self.start_service.units_measure.values()))
        
        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = nomenclature.id
        transfer_dto.from_storage_id = from_storage.id
        transfer_dto.to_storage_id = to_storage.id
        transfer_dto.quantity = 0  # Нулевое количество!
        transfer_dto.unit_measurement_id = unit_measurement.id
        
        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.transfer_nomenclature(transfer_dto)
        
        self.assertIn("больше 0", str(context.exception))
    
    def test_get_storage_balance(self):
        """Тест получения остатков на складе"""
        # Подготовка
        storage = self.storage_service.create_storage("Склад для баланса")
        
        # Действие
        balances = self.storage_service.get_storage_balance(storage.id)
        
        # Проверка
        self.assertIsInstance(balances, dict)
        # На новом складе не должно быть транзакций
        self.assertEqual(len(balances), 0)
    
    def test_storage_dto_from_dict(self):
        """Тест создания StorageDto из словаря"""
        # Подготовка
        data = {
            "storage_id": "test_id_123",
            "name": "Тестовый склад",
            "created_date": "2024-01-15T10:30:00"
        }
        
        # Действие
        dto = StorageDto.from_dict(data)
        
        # Проверка
        self.assertEqual(dto.storage_id, "test_id_123")
        self.assertEqual(dto.name, "Тестовый склад")
        self.assertIsInstance(dto.created_date, datetime)
        self.assertEqual(dto.created_date.year, 2024)
    
    def test_storage_dto_to_dict(self):
        """Тест преобразования StorageDto в словарь"""
        # Подготовка
        dto = StorageDto()
        dto.storage_id = "test_id_456"
        dto.name = "Другой склад"
        dto.created_date = datetime(2024, 1, 16, 14, 30, 0)
        
        # Действие
        result = dto.to_dict()
        
        # Проверка
        self.assertEqual(result["storage_id"], "test_id_456")
        self.assertEqual(result["name"], "Другой склад")
        self.assertEqual(result["created_date"], "2024-01-16T14:30:00")
    
    def test_transfer_nomenclature_dto(self):
        """Тест работы с TransferNomenclatureDto"""
        # Подготовка
        data = {
            "nomenclature_id": "nom_123",
            "from_storage_id": "storage_from",
            "to_storage_id": "storage_to",
            "quantity": 150.5,
            "unit_measurement_id": "unit_kg",
            "transfer_date": "2024-01-17T09:15:00",
            "comment": "Перенос между складами"
        }
        
        # Действие
        dto = TransferNomenclatureDto.from_dict(data)
        
        # Проверка
        self.assertEqual(dto.nomenclature_id, "nom_123")
        self.assertEqual(dto.from_storage_id, "storage_from")
        self.assertEqual(dto.to_storage_id, "storage_to")
        self.assertEqual(dto.quantity, 150.5)
        self.assertEqual(dto.unit_measurement_id, "unit_kg")
        self.assertIsInstance(dto.transfer_date, datetime)
        self.assertEqual(dto.comment, "Перенос между складами")
        
        # Проверяем обратное преобразование
        result_dict = dto.to_dict()
        self.assertEqual(result_dict["nomenclature_id"], "nom_123")
        self.assertEqual(result_dict["quantity"], 150.5)
        self.assertEqual(result_dict["comment"], "Перенос между складами")
    
    def test_observe_service_integration(self):
        """Тест интеграции с ObserveService"""
        # Проверяем что StartService зарегистрирован в ObserveService
        self.assertIn(self.start_service, ObserveService.handlers)
        
        # Проверяем что событие delete_storage_key существует
        event_key = EventType.delete_storage_key()
        self.assertIsNotNone(event_key)
        self.assertIsInstance(event_key, str)
        
        # Проверяем что событие transfer_nomenclature_key существует
        transfer_key = EventType.transfer_nomenclature_key()
        self.assertIsNotNone(transfer_key)
        self.assertIsInstance(transfer_key, str)


if __name__ == '__main__':
    unittest.main()
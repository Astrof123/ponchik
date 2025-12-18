# file name: test_storage_operations.py
import unittest
from datetime import datetime
from src.start_service import StartService
from src.logics.storage_service import StorageService
from src.dtos.storage_dto import StorageDto
from src.dtos.transfer_nomenclature_dto import TransferNomenclatureDto
from src.core.validator import OperationException, ArgumentException
from src.core.observe_service import ObserveService
from src.core.event_type import EventType
from src.models.storage_model import StorageModel


class TestStorageOperations(unittest.TestCase):

    def setUp(self):
        """Инициализация перед каждым тестом"""
        # Создаем сервис с тестовыми данными
        self.start_service = StartService()
        self.start_service.start()  # Генерируем тестовые данные

        # Создаем сервис для операций со складами
        self.storage_service = StorageService(self.start_service)

        # Получаем тестовые склады из StartService
        self.existing_storages = list(self.start_service.storages.values())

        # Тестовый склад для операций (первый из существующих)
        self.test_storage = self.existing_storages[0] if self.existing_storages else None

    def tearDown(self):
        """Очистка после каждого теста"""
        # Очищаем обработчики событий
        ObserveService.handlers = []

    def test_get_storage_by_id_success(self):
        """Тест успешного получения склада по ID"""
        # Подготовка - берем существующий склад
        existing_storage = self.test_storage

        # Действие
        retrieved = self.storage_service.get_storage_by_id(existing_storage.id)

        # Проверка
        self.assertEqual(retrieved.id, existing_storage.id)
        self.assertEqual(retrieved.name, existing_storage.name)

    def test_get_storage_by_id_not_found(self):
        """Тест получения несуществующего склада"""
        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.get_storage_by_id("non_existent_id_123456")

        self.assertIn("не найден", str(context.exception))

    def test_get_storage_by_name(self):
        """Тест получения склада по имени"""
        # Подготовка - берем существующий склад
        existing_storage = self.test_storage

        # Действие
        retrieved = self.storage_service.get_storage_by_name(existing_storage.name)

        # Проверка
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.id, existing_storage.id)
        self.assertEqual(retrieved.name, existing_storage.name)

    def test_get_storage_by_name_not_found(self):
        """Тест получения склада по несуществующему имени"""
        # Действие
        retrieved = self.storage_service.get_storage_by_name("Несуществующее имя склада 12345")

        # Проверка
        self.assertIsNone(retrieved)

    def test_delete_storage_success(self):
        """Тест успешного удаления склада без номенклатуры"""
        # Подготовка - создаем новый склад напрямую через StorageModel
        # и добавляем его в словарь
        new_storage = StorageModel("Временный склад для удаления")

        # Генерируем уникальный ключ для добавления в словарь
        import re
        key = "temp_storage_for_deletion"

        # Добавляем склад в данные
        self.start_service.storages[key] = new_storage
        storage_id = new_storage.id

        # Проверяем что склад существует
        self.assertIsNotNone(self.storage_service.get_storage_by_id(storage_id))

        # Проверяем что у этого склада нет транзакций
        has_transactions = False
        for transaction in self.start_service.transactions.values():
            if transaction.storage.id == storage_id:
                has_transactions = True
                break

        # Если есть транзакции, удаляем их для этого теста
        if has_transactions:
            # Находим и удаляем транзакции для этого склада
            keys_to_remove = []
            for key, transaction in self.start_service.transactions.items():
                if transaction.storage.id == storage_id:
                    keys_to_remove.append(key)

            for key in keys_to_remove:
                del self.start_service.transactions[key]

        # Действие
        result = self.storage_service.delete_storage(storage_id)

        # Проверка
        self.assertTrue(result)

        # Проверяем что склад больше не существует
        with self.assertRaises(ArgumentException):
            self.storage_service.get_storage_by_id(storage_id)

    def test_delete_storage_with_nomenclature_should_fail(self):
        """Тест удаления склада с номенклатурой (должен вернуть ошибку)"""
        # Подготовка - находим склад с транзакциями
        storage_with_transactions = None

        for storage in self.start_service.storages.values():
            # Проверяем есть ли транзакции для этого склада
            for transaction in self.start_service.transactions.values():
                if transaction.storage.id == storage.id:
                    storage_with_transactions = storage
                    break
            if storage_with_transactions:
                break

        self.assertIsNotNone(storage_with_transactions, "Должен быть хотя бы один склад с транзакциями")

        # Действие и проверка
        with self.assertRaises(OperationException) as context:
            self.storage_service.delete_storage(storage_with_transactions.id)

        self.assertIn("Невозможно удалить", str(context.exception))

    def test_transfer_nomenclature_success(self):
        """Тест успешного переноса номенклатуры"""
        # Подготовка
        # Создаем два тестовых склада напрямую через StorageModel
        from_storage = StorageModel("Склад источник")
        to_storage = StorageModel("Склад приемник")

        # Добавляем их в данные
        self.start_service.storages["from_storage_test"] = from_storage
        self.start_service.storages["to_storage_test"] = to_storage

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

        # Проверяем что транзакции ссылаются на правильные склады
        for transaction in new_transactions:
            if transaction.transaction_type == "out":
                self.assertEqual(transaction.storage.id, from_storage.id)
            else:  # "in"
                self.assertEqual(transaction.storage.id, to_storage.id)

    def test_transfer_nomenclature_same_storage_should_fail(self):
        """Тест переноса на тот же склад (должен вернуть ошибку)"""
        # Подготовка
        # Создаем склад напрямую
        storage = StorageModel("Тестовый склад")
        self.start_service.storages["test_same_storage"] = storage

        # Берем номенклатуру и единицу измерения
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
        from_storage = StorageModel("Склад A")
        to_storage = StorageModel("Склад B")
        self.start_service.storages["storage_a_test"] = from_storage
        self.start_service.storages["storage_b_test"] = to_storage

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

    def test_transfer_nomenclature_negative_quantity_should_fail(self):
        """Тест переноса с отрицательным количеством (должен вернуть ошибку)"""
        # Подготовка
        from_storage = StorageModel("Склад A")
        to_storage = StorageModel("Склад B")
        self.start_service.storages["storage_a_neg"] = from_storage
        self.start_service.storages["storage_b_neg"] = to_storage

        nomenclature = next(iter(self.start_service.nomenclatures.values()))
        unit_measurement = next(iter(self.start_service.units_measure.values()))

        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = nomenclature.id
        transfer_dto.from_storage_id = from_storage.id
        transfer_dto.to_storage_id = to_storage.id
        transfer_dto.quantity = -50  # Отрицательное количество!
        transfer_dto.unit_measurement_id = unit_measurement.id

        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.transfer_nomenclature(transfer_dto)

        self.assertIn("больше 0", str(context.exception))

    def test_transfer_nomenclature_nomenclature_not_found(self):
        """Тест переноса несуществующей номенклатуры"""
        # Подготовка
        from_storage = StorageModel("Склад X")
        to_storage = StorageModel("Склад Y")
        self.start_service.storages["storage_x"] = from_storage
        self.start_service.storages["storage_y"] = to_storage

        unit_measurement = next(iter(self.start_service.units_measure.values()))

        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = "non_existent_nomenclature_id_123"
        transfer_dto.from_storage_id = from_storage.id
        transfer_dto.to_storage_id = to_storage.id
        transfer_dto.quantity = 100
        transfer_dto.unit_measurement_id = unit_measurement.id

        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.transfer_nomenclature(transfer_dto)

        self.assertIn("не найдена", str(context.exception))

    def test_transfer_nomenclature_unit_not_found(self):
        """Тест переноса с несуществующей единицей измерения"""
        # Подготовка
        from_storage = StorageModel("Склад M")
        to_storage = StorageModel("Склад N")
        self.start_service.storages["storage_m"] = from_storage
        self.start_service.storages["storage_n"] = to_storage

        nomenclature = next(iter(self.start_service.nomenclatures.values()))

        transfer_dto = TransferNomenclatureDto()
        transfer_dto.nomenclature_id = nomenclature.id
        transfer_dto.from_storage_id = from_storage.id
        transfer_dto.to_storage_id = to_storage.id
        transfer_dto.quantity = 100
        transfer_dto.unit_measurement_id = "non_existent_unit_id_456"

        # Действие и проверка
        with self.assertRaises(ArgumentException) as context:
            self.storage_service.transfer_nomenclature(transfer_dto)

        self.assertIn("не найдена", str(context.exception))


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






if __name__ == '__main__':
    unittest.main()
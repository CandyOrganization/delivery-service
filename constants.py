"""Constants shared across services."""

COORDINATOR_ONLY_ERROR = "Доступно только логисту-координатору"
DRIVER_ONLY_ERROR = "Доступно только водителю"
INSUFFICIENT_RIGHTS_ERROR = "Недостаточно прав для просмотра груза"

CARGO_NOT_FOUND_ERROR = "Груз не найден"
CARGO_ALREADY_HANDLED_ERROR = "Груз не найден или уже обработан"
DRIVER_NOT_SELECTED_ERROR = "Не выбран водитель"
VEHICLE_NOT_SELECTED_ERROR = "Не выбрано транспортное средство"
DRIVER_NOT_FOUND_ERROR = "Водитель не найден"
DRIVER_BUSY_ERROR = "Водитель уже занят на другом рейсе"
VEHICLE_NOT_FOUND_ERROR = "Транспортное средство не найдено"
VEHICLE_NOT_DRIVER_ERROR = "ТС не закреплено за выбранным водителем"
VEHICLE_BUSY_ERROR = "Транспортное средство уже занято на рейсе"

REGISTRATION_MISSING_ERROR = "Укажите регистрационный номер"
CAPACITY_INVALID_ERROR = "Укажите вместимость больше нуля"
REGISTRATION_EXISTS_ERROR = "ТС с таким номером уже зарегистрировано"
EMPLOYEE_NOT_FOUND_ERROR = "Сотрудник не найден в вашей компании"
NOT_A_DRIVER_ERROR = "Сотрудник не является водителем"
VEHICLE_MODEL_NOT_FOUND_ERROR = "Модель ТС не найдена"
VEHICLE_CREATE_FAILED_ERROR = "Не удалось создать ТС"

CARGO_CREATE_FAILED_ERROR = "Не удалось создать груз"
NO_ORDER_ERROR = "У груза нет заказа, статус заказа не изменён"
ORDER_SYNC_WARNING = (
    "Водитель назначен, но заказ не переведён в Shipped: order-service недоступен"
)

AVAILABLE_SINCE_FORMAT = "%d.%m.%Y, %H:%M"
MIN_PAGE = 1
MIN_PAGE_SIZE = 1
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20

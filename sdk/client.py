import requests
from typing import Dict, Any, List, Optional


class FeatureFlagsClient:
    """Клиент для работы с Feature Flags API"""
    
    def __init__(self, api_key: str, base_url: str = "http://localhost:8001"):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
    
    def evaluate(self, flags: List[str], user_attributes: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Оценивает значения feature flags для пользователя
        
        Args:
            flags: Список названий флагов для оценки
            user_attributes: Атрибуты пользователя для таргетинга
            
        Returns:
            Словарь с результатами оценки флагов
        """
        if user_attributes is None:
            user_attributes = {}
        
        response = requests.post(
            f"{self.base_url}/evaluate",
            json={
                "api_key": self.api_key,
                "flags": flags,
                "user_attributes": user_attributes
            }
        )
        
        if response.status_code == 200:
            return response.json()["flags"]
        else:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
    
    def get_flag(self, flag_name: str, user_attributes: Optional[Dict[str, Any]] = None) -> Any:
        """
        Получает значение одного флага
        
        Args:
            flag_name: Название флага
            user_attributes: Атрибуты пользователя
            
        Returns:
            Значение флага
        """
        result = self.evaluate([flag_name], user_attributes)
        return result.get(flag_name)
    
    def get_all_flags(self) -> Dict[str, Dict[str, Any]]:
        """
        Получает информацию о всех активных флагах
        
        Returns:
            Словарь с информацией о флагах
        """
        response = requests.get(f"{self.base_url}/flags/{self.api_key}")
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
    
    def is_enabled(self, flag_name: str, user_attributes: Optional[Dict[str, Any]] = None) -> bool:
        """
        Проверяет, включен ли булевый флаг
        
        Args:
            flag_name: Название флага
            user_attributes: Атрибуты пользователя
            
        Returns:
            True если флаг включен, False иначе
        """
        value = self.get_flag(flag_name, user_attributes)
        return bool(value)


# Пример использования
if __name__ == "__main__":
    # Инициализация клиента
    client = FeatureFlagsClient("your-api-key-here")
    
    # Примеры использования
    user_attrs = {
        "user_id": "12345",
        "country": "RU",
        "plan": "premium"
    }
    
    # Получение одного флага
    new_ui_enabled = client.is_enabled("new_ui", user_attrs)
    print(f"New UI enabled: {new_ui_enabled}")
    
    # Получение нескольких флагов
    flags = client.evaluate(["new_ui", "beta_features", "dark_mode"], user_attrs)
    print(f"Flags: {flags}")
    
    # Получение всех флагов
    all_flags = client.get_all_flags()
    print(f"All flags: {all_flags}")

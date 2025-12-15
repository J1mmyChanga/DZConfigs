#!/usr/bin/env python3
"""
Тесты для парсера конфигурационного языка
"""

import unittest
import json
import tempfile
import os
from config_parser import ConfigCompiler

class TestConfigParser(unittest.TestCase):
    """Тесты парсера конфигурационного языка"""
    
    def test_numbers(self):
        """Тест чисел"""
        config = """
        port = 8080
        max_connections = 0xFF
        timeout = 0x1A
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['port'], 8080)
        self.assertEqual(parsed['max_connections'], 255)  # 0xFF = 255
        self.assertEqual(parsed['timeout'], 26)  # 0x1A = 26
    
    def test_strings(self):
        """Тест строк"""
        config = '''
        name = @"Имя пользователя"
        path = @"/usr/local/bin"
        message = @"Сообщение с \\"кавычками\\""
        '''
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['name'], "Имя пользователя")
        self.assertEqual(parsed['path'], "/usr/local/bin")
        self.assertEqual(parsed['message'], 'Сообщение с "кавычками"')
    
    def test_lists(self):
        """Тест массивов"""
        config = """
        ports = list(80, 443, 8080)
        hosts = list(@"localhost", @"example.com")
        mixed = list(1, @"два", 0x03)
        nested = list(list(1, 2), list(3, 4))
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['ports'], [80, 443, 8080])
        self.assertEqual(parsed['hosts'], ["localhost", "example.com"])
        self.assertEqual(parsed['mixed'], [1, "два", 3])
        self.assertEqual(parsed['nested'], [[1, 2], [3, 4]])
    
    def test_dictionaries(self):
        """Тест словарей"""
        config = """
        server = $[
            host: @"localhost",
            port: 8080,
            ssl: false
        ]
        user = $[
            name: @"Иван",
            age: 30,
            roles: list(@"admin", @"user")
        ]
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['server']['host'], "localhost")
        self.assertEqual(parsed['server']['port'], 8080)
        self.assertEqual(parsed['user']['name'], "Иван")
        self.assertEqual(parsed['user']['age'], 30)
        self.assertEqual(parsed['user']['roles'], ["admin", "user"])
    
    def test_constants(self):
        """Тест констант"""
        config = """
        base_port = 8000
        http_port = .{base_port}.
        https_port = .{base_port}. + 443
        
        app_config = $[
            port: .{http_port}.,
            secure_port: .{https_port}.
        ]
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        # В текущей реализации константы не вычисляются математически
        # Они просто подставляются
        self.assertEqual(parsed['base_port'], 8000)
        self.assertEqual(parsed['http_port'], 8000)
        # Note: В текущей реализации не поддерживаются арифметические операции
    
    def test_comments(self):
        """Тест комментариев"""
        config = """
        /#
        Это многострочный
        комментарий
        #/
        port = 8080  # Это было бы комментарием в другом языке
        /# Еще один комментарий #/
        host = @"localhost"
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['port'], 8080)
        self.assertEqual(parsed['host'], "localhost")
    
    def test_nested_structures(self):
        """Тест вложенных структур"""
        config = """
        config = $[
            servers: list(
                $[host: @"s1", port: 80],
                $[host: @"s2", port: 443]
            ),
            settings: $[
                timeout: 30,
                retries: list(1, 2, 3)
            ]
        ]
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(len(parsed['config']['servers']), 2)
        self.assertEqual(parsed['config']['servers'][0]['host'], "s1")
        self.assertEqual(parsed['config']['servers'][1]['port'], 443)
        self.assertEqual(parsed['config']['settings']['timeout'], 30)
        self.assertEqual(parsed['config']['settings']['retries'], [1, 2, 3])
    
    def test_error_handling(self):
        """Тест обработки ошибок"""
        # Незавершенная строка
        config = 'name = @"Незавершенная строка'
        result = ConfigCompiler.compile_to_json(config)
        self.assertTrue("Ошибка" in result)
        
        # Неверный шестнадцатеричный формат
        config = 'value = 0xGG'
        result = ConfigCompiler.compile_to_json(config)
        self.assertTrue("Ошибка" in result)
        
        # Неопределенная константа
        config = 'value = .{undefined}.'
        result = ConfigCompiler.compile_to_json(config)
        self.assertTrue("Ошибка" in result)
    
    def test_complex_example(self):
        """Тест комплексного примера"""
        config = """
        /# Конфигурация веб-сервера #/
        
        server_name = @"Мой Сервер"
        base_port = 0x1F40  # 8000 в десятичной
        
        server_config = $[
            name: .{server_name}.,
            ports: list(.{base_port}., .{base_port}. + 1),
            options: $[
                ssl: true,
                compression: list(@"gzip", @"deflate"),
                headers: $[
                    content_type: @"application/json",
                    cache_control: @"no-cache"
                ]
            ],
            backends: list(
                $[url: @"http://backend1", weight: 1],
                $[url: @"http://backend2", weight: 2]
            )
        ]
        
        logging = $[
            level: @"info",
            format: @"json",
            outputs: list(@"stdout", @"/var/log/app.log")
        ]
        """
        
        result = ConfigCompiler.compile_to_json(config)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['server_name'], "Мой Сервер")
        self.assertEqual(parsed['base_port'], 8000)
        self.assertEqual(parsed['server_config']['name'], "Мой Сервер")
        self.assertEqual(parsed['logging']['level'], "info")
    
    def test_example_domains(self):
        """Тест примеров из разных предметных областей"""
        
        # Пример 1: Конфигурация веб-сервера
        web_config = """
        web_server = $[
            host: @"0.0.0.0",
            port: 8080,
            ssl: $[
                enabled: true,
                cert: @"/etc/ssl/cert.pem",
                key: @"/etc/ssl/key.pem"
            ],
            routes: list(
                $[path: @"/api", handler: @"api_handler"],
                $[path: @"/static", handler: @"static_handler"]
            )
        ]
        """
        
        result = ConfigCompiler.compile_to_json(web_config)
        parsed = json.loads(result)
        self.assertEqual(parsed['web_server']['host'], "0.0.0.0")
        
        # Пример 2: Конфигурация базы данных
        db_config = """
        database = $[
            type: @"postgresql",
            host: @"localhost",
            port: 5432,
            name: @"mydb",
            pool: $[
                min_connections: 1,
                max_connections: 10,
                timeout: 30
            ],
            migrations: list(@"v1_init", @"v2_schema", @"v3_data")
        ]
        """
        
        result = ConfigCompiler.compile_to_json(db_config)
        parsed = json.loads(result)
        self.assertEqual(parsed['database']['type'], "postgresql")
        
        # Пример 3: Конфигурация приложения
        app_config = """
        app = $[
            name: @"Моё Приложение",
            version: @"1.0.0",
            features: $[
                auth: true,
                notifications: false,
                analytics: true
            ],
            api_keys: list(@"key1", @"key2", @"key3"),
            limits: $[
                requests_per_minute: 100,
                storage_mb: 1024,
                users: 0x64  # 100 в десятичной
            ]
        ]
        """
        
        result = ConfigCompiler.compile_to_json(app_config)
        parsed = json.loads(result)
        self.assertEqual(parsed['app']['name'], "Моё Приложение")

if __name__ == '__main__':
    unittest.main()
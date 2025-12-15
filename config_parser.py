import sys
import json
import argparse
import re
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum

class TokenType(Enum):
    """Типы токенов"""
    IDENTIFIER = "IDENTIFIER"
    NUMBER = "NUMBER"
    STRING = "STRING"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACKET = "LBRACKET"
    RBRACKET = "RBRACKET"
    COMMA = "COMMA"
    COLON = "COLON"
    EQUALS = "EQUALS"
    DOT = "DOT"
    LIST_KW = "LIST_KW"
    DOLLAR = "DOLLAR"
    EOF = "EOF"

@dataclass
class Token:
    """Токен лексического анализа"""
    type: TokenType
    value: Any
    line: int
    column: int

class Lexer:
    """Лексический анализатор"""
    
    KEYWORDS = {
        'list': TokenType.LIST_KW,
    }
    
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1
        self.current_char = self.text[0] if text else None
    
    def error(self, message: str):
        """Генерация ошибки"""
        raise SyntaxError(f"Ошибка в строке {self.line}, столбце {self.column}: {message}")
    
    def advance(self):
        """Переход к следующему символу"""
        if self.current_char == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
            
        self.pos += 1
        if self.pos < len(self.text):
            self.current_char = self.text[self.pos]
        else:
            self.current_char = None
    
    def skip_whitespace(self):
        """Пропуск пробельных символов"""
        while self.current_char is not None and self.current_char.isspace():
            self.advance()
    
    def skip_multiline_comment(self):
        """Пропуск многострочных комментариев"""
        self.advance()  # пропускаем '/'
        if self.current_char != '#':
            self.error("Ожидается '#' после '/' для комментария")
        self.advance()  # пропускаем '#'
        
        while self.current_char is not None:
            if self.current_char == '#':
                self.advance()
                if self.current_char == '/':
                    self.advance()
                    return
            self.advance()
        
        self.error("Незавершенный многострочный комментарий")
    
    def read_number(self) -> Token:
        """Чтение числа (десятичное или шестнадцатеричное)"""
        start_pos = self.pos
        start_line = self.line
        start_column = self.column
        
        # Шестнадцатеричное число
        if self.current_char == '0' and self.pos + 1 < len(self.text):
            next_char = self.text[self.pos + 1]
            if next_char.lower() == 'x':
                self.advance()  # пропускаем '0'
                self.advance()  # пропускаем 'x'
                hex_digits = []
                while (self.current_char is not None and 
                       (self.current_char.isdigit() or 
                        'a' <= self.current_char.lower() <= 'f')):
                    hex_digits.append(self.current_char)
                    self.advance()
                
                if not hex_digits:
                    self.error("Ожидались шестнадцатеричные цифры после 0x")
                
                hex_str = ''.join(hex_digits)
                try:
                    value = int(hex_str, 16)
                except ValueError:
                    self.error(f"Неверный шестнадцатеричный формат: {hex_str}")
                
                return Token(TokenType.NUMBER, value, start_line, start_column)
        
        # Десятичное число
        digits = []
        while self.current_char is not None and self.current_char.isdigit():
            digits.append(self.current_char)
            self.advance()
        
        if not digits:
            self.error("Ожидалось число")
        
        return Token(TokenType.NUMBER, int(''.join(digits)), start_line, start_column)
    
    def read_string(self) -> Token:
        """Чтение строки формата @\"строка\""""
        start_line = self.line
        start_column = self.column
        
        self.advance()  # пропускаем '@'
        if self.current_char != '"':
            self.error("Ожидается '\"' после '@'")
        self.advance()  # пропускаем '"'
        
        chars = []
        while self.current_char is not None:
            if self.current_char == '"':
                self.advance()
                return Token(TokenType.STRING, ''.join(chars), start_line, start_column)
            elif self.current_char == '\\':
                self.advance()
                if self.current_char is None:
                    self.error("Незавершенная escape-последовательность")
                escape_chars = {
                    'n': '\n',
                    't': '\t',
                    'r': '\r',
                    '"': '"',
                    '\\': '\\'
                }
                chars.append(escape_chars.get(self.current_char, self.current_char))
                self.advance()
            else:
                chars.append(self.current_char)
                self.advance()
        
        self.error("Незавершенная строка")
    
    def read_identifier(self) -> Token:
        """Чтение идентификатора"""
        start_pos = self.pos
        start_line = self.line
        start_column = self.column
        
        chars = []
        while (self.current_char is not None and 
               (self.current_char.isalnum() or self.current_char == '_')):
            chars.append(self.current_char)
            self.advance()
        
        identifier = ''.join(chars)
        token_type = self.KEYWORDS.get(identifier, TokenType.IDENTIFIER)
        
        return Token(token_type, identifier, start_line, start_column)
    
    def get_next_token(self) -> Token:
        """Получение следующего токена"""
        while self.current_char is not None:
            # Пропуск пробелов
            if self.current_char.isspace():
                self.skip_whitespace()
                continue
            
            # Многострочные комментарии
            if self.current_char == '/' and self.pos + 1 < len(self.text):
                if self.text[self.pos + 1] == '#':
                    self.skip_multiline_comment()
                    continue
            
            # Числа
            if self.current_char.isdigit():
                return self.read_number()
            
            # Строки
            if self.current_char == '@':
                return self.read_string()
            
            # Идентификаторы
            if self.current_char.isalpha() or self.current_char == '_':
                return self.read_identifier()
            
            # Символы
            if self.current_char == '(':
                token = Token(TokenType.LPAREN, '(', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == ')':
                token = Token(TokenType.RPAREN, ')', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == '[':
                token = Token(TokenType.LBRACKET, '[', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == ']':
                token = Token(TokenType.RBRACKET, ']', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == ',':
                token = Token(TokenType.COMMA, ',', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == ':':
                token = Token(TokenType.COLON, ':', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == '=':
                token = Token(TokenType.EQUALS, '=', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == '.':
                token = Token(TokenType.DOT, '.', self.line, self.column)
                self.advance()
                return token
            elif self.current_char == '$':
                token = Token(TokenType.DOLLAR, '$', self.line, self.column)
                self.advance()
                return token
            else:
                self.error(f"Неизвестный символ: '{self.current_char}'")
        
        return Token(TokenType.EOF, None, self.line, self.column)

class Parser:
    """Синтаксический анализатор"""
    
    def __init__(self, lexer: Lexer):
        self.lexer = lexer
        self.current_token = self.lexer.get_next_token()
        self.constants: Dict[str, Any] = {}
    
    def error(self, message: str):
        """Генерация ошибки синтаксического анализа"""
        raise SyntaxError(f"Ошибка синтаксиса в строке {self.current_token.line}: {message}")
    
    def eat(self, token_type: TokenType):
        """Проверка и потребление токена"""
        if self.current_token.type == token_type:
            self.current_token = self.lexer.get_next_token()
        else:
            self.error(f"Ожидался {token_type}, получен {self.current_token.type}")
    
    def parse_value(self) -> Any:
        """Разбор значения"""
        token = self.current_token
        
        if token.type == TokenType.NUMBER:
            self.eat(TokenType.NUMBER)
            return token.value
        
        elif token.type == TokenType.STRING:
            self.eat(TokenType.STRING)
            return token.value
        
        elif token.type == TokenType.DOT:
            return self.parse_constant_reference()
        
        elif token.type == TokenType.LIST_KW:
            return self.parse_list()
        
        elif token.type == TokenType.DOLLAR:
            return self.parse_dictionary()
        
        else:
            self.error(f"Неожиданный токен при разборе значения: {token.type}")
    
    def parse_constant_reference(self) -> Any:
        """Разбор ссылки на константу: .{имя}."""
        self.eat(TokenType.DOT)  # пропускаем первую точку
        
        if self.current_token.type != TokenType.LBRACKET:
            self.error("Ожидается '[' после '.' в ссылке на константу")
        
        self.eat(TokenType.LBRACKET)  # пропускаем '['
        
        if self.current_token.type != TokenType.IDENTIFIER:
            self.error("Ожидается имя константы")
        
        constant_name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        if self.current_token.type != TokenType.RBRACKET:
            self.error("Ожидается ']' после имени константы")
        
        self.eat(TokenType.RBRACKET)  # пропускаем ']'
        
        if self.current_token.type != TokenType.DOT:
            self.error("Ожидается '.' после ']' в ссылке на константу")
        
        self.eat(TokenType.DOT)  # пропускаем последнюю точку
        
        if constant_name not in self.constants:
            self.error(f"Неопределенная константа: {constant_name}")
        
        return self.constants[constant_name]
    
    def parse_list(self) -> List[Any]:
        """Разбор массива: list(значение, значение, ...)"""
        self.eat(TokenType.LIST_KW)  # пропускаем 'list'
        
        if self.current_token.type != TokenType.LPAREN:
            self.error("Ожидается '(' после 'list'")
        
        self.eat(TokenType.LPAREN)  # пропускаем '('
        
        elements = []
        if self.current_token.type != TokenType.RPAREN:
            # Разбор первого элемента
            elements.append(self.parse_value())
            
            # Разбор остальных элементов
            while self.current_token.type == TokenType.COMMA:
                self.eat(TokenType.COMMA)
                elements.append(self.parse_value())
        
        if self.current_token.type != TokenType.RPAREN:
            self.error("Ожидается ')' после элементов списка")
        
        self.eat(TokenType.RPAREN)  # пропускаем ')'
        
        return elements
    
    def parse_dictionary(self) -> Dict[str, Any]:
        """Разбор словаря: $[имя: значение, ...]"""
        self.eat(TokenType.DOLLAR)  # пропускаем '$'
        
        if self.current_token.type != TokenType.LBRACKET:
            self.error("Ожидается '[' после '$'")
        
        self.eat(TokenType.LBRACKET)  # пропускаем '['
        
        items = {}
        if self.current_token.type != TokenType.RBRACKET:
            # Разбор первой пары ключ-значение
            if self.current_token.type != TokenType.IDENTIFIER:
                self.error("Ожидается имя для элемента словаря")
            
            key = self.current_token.value
            self.eat(TokenType.IDENTIFIER)
            
            if self.current_token.type != TokenType.COLON:
                self.error("Ожидается ':' после имени")
            
            self.eat(TokenType.COLON)
            value = self.parse_value()
            items[key] = value
            
            # Разбор остальных пар
            while self.current_token.type == TokenType.COMMA:
                self.eat(TokenType.COMMA)
                
                if self.current_token.type != TokenType.IDENTIFIER:
                    self.error("Ожидается имя для элемента словаря")
                
                key = self.current_token.value
                self.eat(TokenType.IDENTIFIER)
                
                if self.current_token.type != TokenType.COLON:
                    self.error("Ожидается ':' после имени")
                
                self.eat(TokenType.COLON)
                value = self.parse_value()
                items[key] = value
        
        if self.current_token.type != TokenType.RBRACKET:
            self.error("Ожидается ']' после элементов словаря")
        
        self.eat(TokenType.RBRACKET)  # пропускаем ']'
        
        return items
    
    def parse_constant_declaration(self) -> None:
        """Разбор объявления константы: имя = значение"""
        if self.current_token.type != TokenType.IDENTIFIER:
            self.error("Ожидается имя константы")
        
        name = self.current_token.value
        self.eat(TokenType.IDENTIFIER)
        
        if self.current_token.type != TokenType.EQUALS:
            self.error("Ожидается '=' после имени константы")
        
        self.eat(TokenType.EQUALS)
        value = self.parse_value()
        
        self.constants[name] = value
    
    def parse(self) -> Dict[str, Any]:
        """Основной метод разбора"""
        result = {}
        
        while self.current_token.type != TokenType.EOF:
            if self.current_token.type == TokenType.IDENTIFIER:
                # Это может быть начало константы или элемент словаря
                # Сохраняем позицию для отката
                saved_pos = self.lexer.pos
                saved_line = self.lexer.line
                saved_column = self.lexer.column
                saved_token = self.current_token
                
                try:
                    # Пробуем разобрать как объявление константы
                    self.parse_constant_declaration()
                    continue
                except SyntaxError:
                    # Откатываемся и пробуем разобрать как элемент верхнего уровня
                    self.lexer.pos = saved_pos
                    self.lexer.line = saved_line
                    self.lexer.column = saved_column
                    self.current_token = saved_token
                
                # Разбираем как элемент словаря верхнего уровня
                key = self.current_token.value
                self.eat(TokenType.IDENTIFIER)
                
                if self.current_token.type != TokenType.COLON:
                    self.error("Ожидается ':' для элемента верхнего уровня или '=' для константы")
                
                self.eat(TokenType.COLON)
                value = self.parse_value()
                result[key] = value
            
            elif self.current_token.type == TokenType.DOLLAR:
                # Словарь верхнего уровня
                dict_value = self.parse_dictionary()
                # Для словаря верхнего уровня нужен ключ
                self.error("Словарь верхнего уровня должен иметь имя")
            
            else:
                self.error(f"Неожиданный токен верхнего уровня: {self.current_token.type}")
        
        return result

class ConfigCompiler:
    """Компилятор конфигурационного языка в JSON"""
    
    @staticmethod
    def compile_to_json(input_text: str) -> str:
        """Преобразование входного текста в JSON"""
        lexer = Lexer(input_text)
        parser = Parser(lexer)
        
        try:
            result = parser.parse()
            return json.dumps(result, ensure_ascii=False, indent=2)
        except SyntaxError as e:
            return f"Ошибка компиляции: {str(e)}"

def main():
    """Основная функция программы"""
    parser = argparse.ArgumentParser(
        description='Компилятор учебного конфигурационного языка в JSON'
    )
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='Путь к выходному JSON файлу'
    )
    
    args = parser.parse_args()
    
    # Чтение из стандартного ввода
    try:
        input_text = sys.stdin.read()
    except Exception as e:
        print(f"Ошибка чтения ввода: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Компиляция в JSON
    json_output = ConfigCompiler.compile_to_json(input_text)
    
    # Запись в файл
    try:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(json_output)
        print(f"Конфигурация успешно скомпилирована в {args.output}")
    except Exception as e:
        print(f"Ошибка записи в файл: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
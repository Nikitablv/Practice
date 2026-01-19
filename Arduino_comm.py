# -*- coding: utf-8 -*-

import threading
import serial
import time
from threading import Thread, Event
import queue
import logging

class ArduinoPointsReader:
    """
    Класс для чтения N точек с Arduino и распределения по каналам e1, e2, e3
    Формат: одно число на строку
    """
    
    def __init__(self, baudrate=9600, timeout=1):
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_port = None
        self.is_connected = False
        self.is_running = False
        self.data_queue = queue.Queue()
        self.stop_event = Event()
        self.read_thread = None
        self.port_name = "COM3"
        
        # Параметры для сбора точек
        self.points_per_channel = 10  # По умолчанию 10 точек на канал
        self.total_points_needed = 30  # 10 × 3 канала
        self.is_collecting = False
        self.collected_points = []  # Сырые точки с Arduino
        self.processed_data = []  # Обработанные данные
        
        # Синхронизация
        self.collection_complete = Event()
        self.points_lock = threading.Lock()
        
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger('ArduinoPointsReader')
    
    def connect(self, port=None, baudrate=None):
        """Подключение к Arduino"""
        if baudrate:
            self.baudrate = baudrate
        
        if not port:
            port = self.port_name
        
        try:
            self.serial_port = serial.Serial(
                port=port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS
            )
            
            self.serial_port.reset_input_buffer()
            
            self.is_connected = True
            self.logger.info(f"✓ Подключено к {port} на {self.baudrate} бод")
            
            return True
            
        except serial.SerialException as e:
            self.logger.error(f"Ошибка: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Ошибка: {e}")
            return False
    
    def set_points_per_channel(self, points):
        """
        Устанавливает количество точек на канал
        points: сколько точек считывать для e1, e2, e3
        """
        if points < 5:
            points = 5
        elif points > 1000:  # Максимум 1000 точек на канал
            points = 1000
        
        self.points_per_channel = points
        self.total_points_needed = points * 3
        self.logger.info(f"Установлено {points} точек на канал (всего {self.total_points_needed})")
    
    def start_collection(self, points_per_channel):
        """
        Начинает сбор заданного количества точек
        """
        if not self.is_connected:
            self.logger.error("Arduino не подключена")
            return False
        
        self.set_points_per_channel(points_per_channel)
        
        # Сбрасываем состояние
        with self.points_lock:
            self.collected_points = []
            self.processed_data = []
        self.collection_complete.clear()
        
        # Запускаем поток сбора
        self.is_collecting = True
        self.stop_event.clear()
        
        self.read_thread = Thread(target=self._collect_points_loop, daemon=True)
        self.read_thread.start()
        
        self.logger.info(f"Начат сбор {self.total_points_needed} точек...")
        return True
    
    def _collect_points_loop(self):
        """
        Цикл сбора точек с Arduino
        """
        points_collected = 0
        
        try:
            while (self.is_collecting and 
                   points_collected < self.total_points_needed and 
                   not self.stop_event.is_set()):
                
                if self.serial_port and self.serial_port.is_open:
                    # Читаем строку
                    line_bytes = self.serial_port.readline()
                    
                    if line_bytes:
                        try:
                            line = line_bytes.decode('utf-8', errors='ignore').strip()
                            
                            if line:  # Пропускаем пустые строки
                                try:
                                    value = float(line)
                                    
                                    with self.points_lock:
                                        self.collected_points.append(value)
                                    
                                    points_collected += 1
                                    self.logger.debug(f"Точка {points_collected}/{self.total_points_needed}: {value}")
                                    
                                    # Обновляем прогресс в очереди
                                    progress = {
                                        'type': 'progress',
                                        'current': points_collected,
                                        'total': self.total_points_needed,
                                        'value': value
                                    }
                                    self.data_queue.put(progress)
                                    
                                except ValueError:
                                    self.logger.debug(f"Не число: {line}")
                        
                        except UnicodeDecodeError:
                            self.logger.debug(f"Бинарные данные: {line_bytes.hex()}")
                
                time.sleep(0.01)
            
            # Сбор завершен
            if points_collected >= self.total_points_needed:
                self._process_collected_points()
                self.collection_complete.set()
                self.logger.info(f"✓ Сбор завершен: {points_collected} точек")
            else:
                self.logger.warning(f"Сбор прерван: собрано {points_collected}/{self.total_points_needed}")
            
            self.is_collecting = False
            
        except Exception as e:
            self.logger.error(f"Ошибка в цикле сбора: {e}")
            self.is_collecting = False
    
    def _process_collected_points(self):
        """
        Обработка собранных точек: распределение по каналам e1, e2, e3
        """
        with self.points_lock:
            if len(self.collected_points) < self.total_points_needed:
                self.logger.warning(f"Недостаточно точек: {len(self.collected_points)}/{self.total_points_needed}")
                return
            
            # Распределяем точки по каналам
            n = self.points_per_channel
            
            # e1: первые N точек
            e1_points = self.collected_points[0:n]
            
            # e2: следующие N точек
            e2_points = self.collected_points[n:2*n]
            
            # e3: последние N точек
            e3_points = self.collected_points[2*n:3*n]
            
            # Создаем структуру данных
            self.processed_data = []
            
            for i in range(n):
                # Временная метка
                timestamp = time.strftime("%H:%M:%S")
                if i > 0:
                    # Добавляем миллисекунды для различия
                    timestamp = f"{timestamp}.{i:03d}"
                
                record = {
                    'timestamp': timestamp,
                    'e1': e1_points[i] if i < len(e1_points) else 0,
                    'e2': e2_points[i] if i < len(e2_points) else 0,
                    'e3': e3_points[i] if i < len(e3_points) else 0
                }
                self.processed_data.append(record)
            
            # Отправляем результат в очередь
            result = {
                'type': 'complete',
                'data': self.processed_data,
                'points_per_channel': self.points_per_channel,
                'total_points': len(self.collected_points)
            }
            self.data_queue.put(result)
            
            self.logger.info(f"Обработано {len(self.processed_data)} записей")
    
    def stop_collection(self):
        """Остановка сбора"""
        self.is_collecting = False
        self.stop_event.set()
        
        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=2)
            self.logger.info("Сбор остановлен")
    
    def wait_for_collection(self, timeout=30):
        """
        Ожидание завершения сбора
        Returns: список данных или None если таймаут
        """
        if self.collection_complete.wait(timeout=timeout):
            return self.processed_data
        else:
            self.logger.warning("Таймаут ожидания сбора")
            return None
    
    def read_data(self, timeout=0.1):
        """
        Чтение данных из очереди
        Возвращает прогресс или результат
        """
        try:
            return self.data_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_collected_data(self):
        """Получение собранных данных"""
        with self.points_lock:
            return self.processed_data.copy()
    
    def get_raw_points(self):
        """Получение сырых точек"""
        with self.points_lock:
            return self.collected_points.copy()
    
    def disconnect(self):
        """Отключение"""
        self.stop_collection()
        
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.close()
                self.logger.info("Отключено")
            except:
                pass
        
        self.is_connected = False
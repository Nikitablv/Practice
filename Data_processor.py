# -*- coding: utf-8 -*-

import numpy as np
from collections import deque

class DataProcessor:
    # Применяет медианный фильтр к данным для удаления выбросов
    @staticmethod
    def median_filter(data, window_size=5):
        if window_size % 2 == 0:
            window_size += 1  # Делаем нечетным
        
        if window_size > len(data):
            window_size = len(data) if len(data) % 2 == 1 else len(data) - 1
        
        half_window = window_size // 2
        filtered = []
        
        for i in range(len(data)):
            # Определяем границы окна
            start = max(0, i - half_window)
            end = min(len(data), i + half_window + 1)
            
            # Извлекаем данные в окне
            window_data = data[start:end]
            
            # Находим медиану
            median = np.median(window_data)
            filtered.append(median)
        
        return filtered
    
    # Создает ядро для сглаживания
    @staticmethod
    def create_kernel(window_size, kernel_type='triangular'):
        if window_size % 2 == 0:
            window_size += 1
        
        if kernel_type == 'uniform':
            # Прямоугольное ядро (все веса равны)
            kernel = np.ones(window_size) / window_size
        
        elif kernel_type == 'triangular':
            # Треугольное ядро
            center = window_size // 2
            kernel = np.array([1 - abs(i - center) / (center + 1) 
                              for i in range(window_size)])
            kernel = kernel / np.sum(kernel)  # Нормализуем
        
        elif kernel_type == 'gaussian':
            # Гауссово ядро
            center = window_size // 2
            sigma = window_size / 4  # Стандартное отклонение
            kernel = np.array([np.exp(-0.5 * ((i - center) / sigma) ** 2) 
                              for i in range(window_size)])
            kernel = kernel / np.sum(kernel)  # Нормализуем
        
        else:
            raise ValueError(f"Неизвестный тип ядра: {kernel_type}")
        
        return kernel
    
    # Применяет скользящее среднее с заданным ядром
    @staticmethod
    def moving_average(data, window_size=5, kernel_type='triangular'):
        if window_size > len(data):
            window_size = len(data) if len(data) % 2 == 1 else len(data) - 1
        
        if window_size < 3:
            return data.copy()
        
        kernel = DataProcessor.create_kernel(window_size, kernel_type)
        half_window = len(kernel) // 2
        
        smoothed = []
        
        for i in range(len(data)):
            # Определяем границы окна с учетом ядра
            start = max(0, i - half_window)
            end = min(len(data), i + half_window + 1)
            
            # Извлекаем данные в окне
            window_data = data[start:end]
            
            # Определяем, какую часть ядра использовать
            kernel_start = half_window - (i - start)
            kernel_end = kernel_start + len(window_data)
            used_kernel = kernel[kernel_start:kernel_end]
            
            # Нормализуем используемую часть ядра
            used_kernel = used_kernel / np.sum(used_kernel)
            
            # Вычисляем взвешенную сумму
            smoothed_value = np.sum(window_data * used_kernel)
            smoothed.append(smoothed_value)
        
        return smoothed
    
    # Вычисляет среднее значение по выбранным каналам
    @staticmethod
    def calculate_average(data_dict, selected_channels):
        if not selected_channels:
            raise ValueError("Не выбран ни один канал!")
        
        # Проверяем, что все выбранные каналы существуют
        for ch in selected_channels:
            if ch not in data_dict:
                raise ValueError(f"Канал {ch} не найден в данных")
        
        # Проверяем одинаковую длину всех каналов
        lengths = [len(data_dict[ch]) for ch in selected_channels]
        if len(set(lengths)) > 1:
            raise ValueError("Каналы имеют разную длину!")
        
        n = lengths[0]
        averages = []
        
        for i in range(n):
            # Суммируем значения выбранных каналов
            sum_values = sum(data_dict[ch][i] for ch in selected_channels)
            avg = sum_values / len(selected_channels)
            averages.append(avg)
        
        return averages
    
    # Основная функция обработки данных
    @staticmethod
    def process_data(raw_data, selected_channels=None, 
                    median_window=5, smooth_window=10, 
                    kernel_type='triangular'):
        if selected_channels is None:
            selected_channels = ['e1', 'e2']
        
        # 1. Извлекаем исходные данные по всем каналам
        original = {
            'e1': [d['e1'] for d in raw_data],
            'e2': [d['e2'] for d in raw_data],
            'e3': [d['e3'] for d in raw_data]
        }
        
        # 2. Применяем медианный фильтр к каждому каналу
        cleaned = {}
        for channel in ['e1', 'e2', 'e3']:
            cleaned[channel] = DataProcessor.median_filter(
                original[channel], median_window
            )
        
        # 3. Вычисляем среднее по выбранным каналам (из ОЧИЩЕННЫХ данных)
        average_values = DataProcessor.calculate_average(
            cleaned, selected_channels
        )
        
        # 4. Сглаживаем средние значения
        smoothed = DataProcessor.moving_average(
            average_values, smooth_window, kernel_type
        )
        
        # 5. Подготавливаем данные для графиков
        timestamps = [d['timestamp'] for d in raw_data]
        
        return {
            'timestamps': timestamps,
            'original': original,      # для графика 1
            'cleaned': cleaned,        # для графика 2
            'average': average_values, # промежуточные данные
            'smoothed': smoothed,      # для графика 3
            'selected_channels': selected_channels,
            'params': {
                'median_window': median_window,
                'smooth_window': smooth_window,
                'kernel_type': kernel_type
            }
        }
    
    @staticmethod
    def get_statistics(data_dict):
        """
        Возвращает статистику по данным
        
        Args:
            data_dict: словарь с данными по каналам
        
        Returns:
            dict: статистика для каждого канала
        """
        stats = {}
        
        for channel, values in data_dict.items():
            if not values:
                stats[channel] = {
                    'min': None, 'max': None, 'mean': None,
                    'median': None, 'std': None
                }
                continue
            
            stats[channel] = {
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'mean': float(np.mean(values)),
                'median': float(np.median(values)),
                'std': float(np.std(values)) if len(values) > 1 else 0.0
            }
        
        return stats
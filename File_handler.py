import csv
import json
from datetime import datetime
import os
from tkinter import filedialog, messagebox

class FileHandler:
    @staticmethod
    def save_to_csv(data, filename=None):
        if not data:
            messagebox.showwarning("Нет данных", "Нет данных для сохранения!")
            return None
        
        if filename is None:
            # Открываем диалоговое окно сохранения
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[
                    ("CSV файлы", "*.csv"),
                    ("Все файлы", "*.*")
                ],
                title="Сохранить данные как..."
            )
            
            if not filename:  # Пользователь нажал "Отмена"
                return None
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                # Определяем заголовки
                fieldnames = ['timestamp', 'e1', 'e2', 'e3']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Записываем заголовок
                writer.writeheader()
                
                # Записываем данные
                for record in data:
                    writer.writerow(record)
            
            messagebox.showinfo("Успех", f"Данные сохранены в файл:\n{filename}")
            return filename
            
        except PermissionError:
            messagebox.showerror("Ошибка", "Нет прав на запись в файл!")
            return None
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл:\n{str(e)}")
            return None
    
    @staticmethod
    def load_from_csv(filename=None):
        if filename is None:
            # Открываем диалоговое окно выбора файла
            filename = filedialog.askopenfilename(
                filetypes=[
                    ("CSV файлы", "*.csv"),
                    ("Все файлы", "*.*")
                ],
                title="Выберите файл с данными..."
            )
            
            if not filename:  # Пользователь нажал "Отмена"
                return None
        
        try:
            data = []
            with open(filename, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                
                # Проверяем наличие нужных столбцов
                required_columns = ['timestamp', 'e1', 'e2', 'e3']
                if not all(col in reader.fieldnames for col in required_columns):
                    messagebox.showerror(
                        "Ошибка", 
                        "Файл не содержит все необходимые столбцы!\n"
                        f"Нужны: {', '.join(required_columns)}"
                    )
                    return None
                
                # Читаем данные
                for row in reader:
                    # Преобразуем числовые значения
                    try:
                        processed_row = {
                            'timestamp': row['timestamp'],
                            'e1': float(row['e1']),
                            'e2': float(row['e2']),
                            'e3': float(row['e3'])
                        }
                        data.append(processed_row)
                    except ValueError as e:
                        print(f"Ошибка преобразования данных в строке: {row}. {e}")
                        # Продолжаем чтение, пропуская ошибочные строки
            
            if not data:
                messagebox.showwarning("Пустой файл", "Файл не содержит данных!")
                return None
                
            messagebox.showinfo("Успех", f"Загружено {len(data)} записей из файла:\n{filename}")
            return data
            
        except FileNotFoundError:
            messagebox.showerror("Ошибка", "Файл не найден!")
            return None
        except PermissionError:
            messagebox.showerror("Ошибка", "Нет прав на чтение файла!")
            return None
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить файл:\n{str(e)}")
            return None
    
    @staticmethod
    def get_data_info(data):
        """
        Возвращает информацию о данных в удобном формате
        
        Args:
            data: список словарей с данными
        
        Returns:
            str: информация о данных
        """
        if not data:
            return "Нет данных"
        
        first_time = data[0]['timestamp']
        last_time = data[-1]['timestamp']
        count = len(data)
        
        # Статистика по значениям
        stats = {
            'e1': {'min': min(r['e1'] for r in data), 'max': max(r['e1'] for r in data)},
            'e2': {'min': min(r['e2'] for r in data), 'max': max(r['e2'] for r in data)},
            'e3': {'min': min(r['e3'] for r in data), 'max': max(r['e3'] for r in data)}
        }
        
        info = f"Данные: {count} записей\n"
        info += f"Период: {first_time} - {last_time}\n"
        info += f"e1: {stats['e1']['min']:.2f} - {stats['e1']['max']:.2f}\n"
        info += f"e2: {stats['e2']['min']:.2f} - {stats['e2']['max']:.2f}\n"
        info += f"e3: {stats['e3']['min']:.2f} - {stats['e3']['max']:.2f}"
        
        return info
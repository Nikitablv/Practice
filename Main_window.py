# -*- coding: utf-8 -*-
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import time
from File_handler import FileHandler  # Импортируем наш обработчик файлов
from Test import TestAnalysisWindow 

class MainWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Система сбора данных с Arduino")
        self.root.geometry("600x600")
        
        # Переменные для хранения данных
        self.data = []
        self.is_collecting = False
        self.current_values = {"e1": 0, "e2": 0, "e3": 0}
        
        from Arduino_comm import ArduinoPointsReader
        self.arduino = ArduinoPointsReader(baudrate=9600)
        
        # Переменные для сбора точек
        self.points_per_channel = 15  # По умолчанию
        self.collection_in_progress = False

        self.setup_ui()
        
    def setup_ui(self):
        # Верхняя панель с кнопками управления
        self.create_control_panel()

        # Панель с выбором количества точек и прогресс-баром
        self.create_connection_panel()
    
    # Создает панель с кнопками управления    
    def create_control_panel(self):
        control_frame = ttk.LabelFrame(self.root, text="Управление", padding=10)
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Первый ряд кнопок
        button_frame1 = ttk.Frame(control_frame)
        button_frame1.pack(fill=tk.X, pady=5)
        
        self.save_btn = ttk.Button(
            button_frame1, 
            text="Сохранить", 
            command=self.save_data,
            width=15
        )
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        self.open_btn = ttk.Button(
            button_frame1, 
            text="Открыть", 
            command=self.open_data,
            width=15
        )
        self.open_btn.pack(side=tk.LEFT, padx=5)
        
        self.analyze_btn = ttk.Button(
            button_frame1, 
            text="Анализировать", 
            command=self.analyze_data,
            width=15
        )
        self.analyze_btn.pack(side=tk.LEFT, padx=5)

        # Второй ряд кнопок
        button_frame2 = ttk.Frame(control_frame)
        button_frame2.pack(fill=tk.X, pady=5)
        
        self.start_btn = ttk.Button(
            button_frame2, 
            text="Начать сбор", 
            command=self.start_collection,
            width=15
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(
            button_frame2, 
            text="Закончить", 
            command=self.stop_collection,
            width=15,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
    
    # Создает панель с выбором количества точек на экперимент  
    def create_connection_panel(self):
        conn_frame = ttk.LabelFrame(self.root, text="Настройка сбора данных", padding=10)
        conn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Количество точек
        points_frame = ttk.Frame(conn_frame)
        points_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(points_frame, text="Точек на канал:").pack(side=tk.LEFT, padx=5)
        
        self.points_var = tk.StringVar(value="15")
        points_entry = ttk.Entry(points_frame, textvariable=self.points_var, width=10)
        points_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(points_frame, text="(e1, e2, e3 получат по N точек)").pack(side=tk.LEFT, padx=5)
        
        # Прогресс-бар для сбора
        self.progress_frame = ttk.LabelFrame(conn_frame, text="Прогресс сбора", padding=10)
        self.progress_frame.pack(fill=tk.X, pady=5)
        
        self.progress_label = ttk.Label(self.progress_frame, text="Готов к сбору")
        self.progress_label.pack()
        
        self.progress_bar = ttk.Progressbar(self.progress_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # Скрываем прогресс-бар изначально
        self.progress_frame.pack_forget()    
        
    # Начать сбор данных с Arduino
    def start_collection(self):     
        try:
            if self.arduino.connect("COM3"):
                # Получаем количество точек
                points = int(self.points_var.get())
                if points < 5 or points > 1000:
                    messagebox.showwarning("Ошибка", "Введите от 1 до 100 точек")
                    return
                
                self.points_per_channel = points
                
                # Очищаем предыдущие данные
                self.data = []
                
                # Показываем прогресс-бар
                self.progress_frame.pack(fill=tk.X, pady=5)
                self.progress_bar['maximum'] = points * 3
                self.progress_bar['value'] = 0
                
                # Обновляем интерфейс
                self.is_collecting = True
                self.collection_in_progress = True
                self.start_btn.config(state=tk.DISABLED)
                self.stop_btn.config(state=tk.NORMAL)

                
                # Запускаем сбор в отдельном потоке
                self.collection_thread = threading.Thread(
                    target=self._collection_worker, 
                    args=(points,),
                    daemon=True
                )
                self.collection_thread.start()
                
                # Запускаем обновление прогресса
                self.update_progress()
            
            else:
                messagebox.showwarning("Ошибка", "Arduino не подключена!")
                return
            
        except ValueError:
            messagebox.showwarning("Ошибка", "Введите число точек!")
    
    def _collection_worker(self, points):
        """Рабочий поток для сбора данных"""
        try:
            # Начинаем сбор
            self.arduino.start_collection(points)
            
            # Ждем завершения
            result = self.arduino.wait_for_collection(timeout=60)
            
            if result:
                # Сохраняем данные
                self.data = result
                
                # Обновляем счетчик
                self.counter_var.set(str(len(self.data)))
                
        except Exception as e:
            print(f"Ошибка в рабочем потоке: {e}")
    
    # Обновление прогресс-бара
    def update_progress(self):
        if self.collection_in_progress:
            # Читаем прогресс из Arduino
            data = self.arduino.read_data(timeout=0.1)
            
            if data:
                if data['type'] == 'progress':
                    # Обновляем прогресс-бар
                    current = data['current']
                    total = data['total']
                    
                    self.progress_bar['value'] = current
                    self.progress_label.config(
                        text=f"Собрано точек: {current}/{total}"
                    )
                    
                    # Обновляем скорость
                    if hasattr(self, 'last_progress_time'):
                        elapsed = time.time() - self.last_progress_time
                        if elapsed > 1:  # Раз в секунду
                            points_per_sec = (current - self.last_progress_value) / elapsed
                            self.speed_var.set(f"{points_per_sec:.1f} точек/сек")
                    
                    self.last_progress_time = time.time()
                    self.last_progress_value = current
                    
                elif data['type'] == 'complete':
                    # Сбор завершен
                    self.progress_bar['value'] = self.progress_bar['maximum']
                    self.progress_label.config(
                        text=f"Сбор завершен! Получено {len(data['data'])} записей"
                    )
                    self.collection_in_progress = False
            
            # Планируем следующее обновление
            if self.collection_in_progress:
                self.root.after(100, self.update_progress)
    
    # Остановить сбор данных
    def stop_collection(self):
        self.arduino.stop_collection()
        self.collection_in_progress = False
        
        self.is_collecting = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        # Скрываем прогресс-бар
        self.progress_frame.pack_forget()
        
        count = len(self.data)
    
    # Сохранить данные
    def save_data(self):
        if not self.data:
            messagebox.showwarning("Нет данных", "Нет данных для сохранения!")
            return
        
        # Используем FileHandler для сохранения
        FileHandler.save_to_csv(self.data)
    
    # Открыть данные из файла
    def open_data(self):
        # Используем FileHandler для загрузки
        loaded_data = FileHandler.load_from_csv()
        
        if loaded_data:
            # Обновляем интерфейс с новыми данными
            self.data = loaded_data            

     
    # Открыть окно анализа данных
    def analyze_data(self):
        if not self.data:
            messagebox.showwarning("Нет данных", "Нет данных для анализа!")
            return

        # Импортируем AnalysisWindow здесь, чтобы избежать циклических импортов
        try:
            from Analysis_window import AnalysisWindow
            # Создаем окно анализа
            analysis_win = AnalysisWindow(self.root, self.data)
        except ImportError as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить модуль анализа:\n{str(e)}")
        
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = MainWindow()
    app.run()

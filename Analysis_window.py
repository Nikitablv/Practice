# -*- coding: utf-8 -*-
# analysis_window.py

import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from matplotlib.widgets import Cursor
from Data_processor import DataProcessor

class AnalysisWindow:
    def __init__(self, parent, data):
        self.parent = parent
        self.data = data  # Список словарей с данными
        
        self.window = tk.Toplevel(parent)
        self.window.title("Анализ данных")
        self.window.geometry("1200x800")
        
        # Параметры обработки
        self.selected_channels = ['e1', 'e2']
        self.median_window = 5
        self.smooth_window = 10
        self.kernel_type = 'triangular'
        
        # ВАЖНО: Сначала обрабатываем данные!
        self.processed_data = self.process_data_immediately(data)
        
        self.setup_ui()

        # И строим графики
        # self.plot_initial_data()

    def process_data_immediately(self, data):
        """Обрабатывает данные сразу при создании окна"""
        from Data_processor import DataProcessor
        return DataProcessor.process_data(
            data,
            selected_channels=self.selected_channels,
            median_window=self.median_window,
            smooth_window=self.smooth_window,
            kernel_type=self.kernel_type
        )
        
    def setup_ui(self):
        # Основной контейнер
        main_container = ttk.Frame(self.window)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Левая панель настроек
        self.create_settings_panel(main_container)
        
        # Правая панель с графиками
        self.create_plots_panel(main_container)
    
    # Создает панель настроек обработки
    def create_settings_panel(self, parent):
        """Создает панель настроек обработки"""
        settings_frame = ttk.LabelFrame(parent, text="Настройки обработки", padding=15)
        settings_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Выбор каналов для усреднения
        ttk.Label(settings_frame, text="Выберите каналы для усреднения:", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        self.channel_vars = {}
        for channel in ['e1', 'e2', 'e3']:
            var = tk.BooleanVar(value=(channel in self.selected_channels))
            self.channel_vars[channel] = var
            
            cb = ttk.Checkbutton(
                settings_frame, 
                text=f"Канал {channel}", 
                variable=var
                # НЕ добавляем command пока
            )
            cb.pack(anchor=tk.W, pady=2)
        
        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        # Настройки медианного фильтра
        ttk.Label(settings_frame, text="Медианный фильтр:", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        ttk.Label(settings_frame, text="Размер окна:").pack(anchor=tk.W)
        self.median_slider = tk.Scale(
            settings_frame, 
            from_=3, to=21, 
            orient=tk.HORIZONTAL,
            resolution=2,
            length=200
            # НЕ добавляем command
        )
        self.median_slider.set(self.median_window)
        self.median_slider.pack(anchor=tk.W, pady=(0, 10))
        
        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        # Настройки сглаживания
        ttk.Label(settings_frame, text="Сглаживание:", 
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        ttk.Label(settings_frame, text="Размер окна:").pack(anchor=tk.W)
        self.smooth_slider = tk.Scale(
            settings_frame, 
            from_=3, to=31, 
            orient=tk.HORIZONTAL,
            resolution=2,
            length=200
            # НЕ добавляем command
        )
        self.smooth_slider.set(self.smooth_window)
        self.smooth_slider.pack(anchor=tk.W, pady=(0, 10))
        
        ttk.Label(settings_frame, text="Форма ядра:").pack(anchor=tk.W)
        self.kernel_var = tk.StringVar(value=self.kernel_type)
        kernel_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.kernel_var,
            values=['uniform', 'triangular', 'gaussian'],
            state='readonly',
            width=15
            # НЕ добавляем bind
        )
        kernel_combo.pack(anchor=tk.W, pady=(0, 10))
        
        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        # Кнопки
        button_frame = ttk.Frame(settings_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        # Основная кнопка обновления
        ttk.Button(
            button_frame,
            text="Обновить графики",
            command=self.update_plots,  # Новый метод
            width=20
        ).pack(pady=5)
        
        ttk.Button(
            button_frame,
            text="Экспорт данных",
            command=self.export_data,
            width=20
        ).pack(pady=5)
        
        # Информация о данных
        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        info_frame = ttk.LabelFrame(settings_frame, text="Информация", padding=10)
        info_frame.pack(fill=tk.X, pady=5)
        
        self.info_label = ttk.Label(info_frame, text="", justify=tk.LEFT)
        self.info_label.pack(anchor=tk.W)

    def update_plots(self):
        """Обновляет графики с текущими настройками"""
        # Собираем текущие настройки
        self.selected_channels = [
            ch for ch, var in self.channel_vars.items() if var.get()
        ]
        
        # Если ничего не выбрано, выбираем e1
        if not self.selected_channels:
            self.selected_channels = ['e1']
            self.channel_vars['e1'].set(True)
        
        self.median_window = self.median_slider.get()
        self.smooth_window = self.smooth_slider.get()
        self.kernel_type = self.kernel_var.get()
        
        # Перерисовываем графики
        self.process_and_plot()
        self.canvas.mpl_connect("motion_notify_event", self.on_hover_fixed)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def create_plots_panel(self, parent):
        """Исправленная версия с рабочими аннотациями"""
        plots_frame = ttk.Frame(parent)
        plots_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 1. Создаем графики
        self.fig = plt.figure(figsize=(10, 8))
        
        self.ax1 = self.fig.add_subplot(311)  # 3 строки, 1 столбец, позиция 1
        self.ax2 = self.fig.add_subplot(312)  # позиция 2
        self.ax3 = self.fig.add_subplot(313)  # позиция 3
        
        # 2. Сразу рисуем данные (ОЧЕНЬ ВАЖНО!)
        self.draw_initial_plots()
        
        # 3. Создаем аннотации ПОСЛЕ отрисовки данных
        self.create_annotations()
        
        # 4. Холст
        self.canvas = FigureCanvasTkAgg(self.fig, master=plots_frame)
        self.canvas.draw()
        
        # 5. Подключаем обработчик
        self.canvas.mpl_connect("motion_notify_event", self.on_hover_fixed)
        
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        return plots_frame

    def draw_initial_plots(self):
        """Рисует начальные данные на графиках"""
        if not hasattr(self, 'processed_data') or self.processed_data is None:
            return
        
        timestamps = self.processed_data['timestamps']
        x_indices = list(range(len(timestamps)))
        
        # График 1
        self.line1_e1, = self.ax1.plot(x_indices, self.processed_data['original']['e1'], 
                                      'b-', label='e1 (исходные)', alpha=0.7, linewidth=1)
        self.line1_e2, = self.ax1.plot(x_indices, self.processed_data['original']['e2'], 
                                      'g-', label='e2 (исходные)', alpha=0.7, linewidth=1)
        self.line1_e3, = self.ax1.plot(x_indices, self.processed_data['original']['e3'], 
                                      'r-', label='e3 (исходные)', alpha=0.7, linewidth=1)
        self.ax1.set_title("Исходные данные (с выбросами)")
        self.ax1.legend(loc='upper right', fontsize=8)
        self.ax1.grid(True, alpha=0.3)
        
        # График 2
        self.line2_e1, = self.ax2.plot(x_indices, self.processed_data['cleaned']['e1'], 
                                      'b-', label='e1 (очищенные)', alpha=0.7, linewidth=1)
        self.line2_e2, = self.ax2.plot(x_indices, self.processed_data['cleaned']['e2'], 
                                      'g-', label='e2 (очищенные)', alpha=0.7, linewidth=1)
        self.line2_e3, = self.ax2.plot(x_indices, self.processed_data['cleaned']['e3'], 
                                      'r-', label='e3 (очищенные)', alpha=0.7, linewidth=1)
        self.ax2.set_title("Данные после медианного фильтра")
        self.ax2.legend(loc='upper right', fontsize=8)
        self.ax2.grid(True, alpha=0.3)
        
        # График 3
        self.line3_smoothed, = self.ax3.plot(x_indices, self.processed_data['smoothed'], 
                                            'purple', label='Сглаженное', linewidth=2)
        self.line3_avg, = self.ax3.plot(x_indices, self.processed_data['average'], 
                                       'orange', label='Среднее', alpha=0.5, linestyle='--')
        self.ax3.set_title("Сглаженное среднее значение")
        self.ax3.legend(loc='upper right', fontsize=8)
        self.ax3.grid(True, alpha=0.3)
        
        # Настраиваем метки
        # 7. Настраиваем метки времени
        if len(timestamps) > 0:
            step = max(1, len(timestamps) // 10)
            visible_indices = x_indices[::step]
            visible_labels = [timestamps[i] for i in visible_indices]
            
            for ax in [self.ax1, self.ax2, self.ax3]:
                ax.set_xticks(visible_indices)
                ax.set_xticklabels(visible_labels, rotation=45, fontsize=8)
        
        self.fig.tight_layout()

    def create_annotations(self):
        """Создает аннотации для всех графиков"""
        # Аннотация для графика 1
        self.annot1 = self.ax1.annotate("",
            xy=(0, 0),
            xytext=(20, 20),
            textcoords="offset points",
            bbox=dict(boxstyle="round", facecolor="yellow", edgecolor="black", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="black"),
            fontsize=9,
            visible=False  # Начинаем скрытой
        )
        
        # Аннотация для графика 2
        self.annot2 = self.ax2.annotate("",
            xy=(0, 0),
            xytext=(20, 20),
            textcoords="offset points",
            bbox=dict(boxstyle="round", facecolor="lightgreen", edgecolor="green", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="green"),
            fontsize=9,
            visible=False
        )
        
        # Аннотация для графика 3
        self.annot3 = self.ax3.annotate("",
            xy=(0, 0),
            xytext=(20, 20),
            textcoords="offset points",
            bbox=dict(boxstyle="round", facecolor="lightblue", edgecolor="blue", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="blue"),
            fontsize=9,
            visible=False
        )
    
    def on_hover_tkinter(self, event):
        """Простой обработчик для Tkinter"""
        if not hasattr(self, 'processed_data') or self.processed_data is None:
            self.value_var.set("Данные не загружены")
            return
        
        if event.inaxes is None or event.xdata is None:
            self.value_var.set("Наведите курсор на график")
            return
        
        ax = event.inaxes
        x_index = int(event.xdata)
        n = len(self.processed_data['timestamps'])
        
        if x_index < 0 or x_index >= n:
            self.value_var.set("Курсор вне диапазона данных")
            return
        
        timestamp = self.processed_data['timestamps'][x_index]
        
        if ax == self.ax1:
            e1 = self.processed_data['original']['e1'][x_index]
            e2 = self.processed_data['original']['e2'][x_index]
            e3 = self.processed_data['original']['e3'][x_index]
            self.value_var.set(f"График 1 | t={timestamp} | e1={e1:.2f} e2={e2:.2f} e3={e3:.2f}")
            
        elif ax == self.ax2:
            e1 = self.processed_data['cleaned']['e1'][x_index]
            e2 = self.processed_data['cleaned']['e2'][x_index]
            e3 = self.processed_data['cleaned']['e3'][x_index]
            self.value_var.set(f"График 2 | t={timestamp} | e1={e1:.2f} e2={e2:.2f} e3={e3:.2f}")
            
        elif ax == self.ax3:
            smoothed = self.processed_data['smoothed'][x_index]
            avg = self.processed_data['average'][x_index]
            channels = '+'.join(self.selected_channels)
            self.value_var.set(f"График 3 | t={timestamp} | сглаж.={smoothed:.2f} средн.={avg:.2f} ({channels})")

    def on_hover_fixed(self, event):
        """Исправленный обработчик наведения"""
        # 1. Сначала скрываем все аннотации
        for annot in [self.annot1, self.annot2, self.annot3]:
            if hasattr(annot, 'set_visible'):
                annot.set_visible(False)
        
        # 2. Быстрая проверка условий
        if event.inaxes is None or event.xdata is None:
            self.current_values.set("Наведите курсор на график")
            self.canvas.draw_idle()
            return
        
        if not hasattr(self, 'processed_data') or self.processed_data is None:
            self.current_values.set("Данные не загружены")
            self.canvas.draw_idle()
            return
        
        # 3. Получаем индекс
        try:
            x_index = int(event.xdata)  # Преобразуем в целое
        except:
            self.current_values.set("Ошибка координат")
            self.canvas.draw_idle()
            return
        
        # 4. Проверяем границы
        n_points = len(self.processed_data['timestamps'])
        if x_index < 0 or x_index >= n_points:
            self.current_values.set(f"Индекс {x_index} вне диапазона [0, {n_points-1}]")
            self.canvas.draw_idle()
            return
        
        # 5. Определяем график и обрабатываем
        ax = event.inaxes
        timestamp = self.processed_data['timestamps'][x_index]
        
        if ax == self.ax1:
            self.handle_ax1_hover(x_index, timestamp, event)
        elif ax == self.ax2:
            self.handle_ax2_hover(x_index, timestamp, event)
        elif ax == self.ax3:
            self.handle_ax3_hover(x_index, timestamp, event)
        else:
            self.current_values.set("Неизвестный график")
        
        self.canvas.draw_idle()

    def handle_ax1_hover(self, idx, timestamp, event):
        """Обработка наведения на график 1"""
        e1 = self.processed_data['original']['e1'][idx]
        e2 = self.processed_data['original']['e2'][idx]
        e3 = self.processed_data['original']['e3'][idx]
        
        # Текст для аннотации
        text = f"Время: {timestamp}\ne1 = {e1:.2f}\ne2 = {e2:.2f}\ne3 = {e3:.2f}"
        
        # Определяем, на какую линию наведен курсор
        # Берем значение e1 для позиционирования
        y_pos = e1
        
        # Обновляем аннотацию
        self.annot1.xy = (idx, y_pos)
        self.annot1.set_text(text)
        self.annot1.set_visible(True)
        
        # Обновляем текстовое поле
        self.current_values.set(
            f"График 1 | t={timestamp} | e1={e1:.2f} | e2={e2:.2f} | e3={e3:.2f}"
        )
    
    def handle_ax2_hover(self, idx, timestamp, event):
        """Обработка наведения на график 2"""
        e1 = self.processed_data['cleaned']['e1'][idx]
        e2 = self.processed_data['cleaned']['e2'][idx]
        e3 = self.processed_data['cleaned']['e3'][idx]
        
        text = f"Время: {timestamp}\ne1 = {e1:.2f}\ne2 = {e2:.2f}\ne3 = {e3:.2f}"
        y_pos = e1
        
        self.annot2.xy = (idx, y_pos)
        self.annot2.set_text(text)
        self.annot2.set_visible(True)
        
        self.current_values.set(
            f"График 2 | t={timestamp} | e1={e1:.2f} | e2={e2:.2f} | e3={e3:.2f}"
        )
    
    def handle_ax3_hover(self, idx, timestamp, event):
        """Обработка наведения на график 3"""
        smoothed = self.processed_data['smoothed'][idx]
        avg = self.processed_data['average'][idx]
        channels = '+'.join(self.selected_channels)
        
        text = f"Время: {timestamp}\nСглаж.: {smoothed:.2f}\nСреднее: {avg:.2f}\n({channels})"
        y_pos = smoothed
        
        self.annot3.xy = (idx, y_pos)
        self.annot3.set_text(text)
        self.annot3.set_visible(True)
        
        self.current_values.set(
            f"График 3 | t={timestamp} | Сглаж.={smoothed:.2f} | Среднее={avg:.2f}"
        )

    def update_info_label(self, text):
        """Обновляет текстовую метку с информацией"""
        if hasattr(self, 'info_label'):
            self.info_label.config(text=text)
        
    # Экспортирует обработанные данные
    def export_data(self):
        if not self.processed_data:
            messagebox.showwarning("Нет данных", "Нет данных для экспорта!")
            return
        
        try:
            import csv
            from tkinter import filedialog
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")],
                title="Экспортировать обработанные данные"
            )
            
            if filename:
                with open(filename, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    
                    # Заголовок
                    header = ['timestamp', 'e1_original', 'e2_original', 'e3_original',
                             'e1_cleaned', 'e2_cleaned', 'e3_cleaned', 
                             'average', 'smoothed']
                    writer.writerow(header)
                    
                    # Данные
                    for i in range(len(self.processed_data['timestamps'])):
                        row = [
                            self.processed_data['timestamps'][i],
                            self.processed_data['original']['e1'][i],
                            self.processed_data['original']['e2'][i],
                            self.processed_data['original']['e3'][i],
                            self.processed_data['cleaned']['e1'][i],
                            self.processed_data['cleaned']['e2'][i],
                            self.processed_data['cleaned']['e3'][i],
                            self.processed_data['average'][i],
                            self.processed_data['smoothed'][i]
                        ]
                        writer.writerow(row)
                
                messagebox.showinfo("Успех", f"Данные экспортированы в:\n{filename}")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать данные:\n{str(e)}")

    def process_and_plot(self):
        """Основной метод обработки данных и построения графиков"""
        if not self.data:
            messagebox.showwarning("Нет данных", "Нет данных для анализа!")
            return
        
        try:
            # 1. Обрабатываем данные
            self.processed_data = DataProcessor.process_data(
                self.data,
                selected_channels=self.selected_channels,
                median_window=self.median_window,
                smooth_window=self.smooth_window,
                kernel_type=self.kernel_type
            )
            
            # 2. Очищаем графики
            self.ax1.clear()
            self.ax2.clear()
            self.ax3.clear()
            
            # 3. Получаем данные для графиков
            timestamps = self.processed_data['timestamps']
            x_indices = list(range(len(timestamps)))
            
            # 4. График 1: Исходные данные
            self.ax1.plot(x_indices, self.processed_data['original']['e1'], 
                         'b-', label='e1 (исходные)', alpha=0.7, linewidth=1)
            self.ax1.plot(x_indices, self.processed_data['original']['e2'], 
                         'g-', label='e2 (исходные)', alpha=0.7, linewidth=1)
            self.ax1.plot(x_indices, self.processed_data['original']['e3'], 
                         'r-', label='e3 (исходные)', alpha=0.7, linewidth=1)
            
            self.ax1.set_title("Исходные данные (с выбросами)")
            self.ax1.set_xlabel("Индекс измерения")
            self.ax1.set_ylabel("Значение")
            self.ax1.legend(loc='upper right', fontsize=8)
            self.ax1.grid(True, alpha=0.3)
            
            # 5. График 2: Очищенные данные
            self.ax2.plot(x_indices, self.processed_data['cleaned']['e1'], 
                         'b-', label='e1 (очищенные)', alpha=0.7, linewidth=1.5)
            self.ax2.plot(x_indices, self.processed_data['cleaned']['e2'], 
                         'g-', label='e2 (очищенные)', alpha=0.7, linewidth=1.5)
            self.ax2.plot(x_indices, self.processed_data['cleaned']['e3'], 
                         'r-', label='e3 (очищенные)', alpha=0.7, linewidth=1.5)
            
            self.ax2.set_title(f"Данные после медианного фильтра (окно={self.median_window})")
            self.ax2.set_xlabel("Индекс измерения")
            self.ax2.set_ylabel("Значение")
            self.ax2.legend(loc='upper right', fontsize=8)
            self.ax2.grid(True, alpha=0.3)
            
            # 6. График 3: Сглаженное среднее
            selected_text = '+'.join(self.selected_channels)
            kernel_names = {
                'uniform': 'прямоугольное',
                'triangular': 'треугольное', 
                'gaussian': 'гауссово'
            }
            
            self.ax3.plot(x_indices, self.processed_data['smoothed'], 
                         'purple', label=f'Сглаженное ({selected_text})', 
                         linewidth=2, alpha=0.8)
            
            # Добавляем необработанное среднее для сравнения
            self.ax3.plot(x_indices, self.processed_data['average'], 
                         'orange', label=f'Среднее ({selected_text})', 
                         alpha=0.4, linewidth=1, linestyle='--')
            
            self.ax3.set_title(
                f"Сглаженное среднее (окно={self.smooth_window}, "
                f"ядро={kernel_names.get(self.kernel_type, self.kernel_type)})"
            )
            self.ax3.set_xlabel("Индекс измерения")
            self.ax3.set_ylabel("Значение")
            self.ax3.legend(loc='upper right', fontsize=8)
            self.ax3.grid(True, alpha=0.3)
            
            # 7. Настраиваем метки времени
            if len(timestamps) > 0:
                step = max(1, len(timestamps) // 10)
                visible_indices = x_indices[::step]
                visible_labels = [timestamps[i] for i in visible_indices]
                
                for ax in [self.ax1, self.ax2, self.ax3]:
                    ax.set_xticks(visible_indices)
                    ax.set_xticklabels(visible_labels, rotation=45, fontsize=8)
            

            
            # 9. Перерисовываем графики
            self.fig.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            messagebox.showerror("Ошибка обработки", f"Не удалось обработать данные:\n{str(e)}")
"""
Современный графический интерфейс для файловой системы MyFS
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, font
import os
import sys
from typing import Optional
from lab5_core import MyFS


class ModernStyle:
    """Класс для управления стилями современного интерфейса"""

    COLORS = {
        'bg': '#f0f0f0',
        'toolbar_bg': '#e8e8e8',
        'tree_bg': '#ffffff',
        'tree_alt_bg': '#f8f8f8',
        'selected_bg': '#0078d4',
        'selected_fg': '#ffffff',
        'border': '#cccccc',
        'success': '#107c10',
        'error': '#d83b01',
        'warning': '#ffb900'
    }

    @classmethod
    def apply_styles(cls, root):
        """Применение стилей ко всему приложению"""
        style = ttk.Style()

        # Настройка темы
        if sys.platform == "win32":
            try:
                style.theme_use('vista')
            except:
                style.theme_use('clam')

        # Кастомные стили
        style.configure('Modern.TFrame', background=cls.COLORS['bg'])
        style.configure('Toolbar.TFrame', background=cls.COLORS['toolbar_bg'])
        style.configure('Path.TFrame', background=cls.COLORS['bg'])
        style.configure('Status.TFrame', background=cls.COLORS['toolbar_bg'])

        # Стили для кнопок
        style.configure('Modern.TButton', padding=6, relief='flat')
        style.map('Modern.TButton',
                  background=[('active', cls.COLORS['selected_bg'])],
                  foreground=[('active', cls.COLORS['selected_fg'])])

        # Стили для дерева
        style.configure('Modern.Treeview',
                       background=cls.COLORS['tree_bg'],
                       fieldbackground=cls.COLORS['tree_bg'],
                       borderwidth=1,
                       relief='flat')

        style.map('Modern.Treeview',
                 background=[('selected', cls.COLORS['selected_bg'])],
                 foreground=[('selected', cls.COLORS['selected_fg'])])

        root.configure(bg=cls.COLORS['bg'])


class IconManager:
    """Менеджер иконок (используем эмодзи/символы как иконки)"""

    ICONS = {
        'folder': '📁',
        'file': '📄',
        'disk': '💾',
        'open': '📂',
        'create': '🆕',
        'close': '❌',
        'up': '⬆️',
        'refresh': '🔄',
        'new_folder': '📁➕',
        'copy_in': '⬇️',
        'copy_out': '⬆️📄',
        'delete': '🗑️',
        'rename': '✏️',
        'move': '⇄',
        'info': 'ℹ️'
    }


class PathBar(ttk.Frame):
    """Панель пути с кнопками навигации"""

    def __init__(self, parent, on_path_change=None):
        super().__init__(parent, style='Path.TFrame')
        self.on_path_change = on_path_change
        self.path_history = []
        self.history_index = -1

        self._create_widgets()

    def _create_widgets(self):
        """Создание виджетов панели пути"""
        # Кнопки навигации
        btn_frame = ttk.Frame(self, style='Path.TFrame')
        btn_frame.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_back = ttk.Button(btn_frame, text="←", width=3,
                                  command=self.go_back, state='disabled')
        self.btn_back.pack(side=tk.LEFT, padx=(0, 2))

        self.btn_forward = ttk.Button(btn_frame, text="→", width=3,
                                     command=self.go_forward, state='disabled')
        self.btn_forward.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_up = ttk.Button(btn_frame, text=IconManager.ICONS['up'],
                                width=3, command=self.go_up)
        self.btn_up.pack(side=tk.LEFT)

        # Поле пути
        path_frame = ttk.Frame(self, style='Path.TFrame')
        path_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(path_frame, text="Path:", background=ModernStyle.COLORS['bg']).pack(side=tk.LEFT)

        self.path_var = tk.StringVar(value="/")
        self.path_entry = ttk.Entry(path_frame, textvariable=self.path_var,
                                   font=('Segoe UI', 10))
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        self.path_entry.bind('<Return>', self._on_path_enter)

    def set_path(self, path: str):
        """Установка пути и обновление истории"""
        if self.path_history and self.path_history[self.history_index] != path:
            # Отрезаем историю после текущей позиции
            self.path_history = self.path_history[:self.history_index + 1]
            self.path_history.append(path)
            self.history_index += 1

        self.path_var.set(path)
        self._update_nav_buttons()

    def _on_path_enter(self, event):
        """Обработка ввода пути вручную"""
        if self.on_path_change:
            self.on_path_change(self.path_var.get())

    def go_back(self):
        """Назад по истории"""
        if self.history_index > 0:
            self.history_index -= 1
            path = self.path_history[self.history_index]
            self.path_var.set(path)
            if self.on_path_change:
                self.on_path_change(path)
            self._update_nav_buttons()

    def go_forward(self):
        """Вперед по истории"""
        if self.history_index < len(self.path_history) - 1:
            self.history_index += 1
            path = self.path_history[self.history_index]
            self.path_var.set(path)
            if self.on_path_change:
                self.on_path_change(path)
            self._update_nav_buttons()

    def go_up(self):
        """Перейти на уровень выше"""
        current = self.path_var.get()
        if current == "/":
            return

        parts = [p for p in current.strip('/').split('/') if p]
        if len(parts) > 1:
            new_path = "/" + "/".join(parts[:-1])
        else:
            new_path = "/"

        self.set_path(new_path)
        if self.on_path_change:
            self.on_path_change(new_path)

    def _update_nav_buttons(self):
        """Обновление состояния кнопок навигации"""
        self.btn_back.config(state='normal' if self.history_index > 0 else 'disabled')
        self.btn_forward.config(state='normal' if self.history_index < len(self.path_history) - 1 else 'disabled')


class FileTree(ttk.Treeview):
    """Кастомизированное дерево файлов"""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._setup_tree()

    def _setup_tree(self):
        """Настройка дерева"""
        # Установка шрифта
        default_font = font.nametofont("TkDefaultFont")
        default_font.configure(family="Segoe UI", size=10)

        # Конфигурация колонок
        self.configure(style='Modern.Treeview', height=20)

        # Определение колонок
        self['columns'] = ('type', 'size', 'modified')
        self.column('#0', width=300, minwidth=200)
        self.column('type', width=80, minwidth=80, anchor='center')
        self.column('size', width=100, minwidth=80, anchor='e')
        self.column('modified', width=120, minwidth=100, anchor='center')

        # Заголовки
        self.heading('#0', text='Name', anchor='w')
        self.heading('type', text='Type', anchor='center')
        self.heading('size', text='Size', anchor='center')
        self.heading('modified', text='Modified', anchor='center')

        # Теги для альтернативных строк
        self.tag_configure('oddrow', background=ModernStyle.COLORS['tree_alt_bg'])
        self.tag_configure('evenrow', background=ModernStyle.COLORS['tree_bg'])

        # Сортировка
        for col in self['columns']:
            self.heading(col, command=lambda c=col: self._sort_by_column(c, False))

    def _sort_by_column(self, col, reverse):
        """Сортировка по колонке"""
        data = [(self.set(child, col), child) for child in self.get_children('')]

        # Определение типа данных для сортировки
        try:
            if col == 'size':
                data.sort(key=lambda x: int(x[0]) if x[0] else 0, reverse=reverse)
            else:
                data.sort(key=lambda x: x[0].lower(), reverse=reverse)
        except:
            data.sort(key=lambda x: x[0].lower(), reverse=reverse)

        for index, (_, child) in enumerate(data):
            self.move(child, '', index)
            # Применение тега для чередующихся строк
            tag = 'oddrow' if index % 2 else 'evenrow'
            self.item(child, tags=(tag,))

        # Установка следующего направления сортировки
        self.heading(col, command=lambda: self._sort_by_column(col, not reverse))


class StatusBar(ttk.Frame):
    """Строка состояния"""

    def __init__(self, parent):
        super().__init__(parent, style='Status.TFrame', height=24)
        self.pack_propagate(False)

        self.status_var = tk.StringVar(value="Ready")
        self.info_var = tk.StringVar(value="")

        self._create_widgets()

    def _create_widgets(self):
        """Создание виджетов строки состояния"""
        # Статус
        status_label = ttk.Label(self, textvariable=self.status_var,
                                background=ModernStyle.COLORS['toolbar_bg'],
                                font=('Segoe UI', 9))
        status_label.pack(side=tk.LEFT, padx=10)

        # Разделитель
        ttk.Separator(self, orient='vertical').pack(side=tk.LEFT, fill='y', padx=5)

        # Информация (количество файлов и т.д.)
        info_label = ttk.Label(self, textvariable=self.info_var,
                              background=ModernStyle.COLORS['toolbar_bg'],
                              font=('Segoe UI', 9))
        info_label.pack(side=tk.LEFT, padx=10)

        # Заполнитель
        ttk.Label(self, background=ModernStyle.COLORS['toolbar_bg']).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def set_status(self, message: str, message_type: str = 'info'):
        """Установка статусного сообщения"""
        colors = {
            'info': ModernStyle.COLORS['bg'],
            'success': ModernStyle.COLORS['success'],
            'error': ModernStyle.COLORS['error'],
            'warning': ModernStyle.COLORS['warning']
        }

        # Можно добавить цветное оформление, если нужно
        self.status_var.set(message)

    def set_info(self, info: str):
        """Установка дополнительной информации"""
        self.info_var.set(info)


class ModernMyFSGUI:
    """Современный графический интерфейс файлового менеджера MyFS"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MyFS Explorer")
        self.root.geometry("1200x700")

        # Центрирование окна
        self._center_window()

        # Настройка стилей
        ModernStyle.apply_styles(root)

        # Инициализация переменных
        self.fs: Optional[MyFS] = None
        self.current_path = "/"
        self.current_dir_offset = None

        # Создание интерфейса
        self._create_interface()

        # Обновление состояния
        self._update_ui_state()

        # Обработка закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _center_window(self):
        """Центрирование окна на экране"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def _create_interface(self):
        """Создание всего интерфейса"""
        # Главный контейнер
        main_container = ttk.Frame(self.root, style='Modern.TFrame')
        main_container.pack(fill=tk.BOTH, expand=True)

        # Верхняя панель с меню и инструментами
        self._create_top_panel(main_container)

        # Панель пути
        self._create_path_panel(main_container)

        # Основная область с деревом файлов
        self._create_main_area(main_container)

        # Строка состояния
        self._create_status_bar(main_container)

        # Контекстное меню
        self._create_context_menu()

        # Панель быстрого доступа (sidebar)
        self._create_sidebar(main_container)

    def _create_top_panel(self, parent):
        """Создание верхней панели с меню и панелью инструментов"""
        top_frame = ttk.Frame(parent, style='Toolbar.TFrame')
        top_frame.pack(fill=tk.X, padx=1, pady=(1, 0))

        # Меню
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # File меню
        file_menu = tk.Menu(menubar, tearoff=0, font=('Segoe UI', 9))
        file_menu.add_command(label=f"{IconManager.ICONS['create']} Create New Image...",
                             command=self.create_image, accelerator="Ctrl+N")
        file_menu.add_command(label=f"{IconManager.ICONS['open']} Open Image...",
                             command=self.open_image, accelerator="Ctrl+O")
        file_menu.add_command(label=f"{IconManager.ICONS['close']} Close Image",
                             command=self.close_image, accelerator="Ctrl+W")
        file_menu.add_separator()
        file_menu.add_command(label=f"{IconManager.ICONS['disk']} Image Info...",
                             command=self.show_image_info)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_closing, accelerator="Alt+F4")
        menubar.add_cascade(label="File", menu=file_menu)

        # Edit меню
        edit_menu = tk.Menu(menubar, tearoff=0, font=('Segoe UI', 9))
        edit_menu.add_command(label=f"{IconManager.ICONS['rename']} Rename",
                             command=self.rename_entry, accelerator="F2")
        edit_menu.add_command(label=f"{IconManager.ICONS['delete']} Delete",
                             command=self.delete_selected, accelerator="Del")
        edit_menu.add_command(label=f"{IconManager.ICONS['move']} Move...",
                             command=self.move_file)
        edit_menu.add_separator()
        edit_menu.add_command(label=f"{IconManager.ICONS['refresh']} Refresh",
                             command=self.refresh_list, accelerator="F5")
        menubar.add_cascade(label="Edit", menu=edit_menu)

        # View меню
        view_menu = tk.Menu(menubar, tearoff=0, font=('Segoe UI', 9))
        view_menu.add_checkbutton(label="Show File Sizes", variable=tk.BooleanVar(value=True))
        view_menu.add_checkbutton(label="Show File Types", variable=tk.BooleanVar(value=True))
        menubar.add_cascade(label="View", menu=view_menu)

        # Help меню
        help_menu = tk.Menu(menubar, tearoff=0, font=('Segoe UI', 9))
        help_menu.add_command(label=f"{IconManager.ICONS['info']} About",
                             command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        # Панель инструментов
        toolbar = ttk.Frame(top_frame, style='Toolbar.TFrame', height=40)
        toolbar.pack(fill=tk.X, padx=10, pady=5)
        toolbar.pack_propagate(False)

        # Кнопки панели инструментов
        toolbar_buttons = [
            (IconManager.ICONS['create'], "Create", self.create_image, "Create new image"),
            (IconManager.ICONS['open'], "Open", self.open_image, "Open image"),
            (IconManager.ICONS['close'], "Close", self.close_image, "Close image"),
            (None, None, None, None),  # разделитель
            (IconManager.ICONS['new_folder'], "New Folder", self.create_directory, "Create new directory"),
            (IconManager.ICONS['copy_in'], "Import", self.copy_to_fs, "Copy file to FS"),
            (IconManager.ICONS['copy_out'], "Export", self.copy_from_fs, "Copy file from FS"),
            (None, None, None, None),  # разделитель
            (IconManager.ICONS['refresh'], "Refresh", self.refresh_list, "Refresh view")
        ]

        for icon, text, command, tooltip in toolbar_buttons:
            if icon is None:
                # Разделитель
                ttk.Separator(toolbar, orient='vertical').pack(side=tk.LEFT, padx=5, fill='y')
            else:
                btn = ttk.Button(toolbar, text=f"{icon} {text}" if text else icon,
                                command=command, style='Modern.TButton')
                btn.pack(side=tk.LEFT, padx=2)

                # Подсказка
                self._create_tooltip(btn, tooltip)

    def _create_path_panel(self, parent):
        """Создание панели пути"""
        self.path_bar = PathBar(parent, on_path_change=self._on_path_changed)
        self.path_bar.pack(fill=tk.X, padx=10, pady=(5, 10))

    def _create_main_area(self, parent):
        """Создание основной области с деревом файлов"""
        main_frame = ttk.Frame(parent, style='Modern.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Создание дерева с прокруткой
        tree_frame = ttk.Frame(main_frame, style='Modern.TFrame')
        tree_frame.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        # Добавляем заголовки таблицы
        header_frame = ttk.Frame(tree_frame, style='Modern.TFrame')
        header_frame.pack(fill=tk.X)

        headers = [("Name", 300), ("Type", 80), ("Size", 100), ("Modified", 120)]
        for text, width in headers:
            label = ttk.Label(header_frame, text=text,
                             background=ModernStyle.COLORS['toolbar_bg'],
                             font=('Segoe UI', 9, 'bold'),
                             padding=(5, 3))
            label.pack(side=tk.LEFT, padx=(1, 0))
            label.config(width=width // 10)  # Примерное соответствие

        # Создание дерева
        self.tree = FileTree(tree_frame)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Полоса прокрутки для дерева
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Привязка событий
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<<TreeviewSelect>>", self.on_selection_changed)

    def _create_sidebar(self, parent):
        """Создание боковой панели (информация о выбранном файле)"""
        sidebar = ttk.Frame(parent, style='Modern.TFrame', width=250)
        sidebar.pack(fill=tk.Y, side=tk.RIGHT, padx=(0, 10), pady=(0, 10))
        sidebar.pack_propagate(False)

        # Заголовок боковой панели
        header = ttk.Label(sidebar, text="Properties",
                          background=ModernStyle.COLORS['toolbar_bg'],
                          font=('Segoe UI', 10, 'bold'),
                          padding=10)
        header.pack(fill=tk.X)

        # Контент боковой панели
        content_frame = ttk.Frame(sidebar, style='Modern.TFrame')
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Переменные для информации
        self.sidebar_name = tk.StringVar(value="No selection")
        self.sidebar_type = tk.StringVar(value="-")
        self.sidebar_size = tk.StringVar(value="-")
        self.sidebar_location = tk.StringVar(value="-")

        # Создание меток
        self._create_sidebar_section(content_frame, "Name:", self.sidebar_name)
        self._create_sidebar_section(content_frame, "Type:", self.sidebar_type)
        self._create_sidebar_section(content_frame, "Size:", self.sidebar_size)
        self._create_sidebar_section(content_frame, "Location:", self.sidebar_location)

        # Кнопки действий
        action_frame = ttk.Frame(content_frame, style='Modern.TFrame')
        action_frame.pack(fill=tk.X, pady=(20, 0))

        ttk.Button(action_frame, text=f"{IconManager.ICONS['rename']} Rename",
                  command=self.rename_entry, style='Modern.TButton').pack(fill=tk.X, pady=2)
        ttk.Button(action_frame, text=f"{IconManager.ICONS['delete']} Delete",
                  command=self.delete_selected, style='Modern.TButton').pack(fill=tk.X, pady=2)
        ttk.Button(action_frame, text=f"{IconManager.ICONS['move']} Move",
                  command=self.move_file, style='Modern.TButton').pack(fill=tk.X, pady=2)

    def _create_sidebar_section(self, parent, label_text, value_var):
        """Создание секции в боковой панели"""
        frame = ttk.Frame(parent, style='Modern.TFrame')
        frame.pack(fill=tk.X, pady=5)

        ttk.Label(frame, text=label_text,
                 font=('Segoe UI', 9, 'bold'),
                 background=ModernStyle.COLORS['bg']).pack(anchor='w')

        ttk.Label(frame, textvariable=value_var,
                 font=('Segoe UI', 9),
                 background=ModernStyle.COLORS['bg'],
                 wraplength=200).pack(anchor='w', pady=(2, 0))

    def _create_status_bar(self, parent):
        """Создание строки состояния"""
        self.status_bar = StatusBar(parent)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _create_context_menu(self):
        """Создание контекстного меню"""
        self.context_menu = tk.Menu(self.root, tearoff=0, font=('Segoe UI', 9))

        self.context_menu.add_command(
            label=f"{IconManager.ICONS['new_folder']} New Directory",
            command=self.create_directory
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label=f"{IconManager.ICONS['copy_in']} Copy To FS",
            command=self.copy_to_fs
        )
        self.context_menu.add_command(
            label=f"{IconManager.ICONS['copy_out']} Copy From FS",
            command=self.copy_from_fs
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label=f"{IconManager.ICONS['rename']} Rename",
            command=self.rename_entry
        )
        self.context_menu.add_command(
            label=f"{IconManager.ICONS['move']} Move",
            command=self.move_file
        )
        self.context_menu.add_command(
            label=f"{IconManager.ICONS['delete']} Delete",
            command=self.delete_selected
        )

    def _create_tooltip(self, widget, text):
        """Создание всплывающей подсказки"""
        def enter(event):
            tooltip = tk.Toplevel(widget)
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")

            label = ttk.Label(tooltip, text=text,
                             background="#ffffe0", relief="solid", borderwidth=1,
                             padding=5, font=('Segoe UI', 8))
            label.pack()

            widget.tooltip_window = tooltip

        def leave(event):
            if hasattr(widget, 'tooltip_window'):
                widget.tooltip_window.destroy()

        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave)

    def _extract_name_from_display(self, display_text):
        """Извлекает чистое имя файла из отображаемого текста (с эмодзи)"""
        if not display_text:
            return ""

        # Разделяем по пробелу и берем последнюю часть
        parts = display_text.split(" ", 1)
        if len(parts) > 1:
            return parts[1]
        return display_text

    def _update_ui_state(self):
        """Обновление состояния интерфейса"""
        has_fs = self.fs is not None

        # Обновляем заголовок окна
        if has_fs:
            filename = os.path.basename(self.fs.filename)
            self.root.title(f"MyFS Explorer - {filename}")
        else:
            self.root.title("MyFS Explorer")

        # Обновляем боковую панель
        if not has_fs:
            self.sidebar_name.set("No image loaded")
            self.sidebar_type.set("-")
            self.sidebar_size.set("-")
            self.sidebar_location.set("-")

    def _on_path_changed(self, new_path):
        """Обработка изменения пути"""
        if not self.fs:
            return

        try:
            # Пробуем получить содержимое каталога
            entries = self.fs.list_directory(new_path)

            # Если успешно, обновляем интерфейс
            self.current_path = new_path
            self.path_bar.set_path(new_path)
            self.refresh_list()
            self.status_bar.set_status(f"Path changed to: {new_path}")

        except Exception as e:
            messagebox.showerror("Error", f"Cannot navigate to path: {str(e)}")
            # Восстанавливаем старый путь
            self.path_bar.set_path(self.current_path)

    def on_selection_changed(self, event):
        """Обработка изменения выбора"""
        selection = self.tree.selection()
        if not selection or not self.fs:
            return

        item = selection[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values:
            return

        # Извлекаем имя файла
        name = self._extract_name_from_display(display_name)
        file_type, size, _ = values

        # Обновляем боковую панель
        self.sidebar_name.set(name)
        self.sidebar_type.set("Directory" if file_type == "D" else "File")
        self.sidebar_size.set(f"{size} bytes" if size != "-" else "-")
        self.sidebar_location.set(self.current_path)

    # ========== ОСНОВНЫЕ ОПЕРАЦИИ ==========

    def create_image(self):
        """Создание нового образа файловой системы"""
        filename = filedialog.asksaveasfilename(
            title="Create New File System Image",
            defaultextension=".img",
            filetypes=[
                ("MyFS Image", "*.img"),
                ("All Files", "*.*")
            ]
        )

        if not filename:
            return

        # Диалог выбора размера
        size_dialog = tk.Toplevel(self.root)
        size_dialog.title("Image Size")
        size_dialog.geometry("400x300")
        size_dialog.resizable(False, False)
        size_dialog.transient(self.root)
        size_dialog.grab_set()

        # Центрирование диалога
        size_dialog.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (200)
        y = (self.root.winfo_screenheight() // 2) - (150)
        size_dialog.geometry(f"400x300+{x}+{y}")

        # Содержимое
        ttk.Label(size_dialog, text="Select image size:",
                 font=('Segoe UI', 11, 'bold')).pack(pady=20)

        size_var = tk.IntVar(value=1048576)

        # Радиокнопки
        sizes_frame = ttk.Frame(size_dialog)
        sizes_frame.pack(padx=30, pady=10)

        sizes = [
            ("1 MB", 1048576),
            ("5 MB", 5242880),
            ("10 MB", 10485760),
            ("50 MB", 52428800),
            ("100 MB", 104857600),
        ]

        for text, value in sizes:
            ttk.Radiobutton(sizes_frame, text=text, variable=size_var,
                           value=value).pack(anchor='w', pady=3)

        # Custom размер
        custom_frame = ttk.Frame(sizes_frame)
        custom_frame.pack(anchor='w', pady=3)

        ttk.Radiobutton(custom_frame, text="Custom:", variable=size_var,
                       value=0).pack(side=tk.LEFT)

        custom_entry = ttk.Entry(custom_frame, width=15, state='disabled')
        custom_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(custom_frame, text="bytes").pack(side=tk.LEFT)

        # Включение поля ввода при выборе Custom
        def toggle_entry(*args):
            custom_entry.config(state='normal' if size_var.get() == 0 else 'disabled')
            if size_var.get() == 0:
                custom_entry.focus_set()

        size_var.trace_add('write', toggle_entry)

        # Фрейм для кнопок
        button_frame = ttk.Frame(size_dialog)
        button_frame.pack(pady=20)

        def ok_action():
            try:
                if size_var.get() == 0:
                    size = int(custom_entry.get())
                    if size < 1024:
                        raise ValueError("Minimum 1024 bytes")
                else:
                    size = size_var.get()

                fs = MyFS(filename)
                fs.create(size)

                size_dialog.destroy()
                messagebox.showinfo("Success", f"Image created: {size:,} bytes")
                self._open_image_file(filename)

            except Exception as e:
                messagebox.showerror("Error", str(e))

        def cancel_action():
            size_dialog.destroy()

        # Кнопки
        ttk.Button(button_frame, text="OK", width=10,
                  command=ok_action).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", width=10,
                  command=cancel_action).pack(side=tk.LEFT, padx=5)

    def _open_image_file(self, filename):
        """Открытие файла образа"""
        try:
            self.fs = MyFS(filename).open()
            self.current_path = "/"
            self.path_bar.set_path(self.current_path)
            self.refresh_list()
            self.status_bar.set_status(f"Opened: {os.path.basename(filename)}", "success")
            self._update_ui_state()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.fs = None

    def open_image(self):
        """Открытие существующего образа"""
        filename = filedialog.askopenfilename(
            title="Open File System Image",
            filetypes=[
                ("MyFS Images", "*.img"),
                ("All Files", "*.*")
            ]
        )

        if filename:
            self._open_image_file(filename)

    def close_image(self):
        """Закрытие текущего образа"""
        if self.fs:
            if messagebox.askyesno("Close Image",
                                  "Close current image file?"):
                self.fs.close()
                self.fs = None
                self.tree.delete(*self.tree.get_children())
                self.current_path = "/"
                self.path_bar.set_path(self.current_path)
                self.status_bar.set_status("Image closed", "info")
                self._update_ui_state()

    def refresh_list(self):
        """Обновление списка файлов"""
        if not self.fs:
            return

        try:
            # Сохраняем текущий выбор
            current_selection = self.tree.selection()
            selected_name = None
            if current_selection:
                display_name = self.tree.item(current_selection[0], "text")
                selected_name = self._extract_name_from_display(display_name)

            # Очищаем дерево
            self.tree.delete(*self.tree.get_children())

            # Получаем список файлов с помощью нового метода
            entries = self.fs.get_directory_contents(self.current_path)

            # Добавляем элементы в дерево
            for index, (typ, name, size) in enumerate(entries):
                # Выбираем правильный эмодзи
                icon = IconManager.ICONS['folder'] if typ == "D" else IconManager.ICONS['file']
                display_name = f"{icon} {name}"

                # Определяем тег для чередующихся строк
                tag = 'oddrow' if index % 2 else 'evenrow'

                # Форматируем размер
                if size and size > 0:
                    size_str = f"{size:,}"
                else:
                    size_str = "-"

                # Вставляем элемент
                item_id = self.tree.insert("", "end", text=display_name,
                                           values=(typ, size_str, "-"),
                                           tags=(tag,))

                # Восстанавливаем выбор, если нужно
                if selected_name and name == selected_name:
                    self.tree.selection_set(item_id)

            # Обновляем информацию в строке состояния
            file_count = sum(1 for typ, _, _ in entries if typ == "F")
            dir_count = sum(1 for typ, _, _ in entries if typ == "D")
            total_size = sum(size for _, _, size in entries if size)

            self.status_bar.set_info(f"{dir_count} folders, {file_count} files, {total_size:,} bytes")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_double_click(self, event):
        """Обработка двойного клика по элементу"""
        item = self.tree.selection()
        if not item:
            return

        item = item[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values or values[0] != "D":
            return  # Не директория или нет значений

        # Извлекаем чистое имя
        name = self._extract_name_from_display(display_name)

        try:
            # Формируем новый путь
            if self.current_path == "/":
                new_path = f"/{name}"
            else:
                new_path = f"{self.current_path.rstrip('/')}/{name}"

            # Пробуем получить содержимое каталога через list_directory
            # Если это вызовет ошибку, значит каталог не существует или недоступен
            entries = self.fs.list_directory(new_path)

            # Если успешно, обновляем текущий путь и интерфейс
            self.current_path = new_path
            self.path_bar.set_path(new_path)
            self.refresh_list()
            self.status_bar.set_status(f"Entered directory: {new_path}")

        except Exception as e:
            print(f"DEBUG: Failed to navigate to {new_path}: {str(e)}")
            messagebox.showerror("Error", f"Cannot enter directory '{name}': {str(e)}")

    def create_directory(self):
        """Создание новой директории"""
        if not self.fs:
            return

        name = simpledialog.askstring("New Directory",
                                     "Enter directory name:",
                                     initialvalue="New Folder")

        if name:
            if len(name) > 16:
                messagebox.showerror("Error", "Name must be 16 characters or less")
                return

            try:
                new_path = os.path.join(self.current_path, name).replace("\\", "/")
                new_path = new_path.replace("//", "/")

                self.fs.create_directory(new_path)
                self.refresh_list()
                self.status_bar.set_status(f"Directory '{name}' created", "success")

            except Exception as e:
                messagebox.showerror("Error", str(e))

    def copy_to_fs(self):
        """Копирование файла в файловую систему"""
        if not self.fs:
            return

        files = filedialog.askopenfilenames(
            title="Select files to import",
            filetypes=[
                ("All Files", "*.*"),
                ("Text Files", "*.txt"),
                ("Images", "*.png *.jpg *.jpeg *.gif"),
                ("Documents", "*.pdf *.doc *.docx")
            ]
        )

        if files:
            imported_count = 0
            for src_file in files:
                try:
                    name = os.path.basename(src_file)
                    if len(name) > 16:
                        messagebox.showwarning("Warning",
                                             f"Filename '{name}' too long, skipping")
                        continue

                    with open(src_file, 'rb') as f:
                        data = f.read()

                    dest_path = os.path.join(self.current_path, name).replace("\\", "/")
                    dest_path = dest_path.replace("//", "/")

                    self.fs.create_file(dest_path, data)
                    imported_count += 1

                except Exception as e:
                    messagebox.showerror("Error", f"Failed to import '{src_file}': {str(e)}")

            if imported_count > 0:
                self.refresh_list()
                self.status_bar.set_status(f"Imported {imported_count} file(s)", "success")

    def copy_from_fs(self):
        """Копирование файла из файловой системы"""
        if not self.fs:
            return

        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Info", "Please select a file first")
            return

        item = selection[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values or values[0] != "F":
            messagebox.showinfo("Info", "Please select a file (not a directory)")
            return

        # Извлекаем имя
        name = self._extract_name_from_display(display_name)

        dest_file = filedialog.asksaveasfilename(
            title="Save File As",
            initialfile=name,
            defaultextension=".*"
        )

        if dest_file:
            try:
                # Формируем полный путь в файловой системе
                if self.current_path == "/":
                    file_path = f"/{name}"
                else:
                    file_path = f"{self.current_path.rstrip('/')}/{name}"

                data = self.fs.read_file(file_path)

                with open(dest_file, 'wb') as f:
                    f.write(data)

                self.status_bar.set_status(f"File exported to: {dest_file}", "success")

            except Exception as e:
                messagebox.showerror("Error", str(e))

    def rename_entry(self):
        """Переименование файла или директории"""
        if not self.fs:
            return

        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values:
            return

        # Извлекаем старое имя
        old_name = self._extract_name_from_display(display_name)

        new_name = simpledialog.askstring("Rename",
                                         "Enter new name:",
                                         initialvalue=old_name)

        if new_name and new_name != old_name:
            if len(new_name) > 16:
                messagebox.showerror("Error", "Name must be 16 characters or less")
                return

            try:
                # Формируем старый путь
                if self.current_path == "/":
                    old_path = f"/{old_name}"
                else:
                    old_path = f"{self.current_path.rstrip('/')}/{old_name}"

                self.fs.rename(old_path, new_name)
                self.refresh_list()
                self.status_bar.set_status(f"Renamed '{old_name}' to '{new_name}'", "success")

            except Exception as e:
                messagebox.showerror("Error", str(e))

    def move_file(self):
        """Перемещение файла или директории внутри файловой системы"""
        if not self.fs:
            return

        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Move", "Please select an item to move")
            return

        item = selection[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values:
            return

        # Извлекаем имя
        name = self._extract_name_from_display(display_name)
        item_type = "directory" if values[0] == "D" else "file"

        # Простой диалог с вводом пути
        target_path = simpledialog.askstring(
            "Move Item",
            f"Move {item_type} '{name}' to:\n"
            f"(e.g., /target or /folder/subfolder)\n\n"
            f"Current location: {self.current_path}",
            initialvalue=self.current_path
        )

        if not target_path:
            return  # Пользователь отменил

        # Нормализуем путь
        target_path = target_path.strip()
        if not target_path.startswith('/'):
            target_path = '/' + target_path

        # Формируем исходный путь
        if self.current_path == "/":
            src_path = f"/{name}"
        else:
            src_path = f"{self.current_path.rstrip('/')}/{name}"

        if src_path == target_path:
            messagebox.showerror("Error", "Source and target are the same")
            return

        try:
            # Выполняем перемещение
            self.fs.move(src_path, target_path)

            # Обновляем интерфейс
            self.refresh_list()

            self.status_bar.set_status(
                f"Moved {item_type} '{name}' to '{target_path}'",
                "success"
            )

        except FileExistsError:
            messagebox.showerror("Error",
                               f"An item named '{os.path.basename(target_path)}' "
                               f"already exists in the target directory")
        except FileNotFoundError as e:
            messagebox.showerror("Error", f"Target directory not found: {str(e)}")
        except ValueError as e:
            messagebox.showerror("Error", f"Cannot move: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to move item: {str(e)}")

    def delete_selected(self):
        """Удаление выбранного элемента"""
        if not self.fs:
            return

        selection = self.tree.selection()
        if not selection:
            return

        item = selection[0]
        display_name = self.tree.item(item, "text")
        values = self.tree.item(item, "values")

        if not values:
            return

        # Извлекаем имя
        name = self._extract_name_from_display(display_name)
        file_type = "directory" if values[0] == "D" else "file"

        if messagebox.askyesno("Confirm Delete",
                              f"Are you sure you want to delete this {file_type}?\n\n"
                              f"Name: {name}\n"
                              f"Type: {file_type}",
                              icon='warning'):
            try:
                # Формируем путь
                if self.current_path == "/":
                    path = f"/{name}"
                else:
                    path = f"{self.current_path.rstrip('/')}/{name}"

                if values[0] == "D":
                    self.fs.delete_directory(path, recursive=True)
                else:
                    self.fs.delete_file(path)

                self.refresh_list()
                self.status_bar.set_status(f"Deleted {file_type}: {name}", "info")

            except Exception as e:
                messagebox.showerror("Error", str(e))

    def show_context_menu(self, event):
        """Показать контекстное меню"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.tk_popup(event.x_root, event.y_root)

    def show_image_info(self):
        """Показать информацию о текущем образе"""
        if not self.fs:
            messagebox.showinfo("Info", "No image file is currently open")
            return

        try:
            # Собираем статистику
            total_size = self.fs.size_bytes
            bitmap_size = self.fs.bitmap_size
            data_size = total_size - self.fs.data_offset

            # Диалог с информацией
            info_dialog = tk.Toplevel(self.root)
            info_dialog.title("Image Information")
            info_dialog.geometry("500x400")
            info_dialog.resizable(False, False)
            info_dialog.transient(self.root)

            # Центрирование
            info_dialog.update_idletasks()
            x = (self.root.winfo_screenwidth() // 2) - (500 // 2)
            y = (self.root.winfo_screenheight() // 2) - (400 // 2)
            info_dialog.geometry(f"500x400+{x}+{y}")

            # Содержимое
            content = ttk.Frame(info_dialog, style='Modern.TFrame')
            content.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

            ttk.Label(content, text="Image Information",
                     font=('Segoe UI', 12, 'bold')).pack(pady=(0, 20))

            # Информационные поля
            info_fields = [
                ("Filename:", os.path.basename(self.fs.filename)),
                ("Full Path:", self.fs.filename),
                ("Total Size:", f"{total_size:,} bytes"),
                ("Bitmap Size:", f"{bitmap_size:,} bytes"),
                ("Data Area Size:", f"{data_size:,} bytes"),
                ("Data Offset:", f"{self.fs.data_offset:,}"),
                ("Root Directory Offset:", f"{self.fs.root_dir_offset:,}")
            ]

            for label, value in info_fields:
                frame = ttk.Frame(content, style='Modern.TFrame')
                frame.pack(fill=tk.X, pady=5)

                ttk.Label(frame, text=label, width=20, anchor='w',
                         font=('Segoe UI', 9, 'bold')).pack(side=tk.LEFT)
                ttk.Label(frame, text=value, anchor='w').pack(side=tk.LEFT)

            # Кнопка закрытия
            ttk.Button(content, text="Close",
                      command=info_dialog.destroy,
                      style='Modern.TButton').pack(pady=20)

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def show_about(self):
        """Показать информацию о программе"""
        about_dialog = tk.Toplevel(self.root)
        about_dialog.title("About MyFS Explorer")
        about_dialog.geometry("400x300")
        about_dialog.resizable(False, False)
        about_dialog.transient(self.root)

        # Центрирование
        about_dialog.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.root.winfo_screenheight() // 2) - (300 // 2)
        about_dialog.geometry(f"400x300+{x}+{y}")

        # Содержимое
        content = ttk.Frame(about_dialog, style='Modern.TFrame')
        content.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Заголовок
        ttk.Label(content, text="MyFS Explorer",
                 font=('Segoe UI', 16, 'bold')).pack(pady=(10, 5))

        ttk.Label(content, text="File System Manager",
                 font=('Segoe UI', 10)).pack(pady=(0, 20))

        # Описание
        description = (
            "A modern file system explorer for MyFS images.\n\n"
            "Features:\n"
            "• Create and manage MyFS images\n"
            "• File and directory operations\n"
            "• Import/export files\n"
            "• Modern user interface\n\n"
            "Version 2.0"
        )

        ttk.Label(content, text=description,
                 justify=tk.LEFT).pack(expand=True)

        # Кнопка закрытия
        ttk.Button(content, text="Close",
                  command=about_dialog.destroy,
                  style='Modern.TButton').pack(pady=10)

    def _on_closing(self):
        """Обработка закрытия окна"""
        if self.fs:
            if messagebox.askyesno("Quit",
                                  "Are you sure you want to quit?\n"
                                  "The current image will be closed."):
                self.fs.close()
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Запуск приложения"""
    root = tk.Tk()

    # Установка иконки (если есть)
    try:
        if sys.platform == "win32":
            root.iconbitmap(default='icon.ico')
    except:
        pass

    app = ModernMyFSGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
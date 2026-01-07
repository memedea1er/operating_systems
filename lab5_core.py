"""
Ядро файловой системы MyFS
"""
import struct
import os
from typing import Optional, List, Tuple, BinaryIO
from dataclasses import dataclass
from enum import IntEnum


class EntryType(IntEnum):
    """Типы записей в каталоге"""
    FILE = 0
    DIRECTORY = 1


@dataclass
class DirectoryEntry:
    """Структура записи каталога"""
    free: int
    entry_type: EntryType
    name: str
    start_addr: int
    end_addr: int

    @property
    def size(self) -> int:
        """Размер данных в байтах"""
        return self.end_addr - self.start_addr + 1

    @property
    def is_directory(self) -> bool:
        """Является ли запись каталогом"""
        return self.entry_type == EntryType.DIRECTORY

    @property
    def is_file(self) -> bool:
        """Является ли запись файлом"""
        return self.entry_type == EntryType.FILE


class MyFS:
    """Файловая система MyFS"""

    # Константы
    HEADER_SIZE = 8  # размер заголовка (size_bytes + bitmap_size)
    DIR_ENTRY_SIZE = 34  # размер одной записи каталога
    DIR_SIZE = 544  # размер каталога (16 записей * 34 байта)
    MAX_NAME_LENGTH = 16

    def __init__(self, filename: str):
        self.filename = filename
        self.size_bytes = 0
        self.bitmap_size = 0
        self.data_offset = 0
        self.root_dir_offset = 0
        self.file_handle: Optional[BinaryIO] = None

    def create(self, size_bytes: int) -> None:
        """Создание новой файловой системы"""
        if size_bytes < 1024:
            raise ValueError("Размер должен быть >= 1024 байт")

        self.bitmap_size = (size_bytes + 7) // 8
        self.data_offset = self.HEADER_SIZE + self.bitmap_size + self.DIR_SIZE

        with open(self.filename, 'wb') as f:
            # Заголовок
            f.write(struct.pack('<II', size_bytes, self.bitmap_size))

            # Битовая карта
            f.write(b'\x00' * self.bitmap_size)

            # Корневой каталог
            f.write(b'\x00' * self.DIR_SIZE)

            # Оставшееся пространство
            data_size = size_bytes - self.data_offset
            if data_size > 0:
                f.write(b'\x00' * data_size)

    def open(self) -> 'MyFS':
        """Открытие существующей файловой системы"""
        if not os.path.exists(self.filename):
            raise FileNotFoundError(f"Файл {self.filename} не найден")

        with open(self.filename, 'rb') as f:
            self.size_bytes = struct.unpack('<I', f.read(4))[0]
            self.bitmap_size = struct.unpack('<I', f.read(4))[0]

        self.root_dir_offset = self.HEADER_SIZE + self.bitmap_size
        self.data_offset = self.root_dir_offset + self.DIR_SIZE
        self.file_handle = open(self.filename, 'r+b')

        return self

    def close(self) -> None:
        """Закрытие файловой системы"""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None

    def __enter__(self) -> 'MyFS':
        """Контекстный менеджер"""
        return self.open()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Выход из контекстного менеджера"""
        self.close()

    # ========== РАБОТА С БИТОВОЙ КАРТОЙ ==========

    def _read_bitmap(self) -> bytes:
        """Чтение битовой карты"""
        self.file_handle.seek(self.HEADER_SIZE)
        return self.file_handle.read(self.bitmap_size)

    def _write_bitmap(self, bitmap_bytes: bytes) -> None:
        """Запись битовой карты"""
        self.file_handle.seek(self.HEADER_SIZE)
        self.file_handle.write(bitmap_bytes)

    @staticmethod
    def _get_bit(bitmap_bytes: bytes, index: int) -> int:
        """Получение бита по индексу"""
        byte_idx = index // 8
        bit_idx = index % 8
        if byte_idx >= len(bitmap_bytes):
            return 1  # за пределами файла - считаем занятым
        return (bitmap_bytes[byte_idx] >> bit_idx) & 1

    @staticmethod
    def _set_bit(bitmap_bytes: bytearray, index: int, value: int) -> bool:
        """Установка бита по индексу"""
        byte_idx = index // 8
        bit_idx = index % 8
        if byte_idx >= len(bitmap_bytes):
            return False
        if value:
            bitmap_bytes[byte_idx] |= (1 << bit_idx)
        else:
            bitmap_bytes[byte_idx] &= ~(1 << bit_idx)
        return True

    def _find_free_blocks(self, count: int) -> Optional[List[int]]:
        """Поиск свободных блоков"""
        bitmap_bytes = bytearray(self._read_bitmap())
        free_indices = []

        for i in range(self.data_offset, self.size_bytes):
            if not self._get_bit(bitmap_bytes, i):
                free_indices.append(i)
                if len(free_indices) == count:
                    break

        return free_indices if len(free_indices) == count else None

    def _mark_blocks(self, indices: List[int], used: bool = True) -> None:
        """Пометка блоков как занятых/свободных"""
        bitmap_bytes = bytearray(self._read_bitmap())
        for idx in indices:
            self._set_bit(bitmap_bytes, idx, 1 if used else 0)
        self._write_bitmap(bytes(bitmap_bytes))

    # ========== РАБОТА С КАТАЛОГОМ ==========

    def _read_dir_entries(self, dir_offset: int) -> List[DirectoryEntry]:
        """Чтение записей каталога"""
        self.file_handle.seek(dir_offset)
        entries = []

        for _ in range(16):  # максимум 16 записей
            raw = self.file_handle.read(self.DIR_ENTRY_SIZE)
            if len(raw) < self.DIR_ENTRY_SIZE:
                break

            free = raw[0]
            if free == 0:
                continue  # пропускаем свободные записи

            entry_type = EntryType(raw[1])
            name = raw[2:18].rstrip(b'\x00').decode('ascii', errors='ignore')
            start_addr = struct.unpack('<I', raw[18:22])[0]
            end_addr = struct.unpack('<I', raw[22:26])[0]

            entries.append(DirectoryEntry(
                free=free,
                entry_type=entry_type,
                name=name,
                start_addr=start_addr,
                end_addr=end_addr
            ))

        return entries

    def _write_dir_entry(self, dir_offset: int, index: int,
                         entry_data: bytes) -> None:
        """Запись записи каталога"""
        pos = dir_offset + index * self.DIR_ENTRY_SIZE
        self.file_handle.seek(pos)
        self.file_handle.write(entry_data)

    def _create_dir_entry(self, entry: DirectoryEntry) -> bytes:
        """Создание бинарного представления записи каталога"""
        name_padded = entry.name.encode('ascii').ljust(self.MAX_NAME_LENGTH, b'\x00')
        start_bytes = struct.pack('<I', entry.start_addr)
        end_bytes = struct.pack('<I', entry.end_addr)

        return (
                bytes([entry.free]) +
                bytes([entry.entry_type]) +
                name_padded +
                start_bytes +
                end_bytes
        )

    def _find_free_dir_slot(self, dir_offset: int) -> Optional[int]:
        """Поиск свободного слота в каталоге"""
        self.file_handle.seek(dir_offset)

        for i in range(16):
            free_byte = self.file_handle.read(1)
            if free_byte == b'\x00':
                return i
            self.file_handle.seek(self.DIR_ENTRY_SIZE - 1, os.SEEK_CUR)

        return None

    def _find_entry_by_name(self, dir_offset: int,
                            name: str) -> Optional[Tuple[int, DirectoryEntry]]:
        """Поиск записи по имени"""
        entries = self._read_dir_entries(dir_offset)

        for i, entry in enumerate(entries):
            if entry.name == name:
                return i, entry

        return None

    # ========== ОПЕРАЦИИ С ФАЙЛАМИ И КАТАЛОГАМИ ==========

    def _resolve_path(self, fs_path: str) -> Tuple[int, str]:
        """Разрешение пути и возвращение смещения каталога и имени файла"""
        parts = [p for p in fs_path.strip('/').split('/') if p]
        if not parts:
            return self.root_dir_offset, ""

        current_dir_offset = self.root_dir_offset
        filename = parts[-1]

        # Навигация по каталогам
        for part in parts[:-1]:
            result = self._find_entry_by_name(current_dir_offset, part)
            if not result:
                raise FileNotFoundError(f"Каталог '{part}' не найден")

            idx, entry = result
            if not entry.is_directory:
                raise NotADirectoryError(f"'{part}' не является каталогом")

            current_dir_offset = self.data_offset + entry.start_addr

        return current_dir_offset, filename

    def get_directory_contents(self, fs_path: str) -> List[Tuple[str, str, int]]:
        """Получить содержимое директории по пути"""
        # Разрешаем путь до родительской директории
        parent_dir_offset, dir_name = self._resolve_path(fs_path)

        if not dir_name:
            # Если имя пустое, значит это корневая директория или путь к директории
            # Просто читаем записи из указанного смещения
            dir_offset = parent_dir_offset
        else:
            # Ищем запись директории в родительском каталоге
            result = self._find_entry_by_name(parent_dir_offset, dir_name)
            if not result:
                raise FileNotFoundError(f"Директория '{dir_name}' не найдена")

            idx, entry = result
            if not entry.is_directory:
                raise NotADirectoryError(f"'{dir_name}' не является директорией")

            # Получаем смещение директории
            dir_offset = self.data_offset + entry.start_addr

        # Читаем записи из директории
        entries = self._read_dir_entries(dir_offset)

        # Преобразуем в формат для возврата
        result = []
        for entry in entries:
            typ = "D" if entry.is_directory else "F"
            result.append((typ, entry.name, entry.size))

        return result

    def allocate_file(self, data: bytes) -> Tuple[int, int]:
        """Выделение места для файла"""
        size = len(data)
        free_blocks = self._find_free_blocks(size)

        if not free_blocks:
            raise RuntimeError("Недостаточно места для файла")

        start = free_blocks[0]
        end = free_blocks[-1]

        self._mark_blocks(free_blocks, True)
        self.file_handle.seek(self.data_offset + start)
        self.file_handle.write(data)

        return start, end

    def free_file_blocks(self, start: int, end: int) -> None:
        """Освобождение блоков файла"""
        blocks = list(range(start, end + 1))
        self._mark_blocks(blocks, False)

    # ========== ПУБЛИЧНЫЕ МЕТОДЫ API ==========

    def list_directory(self, fs_path: str = "/") -> List[Tuple[str, str, int]]:
        """Список содержимого каталога"""
        dir_offset, _ = self._resolve_path(fs_path)
        entries = self._read_dir_entries(dir_offset)

        result = []
        for entry in entries:
            typ = "D" if entry.is_directory else "F"
            result.append((typ, entry.name, entry.size))

        return result

    def create_file(self, fs_path: str, data: bytes) -> None:
        """Создание файла"""
        if len(data) == 0:
            raise ValueError("Файл не может быть пустым")

        dir_offset, filename = self._resolve_path(fs_path)

        if not filename:
            raise ValueError("Не указано имя файла")

        if len(filename) > self.MAX_NAME_LENGTH:
            raise ValueError(f"Имя файла должно быть <= {self.MAX_NAME_LENGTH} символов")

        # Проверка существования
        existing = self._find_entry_by_name(dir_offset, filename)
        if existing:
            raise FileExistsError(f"Файл '{filename}' уже существует")

        # Поиск свободного слота
        slot_idx = self._find_free_dir_slot(dir_offset)
        if slot_idx is None:
            raise RuntimeError("Нет места в каталоге")

        # Выделение места и запись данных
        start, end = self.allocate_file(data)

        # Создание записи
        entry = DirectoryEntry(
            free=1,
            entry_type=EntryType.FILE,
            name=filename,
            start_addr=start,
            end_addr=end
        )

        entry_data = self._create_dir_entry(entry)
        self._write_dir_entry(dir_offset, slot_idx, entry_data)

    def read_file(self, fs_path: str) -> bytes:
        """Чтение файла"""
        dir_offset, filename = self._resolve_path(fs_path)

        if not filename:
            raise ValueError("Не указано имя файла")

        result = self._find_entry_by_name(dir_offset, filename)
        if not result:
            raise FileNotFoundError(f"Файл '{filename}' не найден")

        idx, entry = result
        if not entry.is_file:
            raise IsADirectoryError(f"'{filename}' является каталогом")

        # Чтение данных
        self.file_handle.seek(self.data_offset + entry.start_addr)
        return self.file_handle.read(entry.size)

    def delete_file(self, fs_path: str) -> None:
        """Удаление файла"""
        # Разрешаем путь к файлу
        dir_offset, filename = self._resolve_path(fs_path)

        if not filename:
            raise ValueError("Не указано имя файла для удаления")

        # Ищем запись о файле
        result = self._find_entry_by_name(dir_offset, filename)
        if not result:
            raise FileNotFoundError(f"Файл '{filename}' не найден")

        idx, entry = result

        # Проверяем, что это действительно файл, а не каталог
        if entry.is_directory:
            raise IsADirectoryError(f"'{filename}' является каталогом. Используйте delete_directory()")

        # Освобождаем блоки файла
        self.free_file_blocks(entry.start_addr, entry.end_addr)

        # Удаляем запись из каталога
        self._write_dir_entry(dir_offset, idx, b'\x00' * self.DIR_ENTRY_SIZE)

    def create_directory(self, fs_path: str) -> None:
        """Создание каталога"""
        dir_offset, dirname = self._resolve_path(fs_path)

        if not dirname:
            raise ValueError("Не указано имя каталога")

        if len(dirname) > self.MAX_NAME_LENGTH:
            raise ValueError(f"Имя каталога должно быть <= {self.MAX_NAME_LENGTH} символов")

        # Проверка существования
        existing = self._find_entry_by_name(dir_offset, dirname)
        if existing:
            raise FileExistsError(f"Каталог '{dirname}' уже существует")

        # Поиск свободного слота
        slot_idx = self._find_free_dir_slot(dir_offset)
        if slot_idx is None:
            raise RuntimeError("Нет места в родительском каталоге")

        # Создание пустого каталога
        empty_dir_data = b'\x00' * self.DIR_SIZE

        # Выделение места под каталог
        free_blocks = self._find_free_blocks(len(empty_dir_data))
        if not free_blocks:
            raise RuntimeError("Недостаточно места для каталога")

        start = free_blocks[0]
        end = free_blocks[-1]
        self._mark_blocks(free_blocks, True)

        # Запись пустого каталога
        self.file_handle.seek(self.data_offset + start)
        self.file_handle.write(empty_dir_data)

        # Создание записи каталога
        entry = DirectoryEntry(
            free=1,
            entry_type=EntryType.DIRECTORY,
            name=dirname,
            start_addr=start,
            end_addr=end
        )

        entry_data = self._create_dir_entry(entry)
        self._write_dir_entry(dir_offset, slot_idx, entry_data)

    def delete_directory(self, fs_path: str, recursive: bool = True) -> None:
        """Удаление каталога"""
        dir_offset, dirname = self._resolve_path(fs_path)

        result = self._find_entry_by_name(dir_offset, dirname)
        if not result:
            raise FileNotFoundError(f"Каталог '{dirname}' не найден")

        idx, entry = result
        if not entry.is_directory:
            raise NotADirectoryError(f"'{dirname}' не является каталогом")

        # Рекурсивное удаление содержимого
        if recursive:
            self._delete_directory_contents(entry)

        # Освобождение блоков каталога
        self.free_file_blocks(entry.start_addr, entry.end_addr)

        # Удаление записи
        self._write_dir_entry(dir_offset, idx, b'\x00' * self.DIR_ENTRY_SIZE)

    def _delete_directory_contents(self, dir_entry: DirectoryEntry) -> None:
        """Рекурсивное удаление содержимого каталога"""
        dir_offset = self.data_offset + dir_entry.start_addr
        entries = self._read_dir_entries(dir_offset)

        for entry in entries:
            if entry.is_directory:
                self._delete_directory_contents(entry)
            else:
                self.free_file_blocks(entry.start_addr, entry.end_addr)

    def rename(self, old_path: str, new_name: str) -> None:
        """Переименование файла или каталога"""
        if len(new_name) > self.MAX_NAME_LENGTH:
            raise ValueError(f"Имя должно быть <= {self.MAX_NAME_LENGTH} символов")

        dir_offset, old_name = self._resolve_path(old_path)

        if not old_name:
            raise ValueError("Не указано старое имя")

        # Поиск старой записи
        result = self._find_entry_by_name(dir_offset, old_name)
        if not result:
            raise FileNotFoundError(f"'{old_name}' не найден")

        idx, entry = result

        # Проверка существования нового имени
        existing = self._find_entry_by_name(dir_offset, new_name)
        if existing:
            raise FileExistsError(f"'{new_name}' уже существует")

        # Обновление имени
        entry.name = new_name
        entry_data = self._create_dir_entry(entry)
        self._write_dir_entry(dir_offset, idx, entry_data)

    def move(self, src_path: str, dst_path: str) -> None:
        """Перемещение файла или каталога внутри файловой системы"""
        # Разрешаем исходный путь
        src_dir_offset, src_name = self._resolve_path(src_path)
        if not src_name:
            raise ValueError("Source path must point to a file or directory")

        # Получаем исходную запись
        src_result = self._find_entry_by_name(src_dir_offset, src_name)
        if not src_result:
            raise FileNotFoundError(f"Source '{src_name}' not found")

        src_idx, src_entry = src_result

        # Разрешаем целевой путь
        dst_dir_offset, dst_name = self._resolve_path(dst_path)

        # Если dst_name пустое, значит это путь к каталогу
        if not dst_name:
            # Проверяем, существует ли целевой каталог
            try:
                # Попытка получить записи каталога
                self._read_dir_entries(dst_dir_offset)
                # Если каталог существует, перемещаем с исходным именем
                dst_name = src_name
            except:
                raise FileNotFoundError(f"Target directory not found")

        # Проверяем, что целевой каталог существует
        # (уже проверили выше, если dst_name был пустым)

        # Проверяем, что мы не пытаемся переместить каталог внутрь самого себя
        if src_entry.is_directory:
            src_dir_path = self.data_offset + src_entry.start_addr
            # Получаем целевой каталог для проверки
            if src_dir_path == dst_dir_offset:
                raise ValueError("Cannot move directory into itself")

            # Проверяем рекурсивно
            self._check_circular_move(src_entry, dst_dir_offset, dst_name)

        # Проверяем, существует ли уже запись с таким именем в целевом каталоге
        existing = self._find_entry_by_name(dst_dir_offset, dst_name)
        if existing:
            raise FileExistsError(f"'{dst_name}' already exists in target directory")

        # Проверяем, есть ли место в целевом каталоге
        dst_slot_idx = self._find_free_dir_slot(dst_dir_offset)
        if dst_slot_idx is None:
            raise RuntimeError("No space in target directory")

        # Создаем новую запись в целевом каталоге
        src_entry.name = dst_name
        entry_data = self._create_dir_entry(src_entry)

        # Записываем в целевой каталог
        self._write_dir_entry(dst_dir_offset, dst_slot_idx, entry_data)

        # Удаляем из исходного каталога
        self._write_dir_entry(src_dir_offset, src_idx, b'\x00' * self.DIR_ENTRY_SIZE)

        # Если перемещаем каталог, нужно обновить записи "." и ".." если они есть
        if src_entry.is_directory:
            self._update_parent_references(src_entry, src_dir_offset, dst_dir_offset)

    def _check_circular_move(self, dir_entry: DirectoryEntry,
                             target_dir_offset: int, target_name: str) -> None:
        """Проверка на циклическое перемещение каталога"""
        # Если целевой каталог находится внутри перемещаемого каталога
        dir_offset = self.data_offset + dir_entry.start_addr
        entries = self._read_dir_entries(dir_offset)

        for entry in entries:
            if entry.name == target_name and entry.is_directory:
                # Нашли совпадение имени
                if self.data_offset + entry.start_addr == target_dir_offset:
                    raise ValueError("Cannot move directory into its own subdirectory")

            # Рекурсивная проверка для подкаталогов
            if entry.is_directory:
                sub_dir_offset = self.data_offset + entry.start_addr
                self._check_circular_move(entry, target_dir_offset, target_name)

    def _update_parent_references(self, dir_entry: DirectoryEntry,
                                  old_parent_offset: int, new_parent_offset: int) -> None:
        """Обновление ссылок на родительский каталог при перемещении каталога"""
        # Эта функция может быть реализована, если в файловой системе
        # есть специальные записи "." и ".." как в реальных ФС
        # В текущей реализации MyFS таких записей нет, поэтому оставляем заглушку
        pass
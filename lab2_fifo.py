import random
from collections import deque
from typing import List, Tuple, Dict, Any

PROCESS_FIELDS = [
    'pid', 'mean_cpu', 'sigma_cpu', 'mean_io', 'sigma_io',
    'total_cpu_time', 'total_wait_time', 'total_io_time',
    'completed_bursts', 'next_cpu_burst', 'ready_since', 'io_end_time'
]


def create_process(process_id: int, params: Tuple[float, float, float, float]) -> Dict[str, Any]:
    """Создает и возвращает словарь с параметрами процесса."""
    mu_cpu, sigma_cpu, mu_io, sigma_io = params

    return {
        'pid': process_id,
        'mean_cpu': mu_cpu,
        'sigma_cpu': sigma_cpu,
        'mean_io': mu_io,
        'sigma_io': sigma_io,
        'total_cpu_time': 0.0,
        'total_wait_time': 0.0,
        'total_io_time': 0.0,
        'completed_bursts': 0,
        'next_cpu_burst': None,
        'ready_since': 0.0,
        'io_end_time': None
    }


def generate_burst_time(mean: float, sigma: float) -> float:
    """Генерирует время burst'а с учетом минимального значения."""
    return max(1e-6, random.gauss(mean, sigma))


def execute_cpu_burst(process: Dict[str, Any], current_time: float) -> float:
    """Выполняет CPU burst и обновляет состояние процесса."""
    cpu_burst = process['next_cpu_burst']

    # Учет времени ожидания
    wait_time = current_time - process['ready_since']
    process['total_wait_time'] += wait_time

    # Обновление времени выполнения
    new_time = current_time + cpu_burst
    process['total_cpu_time'] += cpu_burst
    process['completed_bursts'] += 1

    return new_time


def schedule_io_operation(process: Dict[str, Any], current_time: float) -> None:
    """Планирует операцию ввода-вывода для процесса."""
    io_burst = generate_burst_time(process['mean_io'], process['sigma_io'])
    process['total_io_time'] += io_burst
    process['io_end_time'] = current_time + io_burst
    process['next_cpu_burst'] = None
    process['ready_since'] = None


def process_io_completions(processes: List[Dict[str, Any]], ready_queue: deque,
                           current_time: float, remaining_bursts: List[int]) -> None:
    """Обрабатывает завершение операций ввода-вывода."""
    for i, process in enumerate(processes):
        if process['io_end_time'] is None:
            continue

        if process['io_end_time'] <= current_time + 1e-9:
            process['io_end_time'] = None

            if remaining_bursts[i] > 0:
                # Генерируем новый CPU burst и добавляем в очередь
                cpu_burst = generate_burst_time(process['mean_cpu'], process['sigma_cpu'])
                process['next_cpu_burst'] = cpu_burst
                process['ready_since'] = current_time
                ready_queue.append(i)


def find_next_io_completion(processes: List[Dict[str, Any]]) -> float:
    """Находит время ближайшего завершения операции ввода-вывода."""
    io_end_times = [
        process['io_end_time']
        for process in processes
        if process['io_end_time'] is not None
    ]

    return min(io_end_times) if io_end_times else None


def print_results(processes: List[Dict[str, Any]]) -> None:
    """Выводит результаты симуляции для всех процессов."""
    for i, process in enumerate(processes):
        print(f"Процесс {i + 1}:")
        print(f"    Время выполнения на ЦП: {process['total_cpu_time']:.3f}")
        print(f"    Время ожидания: {process['total_wait_time']:.3f}")
        print(f"    Время ввода-вывода: {process['total_io_time']:.3f}")
        print(f"    Завершено циклов: {process['completed_bursts']}")
        print()


def simulate_fifo(num_processes: int, num_iterations: int,
                  process_params: List[Tuple[float, float, float, float]]) -> None:
    """
    Моделирование FIFO планировщика.

    Аргументы:
        num_processes (int): количество процессов
        num_iterations (int): количество CPU-бёрстов, которые должен выполнить КАЖДЫЙ процесс (N >= 1000)
        process_params (list): список кортежей (mu_cpu, sigma_cpu, mu_io, sigma_io) для каждого процесса
    """
    # Инициализация процессов
    processes = [
        create_process(i, process_params[i])
        for i in range(num_processes)
    ]

    current_time = 0.0
    ready_queue = deque()
    remaining_bursts = [num_iterations] * num_processes

    # Инициализация всех процессов как готовых
    for i in range(num_processes):
        mean_cpu = process_params[i][0]
        sigma_cpu = process_params[i][1]
        processes[i]['next_cpu_burst'] = generate_burst_time(mean_cpu, sigma_cpu)
        processes[i]['ready_since'] = 0.0
        ready_queue.append(i)

    # Основной цикл симуляции
    while any(bursts > 0 for bursts in remaining_bursts):
        if ready_queue:
            process_id = ready_queue.popleft()
            process = processes[process_id]

            if remaining_bursts[process_id] <= 0:
                continue

            # Выполнение CPU burst
            current_time = execute_cpu_burst(process, current_time)
            remaining_bursts[process_id] -= 1

            # Планирование I/O
            schedule_io_operation(process, current_time)

        else:
            # Переход к ближайшему завершению I/O
            next_io_time = find_next_io_completion(processes)
            if next_io_time is None:
                break

            current_time = next_io_time
            process_io_completions(processes, ready_queue, current_time, remaining_bursts)

    # Вывод результатов
    print_results(processes)


# Пример запуска
if __name__ == "__main__":
    random.seed(42)  # для воспроизводимости

    PROCESS_PARAMETERS = [
        (5, 1, 1, 1),
        (7, 1, 1, 1),
        (10, 1, 1, 1)
    ]

    simulate_fifo(
        num_processes=3,
        num_iterations=1000,
        process_params=PROCESS_PARAMETERS
    )
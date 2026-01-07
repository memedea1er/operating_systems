import random
import heapq
from dataclasses import dataclass, field
from typing import List, Tuple, Optional


@dataclass
class Process:
    """Класс для представления процесса в планировщике SJF."""
    pid: int
    mean_cpu: float
    sigma_cpu: float
    mean_io: float
    sigma_io: float

    total_cpu_time: float = 0.0
    total_wait_time: float = 0.0
    total_io_time: float = 0.0
    completed_bursts: int = 0

    io_end_time: Optional[float] = None
    ready_since: float = 0.0

    def generate_cpu_burst(self) -> float:
        """Генерирует следующий CPU burst с учетом ограничений."""
        return max(1e-6, random.gauss(self.mean_cpu, self.sigma_cpu))

    def generate_io_burst(self) -> float:
        """Генерирует следующий IO burst с учетом ограничений."""
        return max(1e-6, random.gauss(self.mean_io, self.sigma_io))


@dataclass(order=True)
class ProcessBurst:
    """Элемент очереди готовых процессов для SJF."""
    cpu_burst: float
    insertion_order: int
    pid: int = field(compare=False)


class SimulationState:
    """Класс для управления состоянием симуляции."""

    def __init__(self, num_processes: int, num_iterations: int):
        self.current_time = 0.0
        self.ready_queue: List[ProcessBurst] = []
        self.processes: List[Process] = []
        self.remaining_bursts = [num_iterations] * num_processes
        self.insertion_counter = 0

    def add_to_ready_queue(self, pid: int, cpu_burst: float) -> None:
        """Добавляет процесс в очередь готовых процессов."""
        self.insertion_counter += 1
        process_burst = ProcessBurst(cpu_burst, self.insertion_counter, pid)
        heapq.heappush(self.ready_queue, process_burst)
        self.processes[pid].ready_since = self.current_time

    def get_next_process(self) -> Optional[ProcessBurst]:
        """Получает следующий процесс для выполнения."""
        if not self.ready_queue:
            return None
        return heapq.heappop(self.ready_queue)

    def has_ready_processes(self) -> bool:
        """Проверяет, есть ли готовые процессы."""
        return len(self.ready_queue) > 0

    def has_remaining_bursts(self) -> bool:
        """Проверяет, остались ли незавершенные burst'ы."""
        return any(r > 0 for r in self.remaining_bursts)

    def mark_burst_completed(self, pid: int) -> None:
        """Отмечает завершение burst'а процесса."""
        self.remaining_bursts[pid] -= 1


class ProcessExecutor:
    """Класс для выполнения операций над процессами."""

    @staticmethod
    def execute_cpu_burst(process: Process, cpu_burst: float, current_time: float) -> float:
        """Выполняет CPU burst для процесса."""
        wait_time = current_time - process.ready_since
        process.total_wait_time += wait_time

        new_time = current_time + cpu_burst
        process.total_cpu_time += cpu_burst
        process.completed_bursts += 1

        return new_time

    @staticmethod
    def schedule_io(process: Process, current_time: float) -> None:
        """Планирует операцию ввода-вывода."""
        io_burst = process.generate_io_burst()
        process.total_io_time += io_burst
        process.io_end_time = current_time + io_burst


class IOCompletionHandler:
    """Класс для обработки завершения операций ввода-вывода."""

    @staticmethod
    def find_next_io_completion(processes: List[Process]) -> Optional[float]:
        """Находит ближайшее время завершения I/O."""
        io_ends = [p.io_end_time for p in processes if p.io_end_time is not None]
        return min(io_ends) if io_ends else None

    @staticmethod
    def process_completed_ios(processes: List[Process],
                              state: SimulationState,
                              current_time: float) -> None:
        """Обрабатывает процессы, завершившие I/O."""
        for pid, process in enumerate(processes):
            if process.io_end_time is not None and process.io_end_time <= current_time + 1e-9:
                process.io_end_time = None
                if state.remaining_bursts[pid] > 0:
                    cpu_burst = process.generate_cpu_burst()
                    state.add_to_ready_queue(pid, cpu_burst)


class SJFScheduler:
    """Класс для моделирования невытесняющего SJF планировщика."""

    def __init__(self, num_processes: int, num_iterations: int,
                 process_params: List[Tuple[float, float, float, float]]):
        self.num_processes = num_processes
        self.num_iterations = num_iterations
        self.process_params = process_params

        self.state = SimulationState(num_processes, num_iterations)
        self.executor = ProcessExecutor()
        self.io_handler = IOCompletionHandler()

        self._initialize_processes()

    def _initialize_processes(self) -> None:
        """Инициализирует процессы на основе переданных параметров."""
        for i, (mu_cpu, sigma_cpu, mu_io, sigma_io) in enumerate(self.process_params):
            process = Process(
                pid=i,
                mean_cpu=mu_cpu,
                sigma_cpu=sigma_cpu,
                mean_io=mu_io,
                sigma_io=sigma_io
            )
            self.state.processes.append(process)

        # Все процессы изначально готовы
        for i in range(self.num_processes):
            process = self.state.processes[i]
            cpu_burst = process.generate_cpu_burst()
            self.state.add_to_ready_queue(i, cpu_burst)

    def run(self) -> List[Process]:
        """Запускает симуляцию SJF и возвращает процессы с результатами."""
        while self.state.has_remaining_bursts():
            if self.state.has_ready_processes():
                self._execute_next_ready_process()
            else:
                self._handle_io_completions()

        return self.state.processes

    def _execute_next_ready_process(self) -> None:
        """Выполняет следующий готовый процесс."""
        process_burst = self.state.get_next_process()
        if process_burst is None:
            return

        pid = process_burst.pid

        if self.state.remaining_bursts[pid] <= 0:
            return

        process = self.state.processes[pid]

        # Выполняем CPU burst
        new_time = self.executor.execute_cpu_burst(
            process,
            process_burst.cpu_burst,
            self.state.current_time
        )
        self.state.current_time = new_time

        # Планируем I/O
        self.executor.schedule_io(process, self.state.current_time)

        # Отмечаем завершение burst'а
        self.state.mark_burst_completed(pid)

    def _handle_io_completions(self) -> None:
        """Обрабатывает завершение операций ввода-вывода."""
        next_io_time = self.io_handler.find_next_io_completion(self.state.processes)
        if next_io_time is None:
            return

        self.state.current_time = next_io_time
        self.io_handler.process_completed_ios(self.state.processes, self.state, self.state.current_time)


def print_results(processes: List[Process]) -> None:
    """Выводит результаты симуляции в читаемом формате."""
    for process in processes:
        print(f"Процесс {process.pid + 1}:")
        print(f"  Время выполнения на ЦП: {process.total_cpu_time:.3f}")
        print(f"  Время ожидания: {process.total_wait_time:.3f}")
        print(f"  Время ввода-вывода: {process.total_io_time:.3f}")
        print(f"  Завершено циклов: {process.completed_bursts}")
        print()


def simulate_sjf(num_processes: int, num_iterations: int,
                 process_params: List[Tuple[float, float, float, float]]) -> List[Process]:
    """
    Моделирование невытесняющего SJF планировщика.

    Аргументы:
        num_processes (int): количество процессов
        num_iterations (int): количество CPU-бёрстов для каждого процесса (N >= 1000)
        process_params (list): список кортежей (mu_cpu, sigma_cpu, mu_io, sigma_io) для каждого процесса

    Возвращает:
        List[Process]: процессы с результатами выполнения
    """
    scheduler = SJFScheduler(num_processes, num_iterations, process_params)
    return scheduler.run()


if __name__ == "__main__":
    # Настройка для воспроизводимости
    random.seed(42)

    # Параметры процессов: (mu_cpu, sigma_cpu, mu_io, sigma_io)
    process_params = [
        (5, 1, 1, 1),
        (7, 1, 1, 1),
        (10, 1, 1, 1)
    ]

    # Запуск симуляции
    processes = simulate_sjf(
        num_processes=3,
        num_iterations=1000,
        process_params=process_params
    )

    # Вывод результатов (полностью сохранен оригинальный формат)
    print_results(processes)
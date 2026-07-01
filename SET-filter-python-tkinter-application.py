import tkinter as tk
from tkinter import filedialog, messagebox
import os

# Глобальная переменная для хранения уникальных токенов
unique_tokens = []


def setup_clipboard_bindings(widget):
    """Настроить привязки для копирования/вставки/вырезания и SelectAll."""

    def gen(event_name):
        return lambda e: (widget.event_generate(event_name), "break")

    # Windows/Linux: Ctrl
    widget.bind("<Control-c>", gen("<<Copy>>"))
    widget.bind("<Control-v>", gen("<<Paste>>"))
    widget.bind("<Control-x>", gen("<<Cut>>"))
    widget.bind("<Control-a>", lambda e: (widget.tag_add("sel", "1.0", "end"), "break"))

    # macOS: Command
    widget.bind("<Command-c>", gen("<<Copy>>"))
    widget.bind("<Command-v>", gen("<<Paste>>"))
    widget.bind("<Command-x>", gen("<<Cut>>"))
    widget.bind("<Command-a>", lambda e: (widget.tag_add("sel", "1.0", "end"), "break"))

    # При клике — ставим фокус в виджет
    widget.bind("<Button-1>", lambda e: widget.focus_set())

    # Контекстное меню (правый клик)
    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_separator()
    menu.add_command(label="Выделить всё", command=lambda: widget.tag_add("sel", "1.0", "end"))

    def show_menu(event):
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    widget.bind("<Button-3>", show_menu)
    widget.bind("<Control-Button-1>", show_menu)  # для macOS


def parse_tokens_from_file(filepath):
    """
    Читает файл, извлекает все токены, разделённые пробелами/переводами строк.
    Возвращает список строк (токенов). Принимает и числа, и символы, и слова.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()

    # Разбиваем по любым пробельным символам (пробел, табуляция, перевод строки)
    parts = text.split()
    return parts


def get_unique_sorted(tokens):
    """
    Возвращает отсортированный список уникальных токенов (SET-фильтрация).
    Сортировка: сначала числа по значению, затем строки по алфавиту.
    """
    numbers = []
    strings = []

    for t in tokens:
        try:
            # Пробуем преобразовать в float для числовой сортировки
            num = float(t)
            # Если число целое, храним как int для красивого вывода
            if num == int(num):
                numbers.append(int(num))
            else:
                numbers.append(num)
        except ValueError:
            strings.append(t)

    # Уникальные числа (сортируем по значению)
    unique_numbers = sorted(set(numbers), key=lambda x: (isinstance(x, str), x))
    # Уникальные строки (сортируем по алфавиту, case-insensitive)
    unique_strings = sorted(set(strings), key=str.lower)

    return unique_numbers, unique_strings


def load_and_filter():
    """Открывает файл, извлекает токены, фильтрует уникальные (SET) и заполняет табло."""
    global unique_tokens

    path = filedialog.askopenfilename(
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )
    if not path:
        return

    try:
        tokens = parse_tokens_from_file(path)
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось прочитать файл: {e}")
        return

    if not tokens:
        messagebox.showwarning("Пусто", "Файл не содержит токенов.")
        return

    # SET-фильтрация: только уникальные значения
    unique_numbers, unique_strings = get_unique_sorted(tokens)
    unique_tokens = unique_numbers + unique_strings

    # Вывод в табло
    text_widget.config(state="normal")
    text_widget.delete("1.0", tk.END)

    lines = []

    if unique_numbers:
        chunk_size = 15
        for i in range(0, len(unique_numbers), chunk_size):
            chunk = unique_numbers[i : i + chunk_size]
            lines.append("  ".join(str(n) for n in chunk))
        lines.append("")

    if unique_strings:
        chunk_size = 10
        for i in range(0, len(unique_strings), chunk_size):
            chunk = unique_strings[i : i + chunk_size]
            lines.append("  ".join(chunk))
        lines.append("")

    if not lines:
        lines.append("(нет данных)")

    text_widget.insert("1.0", "\n".join(lines))

    # Статистика
    total_unique = len(unique_numbers) + len(unique_strings)
    duplicates_removed = len(tokens) - total_unique
    status_var.set(
        f"Загружено токенов: {len(tokens)} | Уникальных: {total_unique} "
        f"(чисел: {len(unique_numbers)}, строк: {len(unique_strings)}) | "
        f"Удалено дубликатов: {duplicates_removed}"
    )

    # Автосохранение на рабочий стол
    auto_save_to_desktop()


def auto_save_to_desktop():
    """Автоматически сохраняет результат на рабочий стол."""
    global unique_tokens

    if not unique_tokens:
        return

    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    # fallback для русской Windows
    if not os.path.exists(desktop):
        desktop = os.path.join(os.path.expanduser("~"), "Рабочий стол")

    filename = os.path.join(desktop, "уникальные_токены.txt")

    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(" ".join(str(t) for t in unique_tokens))
        status_var.set(
            status_var.get() + f" | Сохранено на рабочий стол: уникальные_токены.txt"
        )
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось сохранить на рабочий стол:\n{e}")


def save_text_to_file():
    """Сохраняет содержимое текстового поля в выбранный файл (.txt)."""
    txt = text_widget.get("1.0", tk.END).strip()
    if not txt:
        messagebox.showwarning("Пусто", "Нечего сохранять — текстовое поле пусто.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Сохранить уникальные токены как...",
    )
    if not file_path:
        return

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(txt)
        messagebox.showinfo("Сохранено", f"Файл сохранён:\n{file_path}")
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось сохранить файл:\n{e}")


def clear_text():
    """Очищает табло."""
    global unique_tokens
    unique_tokens = []
    text_widget.config(state="normal")
    text_widget.delete("1.0", tk.END)
    status_var.set("Готов")


# --- GUI ---
root = tk.Tk()
root.title("SET-фильтр: выделение уникальных токенов (числа + символы)")
root.geometry("900x650")

# --- Верхняя панель ---
top_frame = tk.Frame(root)
top_frame.pack(fill=tk.X, padx=8, pady=6)

load_btn = tk.Button(
    top_frame, text="Загрузить файл с токенами", command=load_and_filter
)
load_btn.pack(side=tk.LEFT, padx=(0, 6))

clear_btn = tk.Button(top_frame, text="Очистить табло", command=clear_text)
clear_btn.pack(side=tk.LEFT, padx=(0, 6))

save_btn = tk.Button(top_frame, text="Сохранить как .txt", command=save_text_to_file)
save_btn.pack(side=tk.LEFT)

# --- Текстовая область для результата ---
text_frame = tk.Frame(root)
text_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

text_widget = tk.Text(text_frame, wrap=tk.WORD, font=("Consolas", 11))
yscroll = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
xscroll = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=text_widget.xview)
text_widget.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
yscroll.pack(side=tk.RIGHT, fill=tk.Y)
xscroll.pack(side=tk.BOTTOM, fill=tk.X)
text_widget.pack(fill=tk.BOTH, expand=True)

# Привязки буфера обмена и контекстное меню
setup_clipboard_bindings(text_widget)

# --- Статус-бар ---
status_var = tk.StringVar(value="Готов")
status_bar = tk.Label(
    root,
    textvariable=status_var,
    anchor="w",
    relief=tk.SUNKEN,
    font=("Segoe UI", 10),
)
status_bar.pack(fill=tk.X, padx=0, pady=0)

# --- Подсказка ---
hint = tk.Label(
    root,
    text=(
        "Загрузите текстовый файл с любыми токенами (числа, слова, символы) через пробел. "
        "Программа выделит все уникальные значения (SET-фильтр) и автоматически сохранит "
        "результат на рабочий стол в файл «уникальные_токены.txt»."
    ),
    anchor="w",
    font=("Segoe UI", 9),
)
hint.pack(fill=tk.X, padx=8, pady=(0, 8))

root.mainloop()

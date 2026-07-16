def number_to_words(n):
    units = [
        "",
        "один",
        "два",
        "три",
        "четыре",
        "пять",
        "шесть",
        "семь",
        "восемь",
        "девять",
    ]
    teens = [
        "десять",
        "одиннадцать",
        "двенадцать",
        "тринадцать",
        "четырнадцать",
        "пятнадцать",
        "шестнадцать",
        "семнадцать",
        "восемнадцать",
        "девятнадцать",
    ]
    tens = [
        "",
        "",
        "двадцать",
        "тридцать",
        "сорок",
        "пятьдесят",
        "шестьдесят",
        "семьдесят",
        "восемьдесят",
        "девяносто",
    ]
    hundreds = [
        "",
        "сто",
        "двести",
        "триста",
        "четыреста",
        "пятьсот",
        "шестьсот",
        "семьсот",
        "восемьсот",
        "девятьсот",
    ]

    if n == 0:
        return "ноль"
    words = []
    # Обработка сотен
    hundreds_digit = n // 100
    if hundreds_digit > 0:
        words.append(hundreds[hundreds_digit])
    n %= 100
    # Обработка десятков и единиц
    if n >= 20:
        words.append(tens[n // 10])
        n %= 10
    if n >= 10:
        words.append(teens[n - 10])
        n = 0  # Обнуляем, чтобы не добавить единицы
    if n > 0:
        words.append(units[n])
    return " ".join(words).strip()


def get_age_suffix(n):
    if n % 100 in {11, 12, 13, 14}:
        return "лет"
    remainder = n % 10
    if remainder == 1:
        return "год"
    elif 2 <= remainder <= 4:
        return "года"
    else:
        return "лет"


def age_to_words(n):
    # Проверка и преобразование ввода
    if isinstance(n, str):
        if not n.isdigit():
            raise ValueError("Некорректный ввод")
        n = int(n)
    elif not isinstance(n, int) or n < 0:
        raise ValueError("Возраст должен быть неотрицательным целым числом")

    words = number_to_words(n)
    words = words.title()
    suffix = get_age_suffix(n)
    return f"{words} {suffix}"


def is_valid_age(text: str):
    text = text.strip()
    if not text.isdigit():
        return False
    age = int(text)
    return 0 <= age <= 18


def validate_achievements(text: str) -> dict:
    input_text = str(text) if text is not None else ""
    achievements = [item.strip() for item in input_text.split(",")]

    # Проверка на пустые элементы
    if any(not item for item in achievements):
        return False, "Достижения не могут быть пустыми или содержать лишние запятые."

    # Проверка количества достижений
    if not 1 <= len(achievements) <= 6:
        return False, "Должно быть от 1 до 6 достижений."

    # Проверка длины каждого достижения
    for item in achievements:
        if len(item) > 30:
            return False, f'Достижение "{item}" превышает 30 символов.'

    return True, "Валидация успешно пройдена."

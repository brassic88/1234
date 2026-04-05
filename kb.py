import calendar
from datetime import datetime
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Моё расписание", callback_data="view_sched")],
        [InlineKeyboardButton(text="📝 Добавить пару", callback_data="add_lesson")],
        [InlineKeyboardButton(text="➕ Новое событие/Дедлайн", callback_data="add_task")],
        [InlineKeyboardButton(text="⏳ Все задачи", callback_data="view_tasks")]
    ])

def days_kb(prefix):
    # Добавили воскресенье и русские названия
    days = [("Пн", "Пн"), ("Вт", "Вт"), ("Ср", "Ср"), ("Чт", "Чт"), ("Пт", "Пт"), ("Сб", "Сб"), ("Вс", "Вс")]
    btns = []
    row = []
    for d in days:
        row.append(InlineKeyboardButton(text=d[0], callback_data=f"{prefix}_{d[1]}"))
        if len(row) == 4:
            btns.append(row); row = []
    if row: btns.append(row)
    btns.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="to_main")])
    return InlineKeyboardMarkup(inline_keyboard=btns)

def subjects_kb():
    subs = ["Математика", "Русский яз.", "Литература", "Общество", "Физика", "Химия", "История", "Английский"]
    btns = []
    row = []
    for s in subs:
        row.append(InlineKeyboardButton(text=s, callback_data=f"sub_{s}"))
        if len(row) == 2:
            btns.append(row); row = []
    btns.append([InlineKeyboardButton(text="⌨️ Свой вариант", callback_data="sub_custom")])
    return InlineKeyboardMarkup(inline_keyboard=btns)

def categories_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎓 Учёба", callback_data="cat_Учёба"),
         InlineKeyboardButton(text="💼 Работа", callback_data="cat_Работа")],
        [InlineKeyboardButton(text="🌈 Другое", callback_data="cat_custom")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="to_main")]
    ])

def time_kb():
    times = ["08:30", "10:15", "12:00", "14:00", "15:45", "17:30", "19:00"]
    btns = []
    row = []
    for t in times:
        row.append(InlineKeyboardButton(text=t, callback_data=f"time_{t}"))
        if len(row) == 3:
            btns.append(row); row = []
    if row: btns.append(row)
    btns.append([InlineKeyboardButton(text="⌨️ Своё время", callback_data="time_custom")])
    return InlineKeyboardMarkup(inline_keyboard=btns)

def calendar_kb(prefix):
    now = datetime.now()
    month, year = now.month, now.year
    kb = [[InlineKeyboardButton(text=f"{calendar.month_name[month]} {year}", callback_data="ignore")]]
    month_calendar = calendar.monthcalendar(year, month)
    for week in month_calendar:
        row = []
        for day in week:
            if day == 0: row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                row.append(InlineKeyboardButton(text=str(day), callback_data=f"{prefix}_{date_str}"))
        kb.append(row)
    return InlineKeyboardMarkup(inline_keyboard=kb)
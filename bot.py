import asyncio
from aiogram import Bot, Dispatcher, Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta

import config, db, kb

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()
router = Router()
scheduler = AsyncIOScheduler()
database = db.db

class Form(StatesGroup):
    add_l_day = State(); add_l_sub = State()
    add_t_cat = State(); add_t_title = State()
    add_t_date = State(); add_t_time = State()

async def remind(user_id, title):
    try:
        await bot.send_message(user_id, f"🔔 <b>НАПОМИНАНИЕ!</b>\nЧерез час дедлайн: <u>{title}</u>", parse_mode="HTML")
    except: pass

@router.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🎓 Привет! Я твой учебный ассистент.", reply_markup=kb.main_menu())

@router.callback_query(F.data == "to_main")
async def to_main(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("Главное меню:", reply_markup=kb.main_menu())

# --- РАСПИСАНИЕ ---
@router.callback_query(F.data == "add_lesson")
async def add_l(call: types.CallbackQuery, state: FSMContext):
    await call.message.edit_text("Выбери день недели:", reply_markup=kb.days_kb("al"))
    await state.set_state(Form.add_l_day)

@router.callback_query(F.data.startswith("al_"), Form.add_l_day)
async def add_l_day_sel(call: types.CallbackQuery, state: FSMContext):
    await state.update_data(day=call.data.split("_")[1])
    await call.message.edit_text("Выбери предмет:", reply_markup=kb.subjects_kb())
    await state.set_state(Form.add_l_sub)

@router.callback_query(F.data.startswith("sub_"), Form.add_l_sub)
async def add_l_sub_sel(call: types.CallbackQuery, state: FSMContext):
    sub = call.data.split("_")[1]
    if sub == "custom":
        await call.message.answer("Напиши название предмета:")
        return
    data = await state.get_data()
    database.add_lesson(call.from_user.id, data['day'], sub)
    await call.message.answer(f"✅ Добавлено: {sub} ({data['day']})", reply_markup=kb.main_menu())
    await state.clear()

@router.message(Form.add_l_sub)
async def add_l_custom(message: types.Message, state: FSMContext):
    data = await state.get_data()
    database.add_lesson(message.from_user.id, data['day'], message.text)
    await message.answer(f"✅ Добавлено: {message.text} ({data['day']})", reply_markup=kb.main_menu())
    await state.clear()

@router.callback_query(F.data == "view_sched")
async def view_s(call: types.CallbackQuery):
    await call.message.edit_text("На какой день показать?", reply_markup=kb.days_kb("vs"))

@router.callback_query(F.data.startswith("vs_"))
async def view_s_day(call: types.CallbackQuery):
    day = call.data.split("_")[1]
    lessons = database.get_schedule(call.from_user.id, day)
    text = f"📅 <b>Расписание на {day}:</b>\n\n"
    if not lessons: text += "Пар нет! 😎"
    else:
        for i, l in enumerate(lessons, 1): text += f"{i}. {l[0]}\n"
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=kb.main_menu())

# --- ЗАДАЧИ И ДЕДЛАЙНЫ ---
@router.callback_query(F.data == "view_tasks")
async def view_tasks(call: types.CallbackQuery):
    database.cursor.execute("SELECT category, title, date, time FROM tasks WHERE user_id = ? ORDER BY date", (call.from_user.id,))
    tasks = database.cursor.fetchall()
    if not tasks:
        await call.message.edit_text("Задач нет! 🎉", reply_markup=kb.main_menu())
        return
    text = "⏳ <b>Твои дедлайны:</b>\n\n"
    for t in tasks: text += f"📍 [{t[0]}] {t[1]}\n🗓 {t[2]} в {t[3]}\n\n"
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=kb.main_menu())

@router.callback_query(F.data == "add_task")
async def add_t(call: types.CallbackQuery, state: FSMContext):
    await call.message.edit_text("Выбери категорию:", reply_markup=kb.categories_kb())
    await state.set_state(Form.add_t_cat)

@router.callback_query(F.data.startswith("cat_"), Form.add_t_cat)
async def add_t_cat(call: types.CallbackQuery, state: FSMContext):
    cat = call.data.split("_")[1]
    if cat == "custom":
        await call.message.answer("Напиши свою категорию:")
        return
    await state.update_data(cat=cat)
    await call.message.answer("Введите название задачи:")
    await state.set_state(Form.add_t_title)

@router.message(Form.add_t_cat)
async def add_t_cat_custom(message: types.Message, state: FSMContext):
    await state.update_data(cat=message.text)
    await message.answer("Введите название задачи:")
    await state.set_state(Form.add_t_title)

@router.message(Form.add_t_title)
async def add_t_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("Выбери дату:", reply_markup=kb.calendar_kb("atd"))
    await state.set_state(Form.add_t_date)

@router.callback_query(F.data.startswith("atd_"), Form.add_t_date)
async def add_t_date(call: types.CallbackQuery, state: FSMContext):
    await state.update_data(date=call.data.split("_")[1])
    await call.message.edit_text("Выбери время:", reply_markup=kb.time_kb())
    await state.set_state(Form.add_t_time)

@router.callback_query(F.data.startswith("time_"), Form.add_t_time)
async def add_t_time_select(call: types.CallbackQuery, state: FSMContext):
    time_val = call.data.split("_")[1]
    if time_val == "custom":
        await call.message.answer("Введите время (ЧЧ:ММ):")
        return
    await finish_task(call.message, state, time_val, call.from_user.id)

@router.message(Form.add_t_time)
async def add_t_time_manual(message: types.Message, state: FSMContext):
    await finish_task(message, state, message.text, message.from_user.id)

async def finish_task(msg_obj, state, time, uid):
    data = await state.get_data()
    database.add_task(uid, data['cat'], data['title'], data['date'], time)
    try:
        run_dt = datetime.strptime(f"{data['date']} {time}", "%Y-%m-%d %H:%M") - timedelta(hours=1)
        if run_dt > datetime.now():
            scheduler.add_job(remind, 'date', run_date=run_dt, args=[uid, data['title']])
    except: pass
    res = f"✅ Задача '{data['title']}' сохранена!"
    if isinstance(msg_obj, types.Message): await msg_obj.answer(res, reply_markup=kb.main_menu())
    else: await msg_obj.edit_text(res, reply_markup=kb.main_menu())
    await state.clear()

async def main():
    dp.include_router(router)
    scheduler.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
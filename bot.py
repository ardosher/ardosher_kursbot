import logging
import asyncio
import aiohttp
import re
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# ---------------- SOZLAMALAR (CONFIG) ----------------
# Railway Environment Variable dan oladi, topa olmasa shu yerdagi tokenni ishlatadi
API_TOKEN = os.getenv("BOT_TOKEN", "8661047983:AAGJ5s7RlZ-siKTglkYlWlDCAzELRx-ALx8")

# Telegram Stars narxi (taxminan $0.02 atrofida, o'zgarmas qilib olinadi yoki admin o'zgartiradi)
STARS_PRICE_USD = 0.022


# ---------------- VALYUTA OLISH ----------------
async def get_cbu_rates():
    """O'zbekiston Markaziy Bankidan Valyuta kurslarini oladi"""
    rates = {"USD": 12600.00, "EUR": 13500.00, "RUB": 135.00}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for item in data:
                        if item["Ccy"] in ["USD", "EUR", "RUB"]:
                            rates[item["Ccy"]] = float(item["Rate"])
    except Exception as e:
        logging.error(f"Valyuta kurslarini olishda xatolik: {e}")
    return rates


async def get_crypto_prices():
    """CoinGecko dan kripto narxlarini (USD da) oladi"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=the-open-network,bitcoin,tether&vs_currencies=usd"
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return {
                        "ton": float(data.get("the-open-network", {}).get("usd", 5.0)),
                        "btc": float(data.get("bitcoin", {}).get("usd", 60000.0)),
                        "usdt": float(data.get("tether", {}).get("usd", 1.0)),
                    }
    except Exception as e:
        logging.error(f"Kripto narxlarini olishda xatolik: {e}")
    return {"ton": 5.0, "btc": 60000.0, "usdt": 1.0}  # Zaxira narxlar


# ---------------- BOT INITIALIZATION ----------------
logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher(storage=MemoryStorage())


# ---------------- STATES ----------------
class Calc(StatesGroup):
    usd = State()
    eur = State()
    rub = State()
    ton = State()
    btc = State()
    usdt = State()
    stars = State()


# ---------------- KEYBOARDS ----------------
def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🇺🇸 Dollar hisoblash"))
    builder.add(KeyboardButton(text="🇪🇺 Yevro hisoblash"))
    builder.add(KeyboardButton(text="🇷🇺 Rubl hisoblash"))
    builder.add(KeyboardButton(text="💎 TON hisoblash"))
    builder.add(KeyboardButton(text="🟠 Bitcoin hisoblash"))
    builder.add(KeyboardButton(text="🟢 USDT hisoblash"))
    builder.add(KeyboardButton(text="⭐️ Stars hisoblash"))
    builder.add(KeyboardButton(text="📊 Kurslar"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


# ---------------- HANDLERS ----------------


@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await message.answer(
        "Assalomu alaykum! Valyuta va Kripto kalkulyator botiga xush kelibsiz.\n\nQuyidagi tugmalardan birini tanlang:",
        reply_markup=get_main_menu(),
    )


# ---------------- VALYUTA HISOBLASH ----------------
# 1. DOLLAR
@dp.message(F.text == "🇺🇸 Dollar hisoblash")
async def ask_usd_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.usd)
    await message.answer("Dollar miqdorini kiriting (masalan: 100):")


@dp.message(Calc.usd)
async def calc_usd(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting!")
        return

    amount = float(message.text)
    rates = await get_cbu_rates()
    rate = rates.get("USD", 12600.0)
    total_sum = amount * rate

    text = (
        f"🇺🇸 <b>{amount:,.0f} Dollar</b>\n"
        f"💱 Kurs: {rate:,.0f} so'm\n"
        f"🇺🇿 <b>Jami: {total_sum:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 1.1 YEVRO
@dp.message(F.text == "🇪🇺 Yevro hisoblash")
async def ask_eur_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.eur)
    await message.answer("Yevro miqdorini kiriting (masalan: 100):")


@dp.message(Calc.eur)
async def calc_eur(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting!")
        return

    amount = float(message.text)
    rates = await get_cbu_rates()
    rate = rates.get("EUR", 13500.0)
    total_sum = amount * rate

    text = (
        f"🇪🇺 <b>{amount:,.0f} Yevro</b>\n"
        f"💱 Kurs: {rate:,.0f} so'm\n"
        f"🇺🇿 <b>Jami: {total_sum:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 1.2 RUBL
@dp.message(F.text == "🇷🇺 Rubl hisoblash")
async def ask_rub_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.rub)
    await message.answer("Rubl miqdorini kiriting (masalan: 1000):")


@dp.message(Calc.rub)
async def calc_rub(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting!")
        return

    amount = float(message.text)
    rates = await get_cbu_rates()
    rate = rates.get("RUB", 135.0)
    total_sum = amount * rate

    text = (
        f"🇷🇺 <b>{amount:,.0f} Rubl</b>\n"
        f"💱 Kurs: {rate:,.2f} so'm\n"
        f"🇺🇿 <b>Jami: {total_sum:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 2. TON
@dp.message(F.text == "💎 TON hisoblash")
async def ask_ton_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.ton)
    await message.answer("TON miqdorini kiriting (masalan: 10):")


@dp.message(Calc.ton)
async def calc_ton(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text)
    except ValueError:
        await message.answer("Iltimos, to'g'ri raqam kiriting (masalan: 5.5 yoki 10)!")
        return

    prices = await get_crypto_prices()
    ton_usd_price = prices["ton"]
    rates = await get_cbu_rates()
    usd_uzs_rate = rates.get("USD", 12600.0)

    total_usd = amount * ton_usd_price
    total_uzs = total_usd * usd_uzs_rate

    text = (
        f"💎 <b>{amount} TON</b>\n"
        f"💵 Narxi (USD): ${ton_usd_price:.2f}\n"
        f"🇺🇸 Jami Dollar: ${total_usd:.2f}\n"
        f"🇺🇿 <b>Jami So'm: {total_uzs:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 2.1 BITCOIN
@dp.message(F.text == "🟠 Bitcoin hisoblash")
async def ask_btc_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.btc)
    await message.answer("Bitcoin miqdorini kiriting (masalan: 0.05):")


@dp.message(Calc.btc)
async def calc_btc(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text)
    except ValueError:
        await message.answer("Iltimos, to'g'ri raqam kiriting!")
        return

    prices = await get_crypto_prices()
    btc_usd_price = prices["btc"]
    rates = await get_cbu_rates()
    usd_uzs_rate = rates.get("USD", 12600.0)

    total_usd = amount * btc_usd_price
    total_uzs = total_usd * usd_uzs_rate

    text = (
        f"🟠 <b>{amount} BTC</b>\n"
        f"💵 Narxi (USD): ${btc_usd_price:,.2f}\n"
        f"🇺🇸 Jami Dollar: ${total_usd:,.2f}\n"
        f"🇺🇿 <b>Jami So'm: {total_uzs:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 2.2 USDT
@dp.message(F.text == "🟢 USDT hisoblash")
async def ask_usdt_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.usdt)
    await message.answer("USDT miqdorini kiriting (masalan: 100):")


@dp.message(Calc.usdt)
async def calc_usdt(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text)
    except ValueError:
        await message.answer("Iltimos, to'g'ri raqam kiriting!")
        return

    prices = await get_crypto_prices()
    usdt_usd_price = prices["usdt"]
    rates = await get_cbu_rates()
    usd_uzs_rate = rates.get("USD", 12600.0)

    total_usd = amount * usdt_usd_price
    total_uzs = total_usd * usd_uzs_rate

    text = (
        f"🟢 <b>{amount} USDT</b>\n"
        f"💵 Narxi (USD): ${usdt_usd_price:.2f}\n"
        f"🇺🇸 Jami Dollar: ${total_usd:.2f}\n"
        f"🇺🇿 <b>Jami So'm: {total_uzs:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 3. STARS
@dp.message(F.text == "⭐️ Stars hisoblash")
async def ask_stars_amount(message: types.Message, state: FSMContext):
    await state.set_state(Calc.stars)
    await message.answer("Stars (yulduzlar) sonini kiriting (masalan: 500):")


@dp.message(Calc.stars)
async def calc_stars(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat butun raqam kiriting!")
        return

    amount = int(message.text)
    rates = await get_cbu_rates()
    usd_uzs_rate = rates.get("USD", 12600.0)

    # Stars narxi formulasi
    total_usd = amount * STARS_PRICE_USD
    total_uzs = total_usd * usd_uzs_rate

    text = (
        f"⭐️ <b>{amount} Stars</b>\n"
        f"💵 Taxminiy narx (USD): ${total_usd:.2f}\n"
        f"🇺🇿 <b>Jami So'm: {total_uzs:,.0f} so'm</b>"
    )
    await message.answer(text, reply_markup=get_main_menu())
    await state.clear()


# 4. KURSLAR
@dp.message(F.text == "📊 Kurslar")
async def show_rates(message: types.Message):
    rates = await get_cbu_rates()
    usd = rates.get("USD", 0)
    eur = rates.get("EUR", 0)
    rub = rates.get("RUB", 0)
    prices = await get_crypto_prices()

    text = (
        "📉 <b>Hozirgi Kurslar:</b>\n\n"
        f"🇺🇸 1 Dollar = <b>{usd:,.0f} so'm</b>\n"
        f"🇪🇺 1 Yevro = <b>{eur:,.0f} so'm</b>\n"
        f"🇷🇺 1 Rubl = <b>{rub:,.2f} so'm</b>\n\n"
        f"💎 1 TON = <b>${prices['ton']:.2f}</b>\n"
        f"🟠 1 BTC = <b>${prices['btc']:,.0f}</b>\n"
        f"🟢 1 USDT = <b>${prices['usdt']:.2f}</b>\n"
        f"⭐️ 1 Star ≈ <b>${STARS_PRICE_USD}</b>"
    )
    await message.answer(text)


# ---------------- AUTO CALCULATOR (GROUP & TEXT) ----------------
@dp.message()
async def auto_calculator(message: types.Message):
    if not message.text:
        return

    text = message.text.lower()
    response = []

    # 1. USD (100$ yoki 100 usd)
    match_usd = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:\$|usd|dollar|dollor)", text)
    if match_usd:
        amount = float(match_usd.group(1).replace(",", "."))
        rates = await get_cbu_rates()
        rate = rates.get("USD", 12600.0)
        val = amount * rate
        response.append(f"🇺🇸 <b>{amount:,.2f} $</b> = {val:,.0f} so'm")

    # 2. TON (1 ton)
    match_ton = re.search(r"(\d+(?:[.,]\d+)?)\s*ton", text)
    if match_ton:
        amount = float(match_ton.group(1).replace(",", "."))
        prices = await get_crypto_prices()
        rates = await get_cbu_rates()
        price = prices["ton"]
        rate = rates.get("USD", 12600.0)
        val = amount * price * rate
        response.append(f"💎 <b>{amount:,.2f} TON</b> = {val:,.0f} so'm")

    # 3. STARS (100 stars)
    match_stars = re.search(r"(\d+)\s*(?:stars|yulduz)", text)
    if match_stars:
        amount = int(match_stars.group(1))
        rates = await get_cbu_rates()
        rate = rates.get("USD", 12600.0)
        val = amount * STARS_PRICE_USD * rate
        response.append(f"⭐️ <b>{amount} Stars</b> ≈ {val:,.0f} so'm")

    # 4. USDT (100 usdt)
    match_usdt = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:usdt|tether)", text)
    if match_usdt:
        amount = float(match_usdt.group(1).replace(",", "."))
        prices = await get_crypto_prices()
        rates = await get_cbu_rates()
        price = prices["usdt"]
        rate = rates.get("USD", 12600.0)
        val = amount * price * rate
        response.append(f"🟢 <b>{amount:,.2f} USDT</b> = {val:,.0f} so'm")

    # 5. RUBLE (1000 rub)
    match_rub = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:₽|rub|rubl)", text)
    if match_rub:
        amount = float(match_rub.group(1).replace(",", "."))
        rates = await get_cbu_rates()
        rate = rates.get("RUB", 135.0)
        val = amount * rate
        response.append(f"🇷🇺 <b>{amount:,.2f} ₽</b> = {val:,.0f} so'm")

    if response:
        await message.reply("\n\n".join(response))


# ---------------- INLINE MODE ----------------
@dp.inline_query()
async def inline_calculator(query: InlineQuery):
    text = query.query.strip().lower()
    results = []

    # Har doim kurslarni olamiz
    rates = await get_cbu_rates()
    prices = await get_crypto_prices()

    usd_rate = rates.get("USD", 12600.0)
    eur_rate = rates.get("EUR", 13500.0)
    rub_rate = rates.get("RUB", 135.0)

    # 1. Agar yozuv bo'sh bo'lsa - Umumiy kurslarni ko'rsatamiz
    if not text:
        info_text = (
            "📉 <b>Hozirgi Kurslar:</b>\n\n"
            f"🇺🇸 1 USD = <b>{usd_rate:,.0f} so'm</b>\n"
            f"🇪🇺 1 EUR = <b>{eur_rate:,.0f} so'm</b>\n"
            f"🇷🇺 1 RUB = <b>{rub_rate:,.2f} so'm</b>\n\n"
            f"💎 1 TON = <b>${prices['ton']:.2f}</b>\n"
            f"🟠 1 BTC = <b>${prices['btc']:,.0f}</b>\n"
            f"🟢 1 USDT = <b>${prices['usdt']:.2f}</b>"
        )
        results.append(
            InlineQueryResultArticle(
                id="kurslar",
                title="📊 Hozirgi Kurslar",
                description="USD, EUR, RUB, TON, BTC, USDT narxlari",
                input_message_content=InputTextMessageContent(
                    message_text=info_text, parse_mode="HTML"
                ),
            )
        )

    # 2. Agar raqam va valyuta yozilgan bo'lsa (masalan: 100 usd)
    else:
        # Regex orqali raqamni ajratib olamiz
        match = re.search(r"(\d+(?:[.,]\d+)?)", text)
        if match:
            amount = float(match.group(1).replace(",", "."))

            # USD hisoblash
            val_usd = amount * usd_rate
            results.append(
                InlineQueryResultArticle(
                    id=f"usd_{amount}",
                    title=f"🇺🇸 {amount:,.0f} USD = {val_usd:,.0f} so'm",
                    description="Dollarni so'mga aylantirish",
                    input_message_content=InputTextMessageContent(
                        message_text=f"🇺🇸 <b>{amount:,.2f} USD</b> = {val_usd:,.0f} so'm",
                        parse_mode="HTML",
                    ),
                )
            )

            # TON hisoblash
            val_ton_usd = amount * prices["ton"]
            val_ton_uzs = val_ton_usd * usd_rate
            results.append(
                InlineQueryResultArticle(
                    id=f"ton_{amount}",
                    title=f"💎 {amount:,.2f} TON = {val_ton_uzs:,.0f} so'm",
                    description=f"(${val_ton_usd:.2f})",
                    input_message_content=InputTextMessageContent(
                        message_text=f"💎 <b>{amount:,.2f} TON</b>\n💵 ${val_ton_usd:.2f}\n🇺🇿 {val_ton_uzs:,.0f} so'm",
                        parse_mode="HTML",
                    ),
                )
            )

            # Boshqa valyutalarni ham shunday qo'shish mumkin...

    # Natijalarni qaytarish (cache_time=1 - har 1 soniyada yangilanishi mumkin)
    await bot.answer_inline_query(query.id, results, cache_time=1)


# ---------------- MAIN LOOP ----------------
async def main():
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot to'xtatildi")

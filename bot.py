import os
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from data import quiz_data

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")


def get_main_menu():
    return ReplyKeyboardMarkup(
        [["Fanlar", "Yordam"], ["Qayta boshlash"]],
        resize_keyboard=True
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Salom! Men Edu Quiz Botman.\nKerakli bo'limni tanlang:",
        reply_markup=get_main_menu()
    )


async def show_subjects(update: Update):
    subjects = [[subject] for subject in quiz_data.keys()]
    subjects.append(["Bosh menyu"])
    markup = ReplyKeyboardMarkup(subjects, resize_keyboard=True)
    await update.message.reply_text("Fanni tanlang:", reply_markup=markup)


async def show_topics(update: Update, subject):
    topics = [[topic] for topic in quiz_data[subject].keys()]
    topics.append(["Fanlarga qaytish", "Bosh menyu"])
    markup = ReplyKeyboardMarkup(topics, resize_keyboard=True)
    await update.message.reply_text(
        f"{subject} fanidan mavzuni tanlang:",
        reply_markup=markup
    )


async def send_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subject = context.user_data["subject"]
    topic = context.user_data["topic"]
    index = context.user_data["question_index"]

    questions = quiz_data[subject][topic]

    if index < len(questions):
        current_q = questions[index]
        options = [[opt] for opt in current_q["options"]]
        markup = ReplyKeyboardMarkup(options, resize_keyboard=True)

        await update.message.reply_text(
            f"Savol {index + 1}/{len(questions)}\n\n{current_q['question']}",
            reply_markup=markup
        )
    else:
        await show_result(update, context)


async def show_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subject = context.user_data["subject"]
    topic = context.user_data["topic"]
    score = context.user_data["score"]
    wrong_answers = context.user_data["wrong_answers"]
    total = len(quiz_data[subject][topic])

    result_text = f"✅ Test yakunlandi!\n\n"
    result_text += f"📘 Fan: {subject}\n"
    result_text += f"📗 Mavzu: {topic}\n"
    result_text += f"🏆 Natija: {score}/{total}\n"
    result_text += f"📊 Foiz: {score * 100 // total}%\n\n"

    if wrong_answers:
        result_text += "❌ Xato ishlangan savollar:\n\n"
        for i, item in enumerate(wrong_answers, start=1):
            result_text += (
                f"{i}. {item['question']}\n"
                f"Sizning javobingiz: {item['user_answer']}\n"
                f"To'g'ri javob: {item['correct_answer']}\n\n"
            )
    else:
        result_text += "🎉 Siz barcha savollarga to'g'ri javob berdingiz!"

    markup = ReplyKeyboardMarkup(
        [["Fanlar", "Qayta boshlash"], ["Bosh menyu"]],
        resize_keyboard=True
    )

    await update.message.reply_text(result_text, reply_markup=markup)

    context.user_data.clear()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "/start" or text == "Qayta boshlash" or text == "Bosh menyu":
        await start(update, context)
        return

    if text == "Fanlar":
        await show_subjects(update)
        return

    if text == "Yordam":
        await update.message.reply_text(
            "Bu bot orqali fan tanlaysiz, so'ng mavzuni tanlaysiz va test ishlaysiz.\n"
            "Test oxirida natijangiz va xatolaringiz ko'rsatiladi.",
            reply_markup=get_main_menu()
        )
        return

    if text == "Fanlarga qaytish":
        await show_subjects(update)
        return

    if text in quiz_data:
        context.user_data.clear()
        context.user_data["subject"] = text
        await show_topics(update, text)
        return

    if "subject" in context.user_data and text in quiz_data[context.user_data["subject"]]:
        context.user_data["topic"] = text
        context.user_data["question_index"] = 0
        context.user_data["score"] = 0
        context.user_data["wrong_answers"] = []

        await update.message.reply_text(
            f"🟢 {text} mavzusi tanlandi.\nTest boshlandi!"
        )
        await send_question(update, context)
        return

    if "topic" in context.user_data and "question_index" in context.user_data:
        subject = context.user_data["subject"]
        topic = context.user_data["topic"]
        index = context.user_data["question_index"]

        questions = quiz_data[subject][topic]

        if index < len(questions):
            current_q = questions[index]
            correct_answer = current_q["answer"]

            if text == correct_answer:
                context.user_data["score"] += 1
            else:
                context.user_data["wrong_answers"].append({
                    "question": current_q["question"],
                    "user_answer": text,
                    "correct_answer": correct_answer
                })

            context.user_data["question_index"] += 1
            await send_question(update, context)
            return

    await update.message.reply_text(
        "Iltimos, tugmalardan foydalaning.",
        reply_markup=get_main_menu()
    )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
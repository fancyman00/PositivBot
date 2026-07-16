def format_stats_message(stats: dict) -> str:
    return f"""📊 Статистика бота 📊\n
👥 Пользователи:
├── 🌐 Всего: {stats['total_users']}
├── 🆕 За неделю: {stats['users_week']}
└── 📅 За месяц: {stats['users_month']}\n
🎨 Генерации:
├── 🏆 Всего: {stats['total_generations']}
├── 📈 За месяц: {stats['generations_month']}
└️── 🚀 За неделю: {stats['generations_week']}
"""
import telebot
from config import *
from logic import *
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

bot = telebot.TeleBot(TOKEN)
manager = DB_Map(DATABASE)

@bot.message_handler(commands=['start'])
def handle_start(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("🎨 Выбрать цвет маркеров", callback_data="choose_color"))
    keyboard.add(InlineKeyboardButton("🗺 Продвинутая карта", callback_data="advanced_map"))
    bot.send_message(message.chat.id, 
                    "Привет! Я бот для отображения городов на карте.\n"
                    "🌟 Теперь доступны:\n"
                    "- Выбор цвета маркеров\n"
                    "- Заливка континентов и океанов\n"
                    "- Географические объекты (горы, реки)\n\n"
                    "Напиши /help для списка команд.", 
                    reply_markup=keyboard)

@bot.message_handler(commands=['help'])
def handle_help(message):
    help_text = """
📚 Доступные команды:

/show_city <город> - показать город на карте
/remember_city <город> - сохранить город
/show_my_cities - показать все сохраненные города
/set_color <цвет> - выбрать цвет маркеров (red, blue, green, yellow, purple, orange)
/advanced_map - создать продвинутую карту с объектами
/clear_cities - очистить список городов

🎨 Доступные цвета: red, blue, green, yellow, purple, orange, cyan, magenta
    """
    bot.send_message(message.chat.id, help_text)

@bot.message_handler(commands=['set_color'])
def handle_set_color(message):
    try:
        color = message.text.split()[1].lower()
        valid_colors = ['red', 'blue', 'green', 'yellow', 'purple', 'orange', 'cyan', 'magenta']
        
        if color in valid_colors:
            manager.set_marker_color(message.chat.id, color)
            bot.send_message(message.chat.id, f'✅ Цвет маркеров изменен на {color}!')
        else:
            bot.send_message(message.chat.id, f'❌ Неверный цвет. Доступны: {", ".join(valid_colors)}')
    except IndexError:
        bot.send_message(message.chat.id, 'Использование: /set_color <цвет>')

@bot.message_handler(commands=['show_city'])
def handle_show_city(message):
    try:
        city_name = message.text.split(maxsplit=1)[1]
        user_id = message.chat.id
        
        coordinates = manager.get_coordinates(city_name)
        if coordinates:
            filename = f'{user_id}_{city_name}.png'
            manager.create_grapf(filename, city_name, user_id=user_id)
            
            with open(filename, 'rb') as photo:
                bot.send_photo(message.chat.id, photo, caption=f'📍 Город: {city_name}')
        else:
            bot.send_message(message.chat.id, f'❌ Город "{city_name}" не найден в базе данных.')
    except IndexError:
        bot.send_message(message.chat.id, 'Использование: /show_city <название города на английском>')

@bot.message_handler(commands=['remember_city'])
def handle_remember_city(message):
    try:
        user_id = message.chat.id
        city_name = message.text.split(maxsplit=1)[1]
        
        if manager.add_city(user_id, city_name):
            bot.send_message(message.chat.id, f'✅ Город {city_name} успешно сохранен!')
        else:
            bot.send_message(message.chat.id, f'❌ Город {city_name} не найден. Проверьте написание (на английском).')
    except IndexError:
        bot.send_message(message.chat.id, 'Использование: /remember_city <название города>')

@bot.message_handler(commands=['show_my_cities'])
def handle_show_visited_cities(message):
    user_id = message.chat.id
    cities = manager.select_cities(user_id)
    
    if cities:
        filename = f'{user_id}_my_cities.png'
        manager.create_grapf(filename, cities, user_id=user_id)
        
        with open(filename, 'rb') as photo:
            bot.send_photo(message.chat.id, photo, 
                          caption=f'🗺 Ваши города ({len(cities)}):\n' + ', '.join(cities))
    else:
        bot.send_message(message.chat.id, '📭 У вас пока нет сохраненных городов. Используйте /remember_city <город>')

@bot.message_handler(commands=['advanced_map'])
def handle_advanced_map(message):
    user_id = message.chat.id
    cities = manager.select_cities(user_id)
    
    if cities:
        filename = f'{user_id}_advanced_map.png'
        manager.create_advanced_map(filename, cities, user_id=user_id)
        
        with open(filename, 'rb') as photo:
            bot.send_photo(message.chat.id, photo, 
                          caption=f'🗺 Расширенная карта с географическими объектами!\n'
                                 f'🏔 Отмечены горы, реки и ваши города')
    else:
        bot.send_message(message.chat.id, 'Сначала добавьте города через /remember_city')

@bot.message_handler(commands=['clear_cities'])
def handle_clear_cities(message):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("✅ Да, удалить", callback_data="confirm_clear"))
    keyboard.add(InlineKeyboardButton("❌ Нет, отмена", callback_data="cancel_clear"))
    bot.send_message(message.chat.id, "⚠️ Вы уверены, что хотите удалить все сохраненные города?", 
                    reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if call.data == "choose_color":
        keyboard = InlineKeyboardMarkup(row_width=4)
        colors = ['red', 'blue', 'green', 'yellow', 'purple', 'orange', 'cyan', 'magenta']
        buttons = [InlineKeyboardButton(f"🎨 {c}", callback_data=f"color_{c}") for c in colors]
        keyboard.add(*buttons)
        bot.edit_message_text("Выберите цвет маркеров:", call.message.chat.id, call.message.message_id, 
                             reply_markup=keyboard)
    
    elif call.data.startswith("color_"):
        color = call.data.split("_")[1]
        manager.set_marker_color(call.message.chat.id, color)
        bot.edit_message_text(f"✅ Цвет маркеров изменен на {color}!", 
                            call.message.chat.id, call.message.message_id)
    
    elif call.data == "advanced_map":
        handle_advanced_map(call.message)
    
    elif call.data == "confirm_clear":
        conn = sqlite3.connect(DATABASE)
        with conn:
            conn.execute('DELETE FROM users_cities WHERE user_id = ?', (call.message.chat.id,))
            conn.commit()
        bot.edit_message_text("✅ Все города удалены!", call.message.chat.id, call.message.message_id)
    
    elif call.data == "cancel_clear":
        bot.edit_message_text("❌ Операция отменена", call.message.chat.id, call.message.message_id)

if __name__=="__main__":
    bot.polling(none_stop=True, interval=0)

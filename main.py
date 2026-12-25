import sys
import os
import sqlite3
import random
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (QApplication, QMainWindow, QListWidgetItem, QWidget,
                             QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QFileDialog)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, pyqtSignal, QLocale, QDate, QTime, QDateTime, QSettings

from ui_design import Ui_MainWindow

COLOR_PALETTE = [
    ("Красный", "#F44336"), ("Розовый", "#E91E63"), ("Фиолетовый", "#9C27B0"),
    ("Индиго", "#3F51B5"), ("Синий", "#2196F3"), ("Голубой", "#00BCD4"),
    ("Бирюзовый", "#009688"), ("Зеленый", "#4CAF50"), ("Оранжевый", "#FF9800"),
    ("Коричневый", "#795548")
]


# 1 Виджеты
class EventCard(QWidget):
    clicked = pyqtSignal(dict)
    edit_clicked = pyqtSignal(dict)
    delete_clicked = pyqtSignal(dict)

    def __init__(self, event_data):
        super().__init__()
        self.event_data = event_data
        self.setMinimumHeight(70)
        self.setObjectName("EventCard")

        layout = QHBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)

        time_label = QLabel(event_data["time"])
        time_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))

        center_layout = QVBoxLayout()
        name_label = QLabel(event_data["user"])
        name_label.setStyleSheet(f"color: {event_data['color']}; font-weight: bold; font-size: 10pt;")
        title_label = QLabel(event_data["title"])
        title_label.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        title_label.setWordWrap(True)

        center_layout.addWidget(name_label)
        center_layout.addWidget(title_label)

        layout.addWidget(time_label)
        layout.addSpacing(15)
        layout.addLayout(center_layout, stretch=1)

        btn_layout = QVBoxLayout()
        btn_edit = QPushButton("✏️")
        btn_edit.setFixedSize(30, 30)
        btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_edit.setStyleSheet(
            "QPushButton { background: transparent; border: none; font-size: 16px; padding: 0px; color: black; } "
            "QPushButton:hover { background-color: #e0e0e0; border-radius: 5px; }")
        btn_edit.clicked.connect(lambda: self.edit_clicked.emit(self.event_data))

        btn_delete = QPushButton("🗑️")
        btn_delete.setFixedSize(30, 30)
        btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_delete.setStyleSheet(
            "QPushButton { background: transparent; border: none; font-size: 16px; padding: 0px; color: black; } "
            "QPushButton:hover { background-color: #e0e0e0; border-radius: 5px; }")
        btn_delete.clicked.connect(lambda: self.delete_clicked.emit(self.event_data))

        btn_layout.addWidget(btn_edit, alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
        btn_layout.addWidget(btn_delete, alignment=Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.setStyleSheet(f"""
            #EventCard {{
                background-color: #ffffff; border-radius: 15px;
                border-left: 6px solid {event_data['color']};
                border-top: 1px solid #e0e0e0; border-right: 1px solid #e0e0e0; border-bottom: 1px solid #e0e0e0;
            }}
            #EventCard:hover {{ background-color: #f0f0f0; }}
        """)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.event_data)


class DayHeader(QWidget):
    def __init__(self, day_str, date_str):
        super().__init__()
        self.setMinimumHeight(40)
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 10, 5, 5)
        header_label = QLabel(f"{day_str}, {date_str}")
        header_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        header_label.setStyleSheet("color: #333333;")
        layout.addWidget(header_label)
        layout.addStretch()
        self.setLayout(layout)


class MonthlyCard(QWidget):
    edit_clicked = pyqtSignal(dict)
    delete_clicked = pyqtSignal(dict)

    def __init__(self, item_data, next_date, days_left):
        super().__init__()
        self.item_data = item_data
        self.setMinimumHeight(70)
        self.setObjectName("MonthlyCard")

        layout = QHBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)

        text_layout = QVBoxLayout()
        title_label = QLabel(item_data["title"])
        title_label.setFont(QFont("Arial", 13, QFont.Weight.Bold))

        if days_left <= 3:
            color = "#E91E63"
            status_text = f"⚠️ Осталось {days_left} дн. (до {next_date})"
        else:
            color = "#888888"
            status_text = f"Следующий раз: {next_date} (через {days_left} дн.)"

        status_label = QLabel(status_text)
        status_label.setStyleSheet(f"color: {color}; font-size: 10pt;")
        text_layout.addWidget(title_label)
        text_layout.addWidget(status_label)

        btn_layout = QVBoxLayout()
        btn_edit = QPushButton("✏️")
        btn_edit.setFixedSize(30, 30)
        btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_edit.setStyleSheet(
            "QPushButton { background: transparent; border: none; font-size: 16px; padding: 0px; color: black; } "
            "QPushButton:hover { background-color: #e0e0e0; border-radius: 5px; }")
        btn_edit.clicked.connect(lambda: self.edit_clicked.emit(self.item_data))

        btn_delete = QPushButton("🗑️")
        btn_delete.setFixedSize(30, 30)
        btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_delete.setStyleSheet(
            "QPushButton { background: transparent; border: none; font-size: 16px; padding: 0px; color: black; } "
            "QPushButton:hover { background-color: #e0e0e0; border-radius: 5px; }")
        btn_delete.clicked.connect(lambda: self.delete_clicked.emit(self.item_data))

        btn_layout.addWidget(btn_edit, alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
        btn_layout.addWidget(btn_delete, alignment=Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)

        layout.addLayout(text_layout, stretch=1)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

        self.setStyleSheet("""
            #MonthlyCard {
                background-color: #ffffff; border-radius: 15px; border: 1px solid #e0e0e0;
            }
        """)


# 2 Основной класс
class MyPlanner(QMainWindow):
    def __init__(self):
        super().__init__()
        QLocale.setDefault(QLocale(QLocale.Language.Russian, QLocale.Country.Russia))

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.ui.dateTime_event.setMinimumDateTime(QDateTime.currentDateTime())

        self.editing_event_id = None
        self.editing_monthly_id = None
        self.users_data = {}
        self.is_dark_theme = False

        self.init_db()
        self.load_users()

        # Навигация
        self.ui.btn_go_schedule.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(1))
        self.ui.btn_go_monthly.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(3))
        self.ui.btn_go_add_user.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(6))

        self.ui.btn_back_from_schedule.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(0))
        self.ui.btn_back_from_details.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(1))
        self.ui.btn_back_from_monthly.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(0))

        # Расписание
        self.ui.btn_add_schedule_event.clicked.connect(self.open_add_event)
        self.ui.btn_cancel_event.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(1))
        self.ui.btn_save_event.clicked.connect(self.save_event)
        self.ui.combo_weeks.currentIndexChanged.connect(self.load_schedule)
        self.ui.combo_users.currentIndexChanged.connect(self.load_schedule)

        # Ежемесячные дела
        self.ui.btn_add_monthly.clicked.connect(self.open_add_monthly)
        self.ui.btn_cancel_monthly.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(3))
        self.ui.btn_save_monthly.clicked.connect(self.save_monthly)

        # Пользователи
        self.ui.btn_save_user.clicked.connect(self.save_new_user)
        self.ui.btn_cancel_user.clicked.connect(lambda: self.ui.stack_main.setCurrentIndex(0))
        self.ui.btn_delete_user.clicked.connect(self.delete_user)

        # Смена темы
        self.ui.btn_toggle_theme.clicked.connect(self.toggle_theme)

        self.apply_light_theme()
        self.load_schedule()
        self.load_monthly()

    # Стили
    def toggle_theme(self):
        if self.is_dark_theme:
            self.apply_light_theme()
        else:
            self.apply_dark_theme()
        self.load_schedule()
        self.load_monthly()

    def apply_light_theme(self):
        self.is_dark_theme = False
        app.setStyleSheet("""
            QMainWindow { background-color: #f5f7fa; }
            QPushButton { background-color: #4A90E2; color: white; border-radius: 8px; padding: 10px 15px; font-weight: 
            bold; border: none; }
            QPushButton:hover { background-color: #357ABD; }
            QLineEdit, QTextEdit, QDateEdit, QDateTimeEdit, QComboBox { background-color: #ffffff; border: 1px solid 
            #dcdcdc; border-radius: 8px; padding: 8px; color: black; }
            QLabel { color: black; }
            QListWidget { background-color: transparent; }
            QScrollBar:vertical { background: #f0f0f0; width: 8px; border-radius: 4px; }
            QScrollBar::handle:vertical { background: #c0c0c0; border-radius: 4px; }

            /* Стили для белой подложки на page_3 */
            #frame_details { background-color: #ffffff; border-radius: 8px; border: 1px solid #e0e0e0; padding: 15px; }
        """)

        for i in range(self.ui.list_events.count()):
            widget = self.ui.list_events.itemWidget(self.ui.list_events.item(i))
            if widget and hasattr(widget, 'event_data'):
                widget.setStyleSheet(
                    f"#EventCard {{ background-color: #ffffff; border-radius: 15px; border-left: "
                    f"6px solid {widget.event_data['color']}; border: 1px solid #e0e0e0; }}")

    def apply_dark_theme(self):
        self.is_dark_theme = True
        app.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; }
            QWidget { background-color: #1e1e1e; }
            QPushButton { background-color: #007acc; color: white; border-radius: 8px; padding: 10px 15px; font-weight: 
            bold; border: none; }
            QPushButton:hover { background-color: #005999; }
            QLineEdit, QTextEdit, QDateEdit, QDateTimeEdit, QComboBox { background-color: #2d2d2d; border: 
            1px solid #444; border-radius: 8px; padding: 8px; color: white; }
            QLabel { color: #e0e0e0; }
            QListWidget { background-color: transparent; }
            QScrollBar:vertical { background: #2d2d2d; width: 8px; border-radius: 4px; }
            QScrollBar::handle:vertical { background: #555; border-radius: 4px; }

            /* Стили для белой подложки на page_3 в темной теме */
            #frame_details { background-color: #2d2d2d; border-radius: 8px; border: 1px solid #444; padding: 15px; }
        """)

        for i in range(self.ui.list_events.count()):
            widget = self.ui.list_events.itemWidget(self.ui.list_events.item(i))
            if widget and hasattr(widget, 'event_data'):
                widget.setStyleSheet(
                    f"#EventCard {{ background-color: #2d2d2d; border-radius: 15px; border-left:"
                    f" 6px solid {widget.event_data['color']}; border: 1px solid #444; }}")

    # БД
    def init_db(self):
        settings = QSettings("SmartPlanner", "Settings")
        db_path = settings.value("db_path", "")
        if not db_path or not os.path.exists(db_path):
            db_path, _ = QFileDialog.getSaveFileName(
                self,
                "Выберите место для базы данных",
                "planner.sqlite",
                "SQLite Database (*.sqlite)"
            )
            if not db_path:
                db_path = os.path.abspath("planner.sqlite")
            else:
                if not db_path.endswith(".sqlite"):
                    db_path += ".sqlite"
                settings.setValue("db_path", db_path)
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()

        # Созд таблицы
        self.cursor.execute(
            '''CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, date_str TEXT, time_str TEXT, 
            title TEXT, user TEXT, details TEXT, repeat_days INTEGER, skipped_dates TEXT)''')
        try:
            self.cursor.execute("ALTER TABLE events ADD COLUMN skipped_dates TEXT")
        except sqlite3.OperationalError:
            pass
        self.cursor.execute(
            '''CREATE TABLE IF NOT EXISTS monthly (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT,
             last_date_str TEXT, interval_days INTEGER)''')
        self.cursor.execute(
            '''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, color TEXT)''')
        self.conn.commit()

    def load_users(self):
        self.cursor.execute('SELECT name, color FROM users')
        rows = self.cursor.fetchall()
        self.users_data = {row[0]: row[1] for row in rows}
        self.init_filters()

    def save_new_user(self):
        name = self.ui.input_user_name.text().strip()
        if not name: return
        selected_color_name = self.ui.combo_user_color.currentText()
        color = "#000000"
        if selected_color_name == "Случайный":
            color = random.choice(COLOR_PALETTE)[1]
        else:
            for c_name, c_hex in COLOR_PALETTE:
                if c_name == selected_color_name: color = c_hex; break
        self.cursor.execute('INSERT INTO users (name, color) VALUES (?, ?)', (name, color))
        self.conn.commit()
        self.users_data[name] = color
        self.ui.input_user_name.clear()
        self.init_filters()
        self.ui.stack_main.setCurrentIndex(0)

    def delete_user(self):
        user_to_delete = self.ui.combo_delete_user.currentText()
        if not user_to_delete: return

        self.cursor.execute('DELETE FROM users WHERE name=?', (user_to_delete,))
        self.cursor.execute('DELETE FROM events WHERE user=?', (user_to_delete,))
        self.conn.commit()
        if user_to_delete in self.users_data: del self.users_data[user_to_delete]
        self.init_filters()
        self.load_schedule()
        self.ui.stack_main.setCurrentIndex(0)

    def init_filters(self):
        self.ui.combo_weeks.clear()
        for i in range(1, 25):
            if i == 1:
                text = "1 неделя"
            elif i < 4:
                text = f"{i} недели"
            elif i == 4:
                text = "1 месяц"
            elif i < 8:
                text = f"1 месяц и {i - 4} нед."
            elif i == 8:
                text = "2 месяца"
            elif i < 12:
                text = f"2 месяца и {i - 8} нед."
            elif i == 12:
                text = "3 месяца"
            elif i < 16:
                text = f"3 месяца и {i - 12} нед."
            elif i == 16:
                text = "4 месяца"
            elif i < 20:
                text = f"4 месяца и {i - 16} нед."
            elif i == 20:
                text = "5 месяцев"
            else:
                text = f"5 месяцев и {i - 20} нед."
            self.ui.combo_weeks.addItem(text)

        self.ui.combo_users.clear()
        self.ui.combo_users.addItem("Все пользователи")
        self.ui.combo_event_user.clear()
        self.ui.combo_delete_user.clear()

        for user in self.users_data.keys():
            self.ui.combo_users.addItem(user)
            self.ui.combo_event_user.addItem(user)
            self.ui.combo_delete_user.addItem(user)

        if self.ui.combo_user_color.count() == 0:
            for c_name, c_hex in COLOR_PALETTE:
                self.ui.combo_user_color.addItem(c_name)
            self.ui.combo_user_color.addItem("Случайный")

    # Расписание
    def open_add_event(self):
        if not self.users_data: return
        self.editing_event_id = None
        self.ui.input_event_title.clear()
        self.ui.input_event_details.clear()
        self.ui.combo_event_repeat.setCurrentIndex(0)
        self.ui.dateTime_event.setDateTime(QDateTime.currentDateTime())
        self.ui.stack_main.setCurrentIndex(5)

    def open_edit_event(self, event_data):
        self.editing_event_id = event_data["id"]
        self.ui.input_event_title.setText(event_data["title"])
        self.ui.combo_event_user.setCurrentText(event_data["user"])
        self.ui.input_event_details.setPlainText(event_data["details"])
        d = event_data["date"]
        self.ui.dateTime_event.setDateTime(QDateTime(QDate(d.year, d.month, d.day), QTime(d.hour, d.minute)))
        if event_data["repeat_days"] == 7:
            self.ui.combo_event_repeat.setCurrentText("Каждую неделю")
        elif event_data["repeat_days"] == 14:
            self.ui.combo_event_repeat.setCurrentText("Каждые 2 недели")
        elif event_data["repeat_days"] == 30:
            self.ui.combo_event_repeat.setCurrentText("Каждый месяц")
        else:
            self.ui.combo_event_repeat.setCurrentText("Без повторений")
        self.ui.stack_main.setCurrentIndex(5)

    def save_event(self):
        title = self.ui.input_event_title.text()
        if not title: return
        user = self.ui.combo_event_user.currentText()
        details = self.ui.input_event_details.toPlainText()
        date_obj = self.ui.dateTime_event.dateTime().toPyDateTime()
        repeat_text = self.ui.combo_event_repeat.currentText()
        repeat_days = 0
        if repeat_text == "Каждую неделю":
            repeat_days = 7
        elif repeat_text == "Каждые 2 недели":
            repeat_days = 14
        elif repeat_text == "Каждый месяц":
            repeat_days = 30

        date_str = date_obj.strftime("%Y-%m-%d %H:%M:%S")
        time_str = date_obj.strftime("%H:%M")

        if self.editing_event_id is not None:
            self.cursor.execute(
                '''UPDATE events SET date_str=?, time_str=?, title=?, user=?, details=?, repeat_days=? WHERE id=?''',
                (date_str, time_str, title, user, details, repeat_days, self.editing_event_id))
            self.editing_event_id = None
        else:
            self.cursor.execute(
                '''INSERT INTO events (date_str, time_str, title, user, details, repeat_days, skipped_dates)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
                (date_str, time_str, title, user, details, repeat_days, ""))

        self.conn.commit()
        self.ui.stack_main.setCurrentIndex(1)
        self.load_schedule()

    def delete_event(self, event_data):
        if event_data["repeat_days"] == 0:
            self.cursor.execute('DELETE FROM events WHERE id=?', (event_data["id"],))
        else:
            self.cursor.execute('SELECT skipped_dates FROM events WHERE id=?', (event_data["id"],))
            result = self.cursor.fetchone()
            skipped = result[0] if result and result[0] else ""
            occurrence_date = event_data["occurrence_date"]
            if skipped:
                skipped += f",{occurrence_date}"
            else:
                skipped = occurrence_date
            self.cursor.execute('UPDATE events SET skipped_dates=? WHERE id=?', (skipped, event_data["id"]))
        self.conn.commit()
        self.load_schedule()

    def load_schedule(self):
        max_weeks = self.ui.combo_weeks.currentIndex() + 1
        selected_user = self.ui.combo_users.currentText()
        self.ui.list_events.clear()
        today = datetime.now()
        max_date = today + timedelta(weeks=max_weeks)

        self.cursor.execute('SELECT * FROM events')
        rows = self.cursor.fetchall()
        expanded_events = []

        for row in rows:
            ev_id, date_str, time_str, title, user, details, repeat_days, skipped_dates = row
            if selected_user != "Все пользователи" and user != selected_user: continue
            base_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            ev_color = self.users_data.get(user, "#000000")
            skipped_list = skipped_dates.split(",") if skipped_dates else []
            ev_dict = {"id": ev_id, "date": base_date, "time": time_str, "title": title, "user": user,
                       "color": ev_color, "details": details, "repeat_days": repeat_days}

            if repeat_days == 0:
                if today.date() <= base_date.date() <= max_date.date():
                    ev_dict["occurrence_date"] = base_date.strftime("%Y-%m-%d")
                    expanded_events.append(ev_dict)
            else:
                current_date = base_date
                while current_date.date() < today.date():
                    current_date += timedelta(days=repeat_days)
                while current_date.date() <= max_date.date():
                    date_str_key = current_date.strftime("%Y-%m-%d")
                    if date_str_key not in skipped_list:
                        new_ev = ev_dict.copy()
                        new_ev["date"] = current_date
                        new_ev["occurrence_date"] = date_str_key
                        expanded_events.append(new_ev)
                    current_date += timedelta(days=repeat_days)

        expanded_events.sort(key=lambda x: (x["date"], x["time"]))
        grouped_events = {}
        for ev in expanded_events:
            date_key = ev["date"].date()
            if date_key not in grouped_events: grouped_events[date_key] = []
            grouped_events[date_key].append(ev)

        days_ru = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        for date_key, events_in_day in grouped_events.items():
            header_widget = DayHeader(days_ru[date_key.weekday()], date_key.strftime("%d.%m"))
            if self.is_dark_theme:
                for lbl in header_widget.findChildren(QLabel): lbl.setStyleSheet("color: #e0e0e0;")
            header_item = QListWidgetItem()
            header_item.setSizeHint(header_widget.sizeHint())
            self.ui.list_events.addItem(header_item)
            self.ui.list_events.setItemWidget(header_item, header_widget)

            for ev in events_in_day:
                card = EventCard(ev)
                if self.is_dark_theme:
                    card.setStyleSheet(
                        f"#EventCard {{ background-color: #2d2d2d; border-radius: 15px; border-left:"
                        f" 6px solid {ev['color']}; border: 1px solid #444; }}")
                    for lbl in card.findChildren(QLabel):
                        if "color:" not in lbl.styleSheet(): lbl.setStyleSheet("color: #e0e0e0;")
                card.clicked.connect(self.show_details)
                card.edit_clicked.connect(self.open_edit_event)
                card.delete_clicked.connect(self.delete_event)
                item = QListWidgetItem()
                item.setSizeHint(card.sizeHint())
                self.ui.list_events.addItem(item)
                self.ui.list_events.setItemWidget(item, card)
                item.card = card

    def show_details(self, event_data):
        self.ui.lbl_detail_title.setText(event_data["title"])
        self.ui.lbl_detail_info.setText(
            f"<b>Время:</b> {event_data['time']}<br><br><b>Кто:</b> {event_data['user']}<br><br><b>Подробности:</b><br>{event_data['details']}")
        self.ui.stack_main.setCurrentIndex(2)

    # Дела
    def open_add_monthly(self):
        self.editing_monthly_id = None
        self.ui.input_monthly_name.clear()
        self.ui.combo_interval.setCurrentIndex(0)
        self.ui.date_monthly_last_done.setDate(QDate.currentDate())
        self.ui.stack_main.setCurrentIndex(4)

    def open_edit_monthly(self, item_data):
        self.editing_monthly_id = item_data["id"]
        self.ui.input_monthly_name.setText(item_data["title"])
        d = item_data["last_date"]
        self.ui.date_monthly_last_done.setDate(QDate(d.year, d.month, d.day))
        if item_data["interval_days"] == 42:
            self.ui.combo_interval.setCurrentText("Раз в 6 недель")
        elif item_data["interval_days"] == 90:
            self.ui.combo_interval.setCurrentText("Раз в 3 месяца")
        elif item_data["interval_days"] == 365:
            self.ui.combo_interval.setCurrentText("Раз в год")
        else:
            self.ui.combo_interval.setCurrentText("Раз в месяц")
        self.ui.stack_main.setCurrentIndex(4)

    def save_monthly(self):
        title = self.ui.input_monthly_name.text()
        if not title: return
        interval_text = self.ui.combo_interval.currentText()
        interval_days = 30
        if interval_text == "Раз в 6 недель":
            interval_days = 42
        elif interval_text == "Раз в 3 месяца":
            interval_days = 90
        elif interval_text == "Раз в год":
            interval_days = 365
        last_done_date = self.ui.date_monthly_last_done.date().toPyDate()
        last_done_datetime = datetime.combine(last_done_date, datetime.min.time())
        last_date_str = last_done_datetime.strftime("%Y-%m-%d %H:%M:%S")

        if self.editing_monthly_id is not None:
            self.cursor.execute('''UPDATE monthly SET title=?, last_date_str=?, interval_days=? WHERE id=?''',
                                (title, last_date_str, interval_days, self.editing_monthly_id))
            self.editing_monthly_id = None
        else:
            self.cursor.execute('''INSERT INTO monthly (title, last_date_str, interval_days) VALUES (?, ?, ?)''',
                                (title, last_date_str, interval_days))
        self.conn.commit()
        self.ui.stack_main.setCurrentIndex(3)
        self.load_monthly()

    def delete_monthly(self, item_data):
        self.cursor.execute('DELETE FROM monthly WHERE id=?', (item_data["id"],))
        self.conn.commit()
        self.load_monthly()

    def load_monthly(self):
        self.ui.list_monthly.clear()
        today = datetime.now()
        self.cursor.execute('SELECT * FROM monthly')
        rows = self.cursor.fetchall()
        for row in rows:
            item_id, title, last_date_str, interval_days = row
            last_date = datetime.strptime(last_date_str, "%Y-%m-%d %H:%M:%S")
            next_date = last_date + timedelta(days=interval_days)
            days_left = (next_date - today).days
            item_dict = {"id": item_id, "title": title, "last_date": last_date, "interval_days": interval_days}
            card = MonthlyCard(item_dict, next_date.strftime("%d.%m.%Y"), days_left)

            if self.is_dark_theme:
                card.setStyleSheet(
                    "#MonthlyCard { background-color: #2d2d2d; border-radius: 15px; border: 1px solid #444; }")
                for lbl in card.findChildren(QLabel):
                    if "#888888" in lbl.styleSheet() or "color: #888888" not in lbl.styleSheet():
                        lbl.setStyleSheet("color: #e0e0e0; font-size: 10pt;")

            card.edit_clicked.connect(self.open_edit_monthly)
            card.delete_clicked.connect(self.delete_monthly)
            item = QListWidgetItem()
            item.setSizeHint(card.sizeHint())
            self.ui.list_monthly.addItem(item)
            self.ui.list_monthly.setItemWidget(item, card)
            item.card = card


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MyPlanner()
    window.show()
    sys.exit(app.exec())

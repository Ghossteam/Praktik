import sys
import os
import json
import random
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, 
                            QPushButton, QVBoxLayout, QHBoxLayout, QSlider, 
                            QCheckBox, QFrame)
from PyQt6.QtGui import (QPixmap, QFont, QColor, QPalette, QImage)
from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class SettingsManager:
    _instance = None
    SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
    DEFAULT_SETTINGS = {"volume": 50, "brightness": 80, "mute": False}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_settings()
        return cls._instance

    def _load_settings(self):
        try:
            if os.path.exists(self.SETTINGS_FILE):
                with open(self.SETINGS_FILE, 'r') as f:
                    self.settings = json.load(f)
                    # Проверяем настройки
                    for key in self.DEFAULT_SETTINGS:
                        if key not in self.settings:
                            self.settings[key] = self.DEFAULT_SETTINGS[key]
            else:
                self.settings = self.DEFAULT_SETTINGS.copy()
        except Exception:
            self.settings = self.DEFAULT_SETTINGS.copy()

    def save_settings(self):
        with open(self.SETTINGS_FILE, 'w') as f:
            json.dump(self.settings, f)

    def __getitem__(self, key):
        return self.settings.get(key, self.DEFAULT_SETTINGS[key])

    def __setitem__(self, key, value):
        self.settings[key] = value

class MusicPlayer:
    def __init__(self):
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._player.setLoops(QMediaPlayer.Loops.Infinite)
        self._sound_file = os.path.join(BASE_DIR, "sounds", "background.wav")
        os.makedirs(os.path.dirname(self._sound_file), exist_ok=True)
        
        self.settings = SettingsManager()
        self._update_volume()

    def _update_volume(self):
        volume = self.settings["volume"]
        self._audio_output.setVolume(volume / 100)
        if not self.settings["mute"] and os.path.exists(self._sound_file):
            if self._player.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
                self._player.setSource(QUrl.fromLocalFile(self._sound_file))
                self._player.play()
        else:
            self._player.stop()

    def update_settings(self):
        self._update_volume()

class BaseWidget(QWidget):
    def __init__(self):
        super().__init__()
        self._brightness = 1.0
        self._init_ui()

    def _init_ui(self):
        pass

    def set_brightness(self, brightness):
        self._brightness = max(0.3, min(1.0, brightness))
        self._apply_styles()

    def _apply_styles(self):
        pass

class BlackjackWidget(BaseWidget):
    CARD_SIZE = (100, 150)
    
    def __init__(self, show_menu_callback):
        self._show_menu_callback = show_menu_callback
        self._card_cache = {}
        self._card_images = {}
        self._load_card_images()
        
        super().__init__()
        
        self._deck = []
        self._player_hand = []
        self._dealer_hand = []
        self._game_over = False

    def _load_card_images(self):
        cards_dir = os.path.join(BASE_DIR, "cards")
        os.makedirs(cards_dir, exist_ok=True)
        
        suits = ['hearts', 'diamonds', 'clubs', 'spades']
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'jack', 'queen', 'king', 'ace']
        
        for suit in suits:
            for rank in ranks:
                key = f"{rank[0] if rank != '10' else '10'}{suit[0]}"
                path = os.path.join(cards_dir, f"{rank}_of_{suit}.png")
                if os.path.exists(path):
                    self._card_images[key] = QPixmap(path)
        
        back_path = os.path.join(cards_dir, "card_back.png")
        if os.path.exists(back_path):
            self._card_images['back'] = QPixmap(back_path)
        else:
            self._card_images['back'] = self._create_default_card('back')

    def _create_default_card(self, card_key):
        pixmap = QPixmap(*self.CARD_SIZE)
        color = QColor(139, 0, 0) if card_key.endswith('b') else QColor(255, 255, 255)
        pixmap.fill(color)
        return pixmap

    def _init_ui(self):
        self._setup_layouts()
        self._setup_buttons()
        self._setup_labels()
        self._apply_styles()

    def _setup_layouts(self):
        main_layout = QVBoxLayout(self)
        
        # Верхняя панель
        top_bar = QHBoxLayout()
        self._title_label = QLabel("★ 21 ОЧКО ★")
        top_bar.addWidget(self._title_label)
        top_bar.addStretch()
        
        self._menu_button = QPushButton("В меню")
        top_bar.addWidget(self._menu_button)
        main_layout.addLayout(top_bar)
        
        # Игровая область
        self._setup_game_area(main_layout)
        
        # Область статуса
        self._status_label = QLabel("Нажмите 'Новая игра' для начала")
        main_layout.addWidget(self._status_label)

    def _setup_game_area(self, main_layout):
        # Область дилера
        dealer_group = QVBoxLayout()
        dealer_label = QLabel("Карты дилера:")
        self._dealer_cards_layout = QHBoxLayout()
        self._dealer_score_label = QLabel("Счет: 0")
        
        dealer_group.addWidget(dealer_label)
        dealer_group.addLayout(self._dealer_cards_layout)
        dealer_group.addWidget(self._dealer_score_label, alignment=Qt.AlignmentFlag.AlignRight)
        
        # Разделитель
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        
        # Область игрока
        player_group = QVBoxLayout()
        player_label = QLabel("Ваши карты:")
        self._player_cards_layout = QHBoxLayout()
        self._player_score_label = QLabel("Счет: 0")
        
        player_group.addWidget(player_label)
        player_group.addLayout(self._player_cards_layout)
        player_group.addWidget(self._player_score_label, alignment=Qt.AlignmentFlag.AlignRight)
        
        # Добавляем в основной лейаут
        main_layout.addLayout(dealer_group)
        main_layout.addWidget(separator)
        main_layout.addLayout(player_group)

    def _setup_buttons(self):
        button_layout = QHBoxLayout()
        
        self._hit_button = QPushButton("Взять карту")
        self._stand_button = QPushButton("Остановиться")
        self._new_game_button = QPushButton("Новая игра")
        
        button_layout.addWidget(self._hit_button)
        button_layout.addWidget(self._stand_button)
        button_layout.addWidget(self._new_game_button)
        
        self.layout().addLayout(button_layout)
        
        # Подключаем сигналы
        self._hit_button.clicked.connect(self._hit_me)
        self._stand_button.clicked.connect(self._stand)
        self._new_game_button.clicked.connect(self.new_game)
        self._menu_button.clicked.connect(self._show_menu_callback)

    def _setup_labels(self):
        font = QFont("Arial", 12)
        for label in [self._dealer_score_label, self._player_score_label]:
            label.setFont(font)
            label.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        title_font = QFont("Arial", 20, QFont.Weight.Bold)
        self._title_label.setFont(title_font)
        
        self._status_label.setFont(font)
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def _apply_styles(self):
        brightness = self._brightness
        gold_color = QColor(212, 175, 55)
        adjusted_gold = QColor(
            int(gold_color.red() * brightness),
            int(gold_color.green() * brightness),
            int(gold_color.blue() * brightness)
        )
        
        style = f"""
            QLabel {{
                color: white;
            }}
            QLabel.gold-title {{
                color: {adjusted_gold.name()};
            }}
            QPushButton {{
                background-color: {adjusted_gold.name()};
                color: black;
                border: none;
                padding: 8px;
                min-width: 100px;
            }}
            QPushButton.brown {{
                background-color: #8b4513;
                color: white;
            }}
            QFrame {{
                color: {adjusted_gold.name()};
            }}
        """
        self.setStyleSheet(style)
        self._title_label.setProperty("class", "gold-title")

    def new_game(self):
        self._clear_layouts()
        self._card_cache.clear()
        
        # Инициализация колоды
        suits = ['h', 'd', 'c', 's']
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'j', 'q', 'k', 'a']
        self._deck = [{'rank': rank, 'suit': suit} for suit in suits for rank in ranks]
        random.shuffle(self._deck)
        
        # Раздача карт
        self._player_hand = []
        self._dealer_hand = []
        for _ in range(2):
            if self._deck:
                self._player_hand.append(self._deck.pop())
                self._dealer_hand.append(self._deck.pop())
        
        self._game_over = False
        self._update_ui()
        self._status_label.setText("Ваш ход!")
        self._hit_button.setEnabled(True)
        self._stand_button.setEnabled(True)

    def _clear_layouts(self):
        for layout in [self._dealer_cards_layout, self._player_cards_layout]:
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

    def _update_ui(self):
        self._clear_layouts()
        self._update_dealer_cards()
        self._update_player_cards()
        self._update_scores()

    def _update_dealer_cards(self):
        back_pixmap = self._get_card_pixmap('back', self._brightness)
        
        if not self._game_over:
            # Показываем первую карту дилера и рубашку для остальных
            if self._dealer_hand:
                first_card = self._dealer_hand[0]
                card_key = f"{first_card['rank']}{first_card['suit']}"
                pixmap = self._get_card_pixmap(card_key, self._brightness)
                self._add_card_to_layout(self._dealer_cards_layout, pixmap, card_key)
                
                for _ in range(len(self._dealer_hand) - 1):
                    self._add_card_to_layout(self._dealer_cards_layout, back_pixmap)
        else:
            for card in self._dealer_hand:
                card_key = f"{card['rank']}{card['suit']}"
                pixmap = self._get_card_pixmap(card_key, self._brightness)
                self._add_card_to_layout(self._dealer_cards_layout, pixmap, card_key)

    def _update_player_cards(self):
        for card in self._player_hand:
            card_key = f"{card['rank']}{card['suit']}"
            pixmap = self._get_card_pixmap(card_key, self._brightness)
            self._add_card_to_layout(self._player_cards_layout, pixmap, card_key)

    def _get_card_pixmap(self, card_key, brightness):
        brightness = round(brightness, 2)
        cache_key = f"{card_key}_{brightness}"
        
        if cache_key in self._card_cache:
            return self._card_cache[cache_key]
            
        base_pixmap = self._card_images.get(card_key, self._create_default_card(card_key))
        
        if brightness < 0.99:
            adjusted_pixmap = self._adjust_pixmap_brightness(base_pixmap, brightness)
        else:
            adjusted_pixmap = base_pixmap
            
        self._card_cache[cache_key] = adjusted_pixmap
        return adjusted_pixmap

    def _adjust_pixmap_brightness(self, pixmap, brightness):
        """Оптимизированная коррекция яркости с использованием QImage"""
        image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        bits = image.bits()
        bits.setsize(image.sizeInBytes())
        arr = bytearray(bits)
        
        brightness_int = int(brightness * 100)
        for i in range(0, len(arr), 4):
            arr[i] = (arr[i] * brightness_int) // 100    # Синий
            arr[i+1] = (arr[i+1] * brightness_int) // 100  # Зеленый
            arr[i+2] = (arr[i+2] * brightness_int) // 100  # Красный
            
        return QPixmap.fromImage(QImage(arr, image.width(), image.height(), QImage.Format.Format_ARGB32))

    def _add_card_to_layout(self, layout, pixmap, card_key=None):
        label = QLabel()
        label.setPixmap(pixmap.scaled(*self.CARD_SIZE, Qt.AspectRatioMode.KeepAspectRatio))
        
        if card_key and card_key not in self._card_images:
            label.setText(f"{card_key.upper()}")
            label.setStyleSheet("background-color: white; color: black; padding: 10px;")
        
        layout.addWidget(label)

    def _update_scores(self):
        player_score = self._calculate_hand(self._player_hand)
        self._player_score_label.setText(f"Счет: {player_score}")
        
        if self._game_over:
            dealer_score = self._calculate_hand(self._dealer_hand)
            self._dealer_score_label.setText(f"Счет: {dealer_score}")
        else:
            dealer_score = self._card_value(self._dealer_hand[0]) if self._dealer_hand else 0
            self._dealer_score_label.setText(f"Счет: {dealer_score}+")

    def _card_value(self, card):
        rank = card['rank']
        return 10 if rank in ['j', 'q', 'k'] else 11 if rank == 'a' else int(rank)

    def _calculate_hand(self, hand):
        total = sum(self._card_value(card) for card in hand)
        aces = sum(1 for card in hand if card['rank'] == 'a')
        
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total

    def _hit_me(self):
        if self._deck:
            self._player_hand.append(self._deck.pop())
            self._update_ui()
            
            if self._calculate_hand(self._player_hand) > 21:
                self._end_game("Перебор! Вы проиграли!")

    def _stand(self):
        self._hit_button.setEnabled(False)
        self._stand_button.setEnabled(False)
        self._game_over = True
        self._status_label.setText("Дилер берет карты...")
        
        QTimer.singleShot(1000, self._dealer_move)

    def _dealer_move(self):
        while self._deck and self._calculate_hand(self._dealer_hand) < 17:
            self._dealer_hand.append(self._deck.pop())
        
        self._show_final_result()

    def _show_final_result(self):
        player_score = self._calculate_hand(self._player_hand)
        dealer_score = self._calculate_hand(self._dealer_hand)
        
        if dealer_score > 21:
            result = "Дилер перебрал! Вы выиграли!"
        elif player_score > dealer_score:
            result = "Поздравляем! Вы выиграли!"
        elif player_score == dealer_score:
            result = "Ничья!"
        else:
            result = "Вы проиграли!"
        
        self._end_game(result)

    def _end_game(self, message):
        self._game_over = True
        self._hit_button.setEnabled(False)
        self._stand_button.setEnabled(False)
        self._update_ui()
        self._status_label.setText(message)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._apply_settings()
        
    def _init_ui(self):
        self.setWindowTitle("21 очко")
        self.setGeometry(100, 100, 800, 600)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        self._stack_layout = QVBoxLayout(central_widget)
        self._stack_layout.setContentsMargins(10, 10, 10, 10)
        
        # Создаем виджеты
        self._settings = SettingsManager()
        self._music_player = MusicPlayer()
        
        self._menu_widget = self._create_menu_widget()
        self._settings_widget = self._create_settings_widget()
        self._game_widget = BlackjackWidget(self.show_menu)
        
        # Добавляем виджеты в стек
        self._stack_layout.addWidget(self._menu_widget)
        self._stack_layout.addWidget(self._settings_widget)
        self._stack_layout.addWidget(self._game_widget)
        
        # Показываем меню по умолчанию
        self.show_menu()

    def _create_menu_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title = QLabel("★ 21 ОЧКО ★")
        title.setProperty("class", "gold-title")
        title.setFont(QFont("Arial", 30, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        buttons = [
            ("Играть", self.show_game),
            ("Настройки", self.show_settings),
            ("Выход", self.close)
        ]
        
        for text, callback in buttons:
            btn = QPushButton(text)
            btn.setFont(QFont("Arial", 16))
            btn.clicked.connect(callback)
            layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return widget

    def _create_settings_widget(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        title = QLabel("Настройки")
        title.setProperty("class", "gold-title")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Контроль громкости
        volume_layout = QHBoxLayout()
        volume_label = QLabel("Громкость:")
        self._volume_slider = QSlider(Qt.Orientation.Horizontal)
        self._volume_slider.setRange(0, 100)
        self._volume_slider.setValue(self._settings["volume"])
        
        volume_layout.addWidget(volume_label)
        volume_layout.addWidget(self._volume_slider)
        layout.addLayout(volume_layout)
        
        # Контроль яркости
        brightness_layout = QHBoxLayout()
        brightness_label = QLabel("Яркость:")
        self._brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self._brightness_slider.setRange(30, 100)
        self._brightness_slider.setValue(self._settings["brightness"])
        
        brightness_layout.addWidget(brightness_label)
        brightness_layout.addWidget(self._brightness_slider)
        layout.addLayout(brightness_layout)
        
        # Чекбокс отключения звука
        self._mute_checkbox = QCheckBox("Отключить звук")
        self._mute_checkbox.setChecked(self._settings["mute"])
        layout.addWidget(self._mute_checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Кнопка назад
        back_btn = QPushButton("Назад")
        back_btn.clicked.connect(self.show_menu)
        layout.addWidget(back_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Подключаем сигналы
        self._volume_slider.valueChanged.connect(self._update_volume)
        self._brightness_slider.valueChanged.connect(self._update_brightness)
        self._mute_checkbox.stateChanged.connect(self._update_mute)
        
        return widget

    def _apply_settings(self):
        brightness = self._settings["brightness"] / 100
        self._apply_brightness(brightness)
        
        if not self._settings["mute"]:
            self._music_player.update_settings()

    def _apply_brightness(self, brightness):
        self._game_widget.set_brightness(brightness)
        
        # Обновляем стили для главного окна
        base_color = QColor(13, 86, 31)
        adjusted_base = QColor(
            int(base_color.red() * brightness),
            int(base_color.green() * brightness),
            int(base_color.blue() * brightness)
        )
        
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, adjusted_base)
        self.setPalette(palette)

    def _update_volume(self, value):
        self._settings["volume"] = value
        self._music_player.update_settings()

    def _update_brightness(self, value):
        brightness = value / 100
        self._settings["brightness"] = value
        self._apply_brightness(brightness)

    def _update_mute(self, state):
        self._settings["mute"] = state == Qt.CheckState.Checked.value
        self._music_player.update_settings()

    def show_menu(self):
        self._menu_widget.show()
        self._settings_widget.hide()
        self._game_widget.hide()
        self._settings.save_settings()

    def show_settings(self):
        self._settings_widget.show()
        self._menu_widget.hide()
        self._game_widget.hide()

    def show_game(self):
        self._game_widget.show()
        self._menu_widget.hide()
        self._settings_widget.hide()
        self._game_widget.new_game()

if __name__ == "__main__":
    # Создаем необходимые директории
    required_dirs = [
        os.path.join(BASE_DIR, "cards"),
        os.path.join(BASE_DIR, "sounds")
    ]
    for directory in required_dirs:
        os.makedirs(directory, exist_ok=True)
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())
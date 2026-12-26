# импорты библиотек
import os
import sys
import pygame
import yaml
from ffpyplayer.player import MediaPlayer # эта короче mp4 файлы со звуком играет


# константы для размеров экрана и диалогов
WIDTH, HEIGHT = 1920, 1080

DIALOGUE_FRAME_SIZE = (1200, 300)
DIALOGUE_BOTTOM_PADDING = 10
DIALOGUE_FRAME_INNER_MARGIN_X = 40
DIALOGUE_NAME_OFFSET_Y = 20
DIALOGUE_TEXT_OFFSET_Y = 120

NAV_BUTTON_SIZE = (80, 80)
NAV_BUTTON_GAP = 20

SETTINGS_BUTTON_POS = (20, 20)
SETTINGS_BUTTON_SIZE = (100, 100)

FADE_IN_DURATION_MS = 450
TYPEWRITER_SPEED = 0.05

BUTTON_HOVER_SCALE = 1.10
BUTTON_PRESS_SCALE = 0.92
BUTTON_PRESS_OFFSET_Y = 4

DEFAULT_VOLUME = 0.5

BACKGROUND_MUSIC_VOLUME = 0.075
SFX_VOLUME_MULTIPLIER = 0.7
VOICE_VOLUME_MULTIPLIER = 0.9


# функции для поиска ассетов
def find_assets_dir():
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "menu_assets")


def find_files(asset_dir, exts):
    exts = tuple(exts)
    return [f for f in os.listdir(asset_dir) if f.lower().endswith(exts)]


# функции для загрузки и остановки музыки
def load_music(base_dir):
    music_path = os.path.join(base_dir, 'audio_ogg', 'menu_soundtrack.ogg')
    pygame.mixer.stop()
    pygame.mixer.music.stop()
    pygame.mixer.music.load(music_path)
    pygame.mixer.music.set_volume(0.1)
    pygame.mixer.music.play(-1)


def stop_all_audio():
    pygame.mixer.music.stop()
    pygame.mixer.stop()


# класс для кнопок
class Button:
    # инициализация кнопки
    def __init__(self, text, rect, font, image=None, callback=None):
        self.text = text
        self.rect = pygame.Rect(rect)
        self.font = font
        self.image = image
        self.callback = callback
        self.hover = False
        self.pressed = False
        self.press_time = 0
        self.press_duration = 100
        self.collision_rect = self.rect.copy()

    # отображение кнопки
    def draw(self, surf):
        current_time = pygame.time.get_ticks()

        if self.pressed:
            elapsed = current_time - self.press_time
            if elapsed < self.press_duration:
                scale = BUTTON_PRESS_SCALE
                offset_y = BUTTON_PRESS_OFFSET_Y
            else:
                self.pressed = False
                scale = BUTTON_HOVER_SCALE if self.hover else 1.0
                offset_y = 0
        elif self.hover:
            scale = BUTTON_HOVER_SCALE
            offset_y = 0
        else:
            scale = 1.0
            offset_y = 0

        iw, ih = self.image.get_size()
        base_scale = min(self.rect.w / iw, self.rect.h / ih)
        new_w = max(1, int(iw * base_scale * scale))
        new_h = max(1, int(ih * base_scale * scale))
        img = pygame.transform.smoothscale(self.image, (new_w, new_h))

        px = self.rect.x + (self.rect.w - new_w) // 2
        py = self.rect.y + (self.rect.h - new_h) // 2 + offset_y

        self.collision_rect = pygame.Rect(px, py, new_w, new_h)

        if self.pressed:
            dark_surf = img.copy()
            dark_surf.fill((50, 50, 50), special_flags=pygame.BLEND_RGB_SUB)
            surf.blit(dark_surf, (px, py))
        else:
            surf.blit(img, (px, py))

    # обработка событий для кнопки
    def handle_event(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self.hover = self.collision_rect.collidepoint(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.collision_rect.collidepoint(ev.pos):
                self.pressed = True
                self.press_time = pygame.time.get_ticks()
                if self.callback:
                    self.callback()
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.pressed = False

    # проверка клика по кнопке и установка состояния нажатия
    def handle_click(self, pos):
        if self.collision_rect.collidepoint(pos):
            self.pressed = True
            self.press_time = pygame.time.get_ticks()
            return True
        return False

    # обновление состояния наведения мыши на кнопку
    def set_hover(self, mouse_pos):
        if hasattr(self, 'collision_rect') and self.collision_rect:
            self.hover = self.collision_rect.collidepoint(mouse_pos)
        else:
            self.hover = self.rect.collidepoint(mouse_pos)


# загрузка меню и кнопок из ассетов
def load_assets(asset_dir):
    imgs = find_files(asset_dir, ('.png', '.jpg', '.jpeg'))
    fonts = find_files(asset_dir, ('.ttf', '.otf'))

    name_map = {n.lower(): os.path.join(asset_dir, n) for n in imgs}

    bg_path = name_map.get('menu_bg.png', os.path.join(asset_dir, imgs[0]) if imgs else None)
    play_btn_path = name_map.get('playbutton.png')
    title_btn_path = name_map.get('titlebutton.png')
    exit_btn_path = name_map.get('exitbutton.png')

    font_path = os.path.join(asset_dir, fonts[0]) if fonts else None

    background = pygame.transform.smoothscale(
        pygame.image.load(bg_path).convert(), (WIDTH, HEIGHT)
    )
    play_btn = pygame.image.load(play_btn_path).convert_alpha()
    title_btn = pygame.image.load(title_btn_path).convert_alpha()
    exit_btn = pygame.image.load(exit_btn_path).convert_alpha()

    return background, play_btn, title_btn, exit_btn, font_path


# воспроизведение видео титров
def play_credits_video(screen, clock, video_path):
    stop_all_audio()
    player = MediaPlayer(video_path, ff_opts={'sync': 'audio', 'paused': False})
    eof_detected = False

    try:
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    player.close_player()
                    pygame.quit()
                    sys.exit()
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    player.close_player()
                    return

            frame, val = player.get_frame()
            if val == 'eof':
                if eof_detected:
                    pygame.time.wait(50)
                    return
                eof_detected = True

            if frame is None:
                clock.tick(120)
                continue

            image, _ = frame
            frame_w, frame_h = image.get_size()
            rgb_frame = bytes(image.to_bytearray()[0])

            scale = min(WIDTH / frame_w, HEIGHT / frame_h)
            draw_w = max(1, int(frame_w * scale))
            draw_h = max(1, int(frame_h * scale))

            frame_surface = pygame.image.frombuffer(rgb_frame, (frame_w, frame_h), 'RGB')
            if draw_w != frame_w or draw_h != frame_h:
                frame_surface = pygame.transform.smoothscale(frame_surface, (draw_w, draw_h))

            draw_x = (WIDTH - draw_w) // 2
            draw_y = (HEIGHT - draw_h) // 2

            screen.fill((0, 0, 0))
            screen.blit(frame_surface, (draw_x, draw_y))
            pygame.display.flip()

            if isinstance(val, (int, float)) and val > 0:
                pygame.time.wait(int(val * 1000))
            else:
                clock.tick(120)
    finally:
        player.close_player()


# воспроизведение видео концовки
def play_ending_video(screen, clock, video_path):
    stop_all_audio()
    player = MediaPlayer(video_path, ff_opts={'sync': 'audio', 'paused': False})
    eof_detected = False

    try:
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    player.close_player()
                    pygame.quit()
                    sys.exit()

            frame, val = player.get_frame()
            if val == 'eof':
                if eof_detected:
                    pygame.time.wait(50)
                    return
                eof_detected = True

            if frame is None:
                clock.tick(120)
                continue

            image, _ = frame
            frame_w, frame_h = image.get_size()
            rgb_frame = bytes(image.to_bytearray()[0])

            scale = min(WIDTH / frame_w, HEIGHT / frame_h)
            draw_w = max(1, int(frame_w * scale))
            draw_h = max(1, int(frame_h * scale))

            frame_surface = pygame.image.frombuffer(rgb_frame, (frame_w, frame_h), 'RGB')
            if draw_w != frame_w or draw_h != frame_h:
                frame_surface = pygame.transform.smoothscale(frame_surface, (draw_w, draw_h))

            draw_x = (WIDTH - draw_w) // 2
            draw_y = (HEIGHT - draw_h) // 2

            screen.fill((0, 0, 0))
            screen.blit(frame_surface, (draw_x, draw_y))
            pygame.display.flip()

            if isinstance(val, (int, float)) and val > 0:
                pygame.time.wait(int(val * 1000))
            else:
                clock.tick(120)
    finally:
        player.close_player()


# основной класс игры с диалогами и настройками
class Game:
    # инициализация игры
    def __init__(self, screen, clock, font_names, font_dialogues, base_dir, is_first_game=False):
        self.screen = screen
        self.clock = clock
        self.font_names = font_names
        self.font_dialogues = font_dialogues
        self.base_dir = base_dir
        self.scenes = []
        self.current_scene_idx = 0
        self.current_dialogue_idx = 0
        self.background = None
        self.dialogue_frame = None
        self.option_button = None
        self.back_button = None
        self.forward_button = None
        self.back_button_rect = None
        self.forward_button_rect = None
        self.settings_icon = None
        self.settings_icon_rect = None
        self.is_paused = False
        self.current_branch = None
        self.scene_return_stack = []
        self.choice_hover_index = -1
        self.choice_option_rects = []
        self.choice_font = pygame.font.Font(
            os.path.join(self.base_dir, 'game_fonts', 'Caslon Antique.ttf'), 48
        )
        self._fade_in_start_ms = None
        self._dialogue_start_ms = None
        self._fade_overlay = pygame.Surface((WIDTH, HEIGHT))
        self._fade_overlay.fill((0, 0, 0))
        self.is_running = True
        self.play_ending_video = False
        self.game_ended = False

        self.current_sfx = None
        self.current_voice = None
        self.current_voice_multiplier = 1.0

        self.volume = DEFAULT_VOLUME if is_first_game else 0.5
        self.is_first_game = is_first_game

        stop_all_audio()
        self.play_background_music()
        self.set_volume(self.volume)

        self.back_btn_pressed = False
        self.forward_btn_pressed = False
        self.settings_btn_pressed = False
        self.btn_press_time = 0

        self.pause_assets_loaded = False
        self.pause_continue_img = None
        self.pause_exitmenu_img = None
        self.pause_exitdesktop_img = None
        self.settingsname_img = None
        self.pause_font = None
        self.pause_small_font = None

        self.load_dialogue_frame()
        self.load_navigation_buttons()
        self.load_settings_icon()
        self.load_dialogues()

        if self.scenes:
            self.load_scene(0)

        self._start_fade_in()

    def play_background_music(self):
        music_path = os.path.join(self.base_dir, 'audio_ogg', 'game_soundtrack.ogg')
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(self.volume * BACKGROUND_MUSIC_VOLUME)
        pygame.mixer.music.play(-1)  # -1 для бесконечного цикла

    def stop_all_game_audio(self):
        pygame.mixer.music.stop()
        if self.current_sfx:
            self.current_sfx.stop()
            self.current_sfx = None
        if self.current_voice:
            self.current_voice.stop()
            self.current_voice = None

    def _start_fade_in(self):
        self._fade_in_start_ms = pygame.time.get_ticks()

    # загрузка фрейма для диалогов
    def load_dialogue_frame(self):
        frame_path = os.path.join(self.base_dir, 'hud_assets', 'dialogueframe_new.png')
        if not os.path.isfile(frame_path):
            frame_path = os.path.join(self.base_dir, 'hud_assets', 'dialogueframe.png')
        self.dialogue_frame = pygame.image.load(frame_path)
        self.dialogue_frame = pygame.transform.smoothscale(
            self.dialogue_frame, DIALOGUE_FRAME_SIZE
        ).convert_alpha()

    # загрузка кнопок навигации для диалогов
    def load_navigation_buttons(self):
        hud_dir = os.path.join(self.base_dir, 'hud_assets')
        self.back_button = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(hud_dir, 'backbutton.png')), NAV_BUTTON_SIZE
        ).convert_alpha()
        self.forward_button = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(hud_dir, 'forwardbutton.png')), NAV_BUTTON_SIZE
        ).convert_alpha()
        self.option_button = pygame.image.load(
            os.path.join(hud_dir, 'optionbutton.png')
        ).convert_alpha()

    # загрузка иконки настроек
    def load_settings_icon(self):
        hud_dir = os.path.join(self.base_dir, 'hud_assets')
        self.settings_icon = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(hud_dir, 'settings.png')), SETTINGS_BUTTON_SIZE
        ).convert_alpha()
        self.settings_icon_rect = pygame.Rect(SETTINGS_BUTTON_POS, SETTINGS_BUTTON_SIZE)

    # установка громкости
    def set_volume(self, vol: float):
        self.volume = max(0.0, min(1.0, vol))
        pygame.mixer.music.set_volume(self.volume * BACKGROUND_MUSIC_VOLUME)
        if self.current_sfx:
            self.current_sfx.set_volume(self.volume * SFX_VOLUME_MULTIPLIER)
        if self.current_voice:
            self.current_voice.set_volume(self.volume * VOICE_VOLUME_MULTIPLIER * self.current_voice_multiplier)

    # воспроизведение звукового эффекта
    def play_sfx(self, path: str):
        full_path = os.path.join(self.base_dir, path)
        if self.current_sfx:
            self.current_sfx.stop()
        self.current_sfx = pygame.mixer.Sound(full_path)
        self.current_sfx.set_volume(self.volume * SFX_VOLUME_MULTIPLIER)
        self.current_sfx.play()

    # воспроизведение голоса + установка множителя громкости для разных персонажей
    def play_voice(self, path: str):
        full_path = os.path.join(self.base_dir, path)
        if self.current_voice:
            self.current_voice.stop()

        fname = os.path.basename(path).lower()
        if "v_masuka" in fname:
            self.current_voice_multiplier = 1.8
        elif "m_dexter" in fname:
            self.current_voice_multiplier = 3.7
        elif "d_james" in fname:
            self.current_voice_multiplier = 3.9
        elif "m_brian" in fname:
            self.current_voice_multiplier = 2.3
        elif "f_landi" in fname or "b_angel" in fname:
            self.current_voice_multiplier = 1.2
        else:
            self.current_voice_multiplier = 3.0

        self.current_voice = pygame.mixer.Sound(full_path)
        self.current_voice.set_volume(self.volume * VOICE_VOLUME_MULTIPLIER * self.current_voice_multiplier)
        self.current_voice.play()

    # применение выбора в диалоге
    def apply_choice(self, choice_index):
        dialogue = self.get_current_dialogue()
        if not dialogue or 'choices' not in dialogue:
            return

        choices = dialogue['choices']
        if choice_index < 0 or choice_index >= len(choices):
            return

        selected = choices[choice_index]
        if 'next_scene' in selected:
            source_scene_idx = self.current_scene_idx
            source_dialogue_idx = self.current_dialogue_idx
            target_scene_idx = self.load_scene_by_id(selected['next_scene'])
            if target_scene_idx is not None:
                self.scene_return_stack.append(
                    (target_scene_idx, source_scene_idx, source_dialogue_idx)
                )
            return

        self.current_branch = selected.get('branch', chr(ord('a') + choice_index))
        self.current_dialogue_idx = self._find_next_dialogue_index(self.current_dialogue_idx)
        self._dialogue_start_ms = None
        self.choice_hover_index = 0
        self.choice_option_rects = []

    # загрузка диалогов из yml файла
    def load_dialogues(self):
        yaml_path = os.path.join(self.base_dir, 'dialogues.yml')
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict):
                self.scenes = data.get('scenes', [])
            elif isinstance(data, list):
                self.scenes = data
            else:
                self.scenes = []

    # получение пути к фону сцены
    def _get_scene_background_path(self, scene):
        return scene.get('background')

    # загрузка сцены по id
    def load_scene_by_id(self, scene_id):
        for idx, scene in enumerate(self.scenes):
            if scene.get('id') == scene_id:
                self.load_scene(idx)
                return idx
        return None

    # получение говорящего в диалоге
    def _get_dialogue_speaker(self, dialogue):
        return dialogue.get('speaker') or dialogue.get('character') or 'Декстер Морган'

    # проверка видимости записи диалога
    def _dialogue_entry_visible(self, entry):
        if 'choices' in entry:
            return True
        branch = entry.get('branch')
        if branch is None:
            return True
        if self.current_branch is None:
            return False
        return branch == self.current_branch

    # поиск следующего индекса диалога
    def _find_next_dialogue_index(self, start_idx):
        dialogues = self.get_current_scene_dialogues()
        i = start_idx + 1
        while i < len(dialogues):
            entry = dialogues[i]
            if 'choices' in entry or self._dialogue_entry_visible(entry):
                return i
            i += 1
        return i

    # поиск предыдущего индекса диалога
    def _find_previous_dialogue_index(self, start_idx):
        dialogues = self.get_current_scene_dialogues()
        i = start_idx - 1
        while i >= 0:
            entry = dialogues[i]
            if 'choices' in entry or self._dialogue_entry_visible(entry):
                return i
            i -= 1
        return 0

    # получение диалогов текущей сцены
    def get_current_scene_dialogues(self):
        if self.current_scene_idx < len(self.scenes):
            return self.scenes[self.current_scene_idx].get('dialogues', [])
        return []

    # получение текста диалога
    def _get_dialogue_text(self, dialogue):
        return dialogue.get('text', '')

    # загрузка сцены
    def load_scene(self, scene_idx):
        if scene_idx >= len(self.scenes):
            self.is_running = False
            return

        self.current_scene_idx = scene_idx
        self.current_branch = None
        self.current_dialogue_idx = 0
        self._dialogue_start_ms = None
        self.choice_hover_index = 0
        self.choice_option_rects = []
        scene = self.scenes[scene_idx]

        bg_rel_path = self._get_scene_background_path(scene)
        if bg_rel_path:
            bg_path = os.path.join(self.base_dir, bg_rel_path)
            self.background = self.load_image(bg_path)
        else:
            self.background = None

        self._start_fade_in()
        self.current_dialogue_idx = self._find_next_dialogue_index(-1)

        if 'sfx' in scene:
            self.play_sfx(scene['sfx'])

    def load_image(self, path):
        img = pygame.image.load(path)
        img = pygame.transform.smoothscale(img, (WIDTH, HEIGHT))
        return img.convert()

    # получение текущего диалога
    def get_current_dialogue(self):
        if self.current_scene_idx < len(self.scenes):
            scene = self.scenes[self.current_scene_idx]
            if 'dialogues' in scene and self.current_dialogue_idx < len(scene['dialogues']):
                return scene['dialogues'][self.current_dialogue_idx]
        return None

    # переход к предыдущему диалогу
    def previous_dialogue(self):
        if self.current_scene_idx >= len(self.scenes):
            return

        prev_idx = self._find_previous_dialogue_index(self.current_dialogue_idx)
        if prev_idx < self.current_dialogue_idx:
            self.current_dialogue_idx = prev_idx
            self._dialogue_start_ms = None
            if self.current_voice:
                self.current_voice.stop()
            return

        if self.scene_return_stack and self.scene_return_stack[-1][0] == self.current_scene_idx:
            _, scene_idx, dialogue_idx = self.scene_return_stack.pop()
            self.load_scene(scene_idx)
            self.current_dialogue_idx = dialogue_idx
            self._dialogue_start_ms = None
            if self.current_voice:
                self.current_voice.stop()
            return

        if self.current_scene_idx > 0:
            self.load_scene(self.current_scene_idx - 1)
            scene = self.scenes[self.current_scene_idx]
            dialogues = scene.get('dialogues') or []
            self.current_dialogue_idx = self._find_previous_dialogue_index(len(dialogues))
            self._dialogue_start_ms = None

    # переход к следующему диалогу
    def next_dialogue(self):
        if self.current_scene_idx >= len(self.scenes):
            return

        dialogues = self.get_current_scene_dialogues()
        next_idx = self._find_next_dialogue_index(self.current_dialogue_idx)

        if next_idx < len(dialogues):
            self.current_dialogue_idx = next_idx
            self._dialogue_start_ms = None
            if self.current_voice:
                self.current_voice.stop()
            return

        scene = self.scenes[self.current_scene_idx]
        if scene.get('end'):
            if scene.get('id') == 'final_brother':
                self.play_ending_video = True
            self.game_ended = True
            self.is_running = False
            return

        if self.current_scene_idx < len(self.scenes) - 1:
            self.load_scene(self.current_scene_idx + 1)
        else:
            self.is_running = False

    # загрузка изображений кнопок и шрифтов для меню паузы (выполняется один раз)
    def load_pause_menu_assets(self):
        if self.pause_assets_loaded:
            return

        pause_dir = os.path.join(self.base_dir, 'pause_assets')

        self.pause_continue_img = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(pause_dir, 'continuebutton.png')), (900, 100)
        ).convert_alpha()
        self.pause_exitmenu_img = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(pause_dir, 'exitmenu.png')), (900, 100)
        ).convert_alpha()
        self.pause_exitdesktop_img = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(pause_dir, 'exitdesktop.png')), (900, 100)
        ).convert_alpha()
        self.settingsname_img = pygame.transform.smoothscale(
            pygame.image.load(os.path.join(pause_dir, 'settingsname.png')), (650, 110)
        ).convert_alpha()

        font_path = os.path.join(self.base_dir, 'game_fonts', 'Caslon Antique.ttf')
        self.pause_font = pygame.font.Font(font_path, 56)
        self.pause_small_font = pygame.font.Font(font_path, 90)

        self.pause_assets_loaded = True

    # интерактивное меню паузы: ползунок громкости, кнопки продолжения/выхода, обработка кликов
    def show_pause_menu(self, on_menu=None):
        self.load_pause_menu_assets()

        screen = self.screen
        clock = self.clock
        dragging = False

        game_snapshot = screen.copy()

        dark_overlay = pygame.Surface((WIDTH, HEIGHT))
        dark_overlay.fill((0, 0, 0))
        dark_overlay.set_alpha(200)

        center_x = WIDTH // 2
        btn_w, btn_h = 900, 100
        title_y = 60

        slider_w = 500
        slider_x = center_x - slider_w // 2
        slider_y = title_y + 180
        slider_h = 20
        knob_radius = 26

        buttons_start_y = slider_y + 215
        button_gap = 80

        continue_btn = Button(
            '',
            (center_x - btn_w // 2, buttons_start_y, btn_w, btn_h),
            self.pause_font,
            image=self.pause_continue_img
        )
        exitmenu_btn = Button(
            '',
            (center_x - btn_w // 2, buttons_start_y + btn_h + button_gap, btn_w, btn_h),
            self.pause_font,
            image=self.pause_exitmenu_img
        )
        exitdesktop_btn = Button(
            '',
            (center_x - btn_w // 2, buttons_start_y + 2 * (btn_h + button_gap), btn_w, btn_h),
            self.pause_font,
            image=self.pause_exitdesktop_img
        )

        buttons = [continue_btn, exitmenu_btn, exitdesktop_btn]

        action_pending = None
        action_time = 0
        action_delay = 120

        display_volume = self.volume
        if self.is_first_game:
            self.volume = DEFAULT_VOLUME
            display_volume = DEFAULT_VOLUME
            self.set_volume(DEFAULT_VOLUME)
            self.is_first_game = False

        while True:
            current_time = pygame.time.get_ticks()
            mouse_pos = pygame.mouse.get_pos()

            if action_pending and current_time - action_time > action_delay:
                if action_pending == 'exitdesktop_quit':
                    self.is_running = False
                    pygame.quit()
                    sys.exit()
                if action_pending == 'exitmenu':
                    self.stop_all_game_audio()
                    if on_menu:
                        on_menu()
                    return 'exitmenu'
                return action_pending

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.is_running = False
                    pygame.quit()
                    sys.exit()

                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    mx, my = ev.pos

                    if (slider_y - knob_radius <= my <= slider_y + slider_h + knob_radius
                            and slider_x <= mx <= slider_x + slider_w):
                        dragging = True
                        display_volume = max(0.0, min(1.0, (mx - slider_x) / slider_w))
                        self.set_volume(display_volume)

                    elif continue_btn.handle_click(ev.pos):
                        action_pending = 'continue'
                        action_time = current_time
                    elif exitmenu_btn.handle_click(ev.pos):
                        action_pending = 'exitmenu'
                        action_time = current_time
                    elif exitdesktop_btn.handle_click(ev.pos):
                        action_pending = 'exitdesktop_quit'
                        action_time = current_time

                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    dragging = False

                elif ev.type == pygame.MOUSEMOTION and dragging:
                    mx = ev.pos[0]
                    display_volume = max(0.0, min(1.0, (mx - slider_x) / slider_w))
                    self.set_volume(display_volume)

                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        return 'continue'

            screen.blit(game_snapshot, (0, 0))
            screen.blit(dark_overlay, (0, 0))

            settings_title_x = center_x - self.settingsname_img.get_width() // 2
            screen.blit(self.settingsname_img, (settings_title_x, title_y))

            # рисуем ползунок громкости
            pygame.draw.rect(
                screen, (200, 0, 0),
                (slider_x, slider_y, slider_w, slider_h),
                border_radius=7
            )
            knob_x = int(slider_x + display_volume * slider_w)
            knob_x = max(slider_x, min(slider_x + slider_w, knob_x))
            pygame.draw.circle(
                screen, (255, 255, 255),
                (knob_x, slider_y + slider_h // 2), knob_radius
            )

            vol_surf = self.pause_small_font.render("громкость", True, (255, 255, 255))
            screen.blit(vol_surf, vol_surf.get_rect(center=(center_x, slider_y + 75)))

            # отображение кнопок меню паузы с загруженными изображениями
            for btn in buttons:
                btn.set_hover(mouse_pos)
                btn.draw(screen)

            pygame.display.flip()
            clock.tick(60)

    # обработка кликов мыши, нажатий клавиш, событий кнопок и меню паузы
    def handle_events(self, on_menu=None):
        current_time = pygame.time.get_ticks()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.is_running = False
                pygame.quit()
                sys.exit()

            elif ev.type == pygame.MOUSEMOTION:
                dialogue = self.get_current_dialogue()
                if dialogue and 'choices' in dialogue:
                    hovered = -1
                    for idx, rect in enumerate(self.choice_option_rects):
                        if rect.collidepoint(ev.pos):
                            hovered = idx
                            break
                    self.choice_hover_index = hovered

            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if self.settings_icon_rect and self.settings_icon_rect.collidepoint(ev.pos):
                    self.settings_btn_pressed = True
                    self.btn_press_time = current_time
                    continue

                if self.back_button_rect and self.back_button_rect.collidepoint(ev.pos):
                    self.back_btn_pressed = True
                    self.btn_press_time = current_time
                    continue

                dialogue = self.get_current_dialogue()
                if dialogue and 'choices' in dialogue:
                    continue

                if self.forward_button_rect and self.forward_button_rect.collidepoint(ev.pos):
                    self.forward_btn_pressed = True
                    self.btn_press_time = current_time

            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                dialogue = self.get_current_dialogue()
                if dialogue and 'choices' in dialogue:
                    for idx, rect in enumerate(self.choice_option_rects):
                        if rect.collidepoint(ev.pos):
                            self.apply_choice(idx)
                            return

                if self.settings_btn_pressed and self.settings_icon_rect.collidepoint(ev.pos):
                    self.settings_btn_pressed = False
                    result = self.show_pause_menu(on_menu=on_menu)
                    if result == 'exitmenu':
                        self.is_running = False
                    return

                if self.back_btn_pressed and self.back_button_rect and self.back_button_rect.collidepoint(ev.pos):
                    self.previous_dialogue()

                if self.forward_btn_pressed and self.forward_button_rect and self.forward_button_rect.collidepoint(ev.pos):
                    self.next_dialogue()

                self.back_btn_pressed = False
                self.forward_btn_pressed = False
                self.settings_btn_pressed = False

            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_LEFT:
                    self.previous_dialogue()
                elif ev.key == pygame.K_RIGHT:
                    self.next_dialogue()
                elif ev.key == pygame.K_ESCAPE:
                    result = self.show_pause_menu(on_menu=on_menu)
                    if result == 'exitmenu':
                        self.is_running = False

    # отображение загруженного изображения кнопки с эффектами наведения и нажатия
    def draw_button_with_effect(self, img, rect, is_pressed, is_hover, mouse_pos):
        current_time = pygame.time.get_ticks()

        if is_pressed:
            elapsed = current_time - self.btn_press_time
            if elapsed < 100:
                scale = BUTTON_PRESS_SCALE
                offset_y = BUTTON_PRESS_OFFSET_Y
            else:
                scale = BUTTON_HOVER_SCALE if is_hover else 1.0
                offset_y = 0
        elif is_hover:
            scale = BUTTON_HOVER_SCALE
            offset_y = 0
        else:
            scale = 1.0
            offset_y = 0

        new_w = max(1, int(rect.w * scale))
        new_h = max(1, int(rect.h * scale))
        scaled_img = pygame.transform.smoothscale(img, (new_w, new_h))

        px = rect.x + (rect.w - new_w) // 2
        py = rect.y + (rect.h - new_h) // 2 + offset_y

        if is_pressed:
            dark_surf = scaled_img.copy()
            dark_surf.fill((50, 50, 50), special_flags=pygame.BLEND_RGB_SUB)
            self.screen.blit(dark_surf, (px, py))
        else:
            self.screen.blit(scaled_img, (px, py))

    # отображение вариантов выбора диалога с текстом и стрелкой при наведении
    def draw_choice_options(self, choices, frame_x, frame_y, frame_w):
        option_height = 50
        gap = 10
        start_y = frame_y + DIALOGUE_TEXT_OFFSET_Y

        self.choice_option_rects = []

        for i, choice in enumerate(choices):
            y = start_y + i * (option_height + gap)
            option_w = int(frame_w * 0.6)
            option_x = frame_x + (frame_w - option_w) // 2
            option_rect = pygame.Rect(option_x, y, option_w, option_height)
            self.choice_option_rects.append(option_rect)

            option_text = choice.get('text', '').strip()
            text_surf = self.choice_font.render(option_text, True, (255, 255, 255))
            text_rect = text_surf.get_rect(center=(option_rect.centerx, option_rect.centery))
            self.screen.blit(text_surf, text_rect)

            if i == self.choice_hover_index and self.option_button and self.choice_hover_index != -1:
                arrow_w, arrow_h = 48, 48
                arrow_img = pygame.transform.smoothscale(self.option_button, (arrow_w, arrow_h))
                arrow_x = text_rect.left - arrow_w - 8
                arrow_y = text_rect.top + (text_rect.height - arrow_h) // 2
                self.screen.blit(arrow_img, (arrow_x, arrow_y))

    # отображение полного кадра игры: фона, диалога, кнопок навигации и эффектов
    def draw(self):
        if self.background:
            self.screen.blit(self.background, (0, 0))
        else:
            self.screen.fill((20, 20, 20))

        mouse_pos = pygame.mouse.get_pos()

        if self.settings_icon:
            is_hover = self.settings_icon_rect.collidepoint(mouse_pos)
            self.draw_button_with_effect(
                self.settings_icon, self.settings_icon_rect,
                self.settings_btn_pressed, is_hover, mouse_pos
            )

        dialogue = self.get_current_dialogue()
        if dialogue:
            character_name = self._get_dialogue_speaker(dialogue)

            box_height = DIALOGUE_FRAME_SIZE[1]
            box_y = HEIGHT - box_height - DIALOGUE_BOTTOM_PADDING

            button_size = NAV_BUTTON_SIZE[0]
            gap = NAV_BUTTON_GAP
            frame_w = self.dialogue_frame.get_width()
            total_w = button_size + gap + frame_w + gap + button_size
            start_x = (WIDTH - total_w) // 2
            forward_x = start_x
            frame_x = forward_x + button_size + gap
            back_x = frame_x + frame_w + gap

            if self.dialogue_frame:
                self.screen.blit(self.dialogue_frame, (frame_x, box_y))

            name_surf = self.font_names.render(character_name.upper(), True, (255, 255, 255))
            self.screen.blit(name_surf, (frame_x + DIALOGUE_FRAME_INNER_MARGIN_X, box_y + DIALOGUE_NAME_OFFSET_Y))

            if 'choices' in dialogue:
                self.draw_choice_options(dialogue['choices'], frame_x, box_y, frame_w)
            else:
                dialogue_text = self._get_dialogue_text(dialogue)

                if self._dialogue_start_ms is None:
                    self._dialogue_start_ms = pygame.time.get_ticks()
                    if 'voice' in dialogue:
                        self.play_voice(dialogue['voice'])
                    if 'sfx' in dialogue:
                        self.play_sfx(dialogue['sfx'])

                elapsed_ms = pygame.time.get_ticks() - self._dialogue_start_ms
                chars_to_show = int(elapsed_ms / (TYPEWRITER_SPEED * 1000))
                visible_text = dialogue_text[:chars_to_show]

                margin_x = DIALOGUE_FRAME_INNER_MARGIN_X
                margin_y = box_y + DIALOGUE_TEXT_OFFSET_Y
                max_width = frame_w - 2 * margin_x

                words = visible_text.split()
                lines = []
                current_line = ""

                for word in words:
                    test_line = current_line + " " + word if current_line else word
                    if self.font_dialogues.size(test_line)[0] > max_width:
                        if current_line:
                            lines.append(current_line)
                        current_line = word
                    else:
                        current_line = test_line

                if current_line:
                    lines.append(current_line)

                # отображение текста диалога с эффектом печатной машинки
                for i, line in enumerate(lines):
                    if i < 3:
                        self.screen.blit(
                            self.font_dialogues.render(line, True, (255, 255, 255)),
                            (frame_x + margin_x, margin_y + i * 50)
                        )

            button_y = box_y + (box_height - NAV_BUTTON_SIZE[1]) // 2

            # отображение загруженных изображений навигационных кнопок вперед и назад
            if self.back_button:
                self.back_button_rect = pygame.Rect(forward_x, button_y, NAV_BUTTON_SIZE[0], NAV_BUTTON_SIZE[1])
                self.draw_button_with_effect(
                    self.back_button, self.back_button_rect,
                    self.back_btn_pressed, self.back_button_rect.collidepoint(mouse_pos), mouse_pos
                )

            if self.forward_button:
                self.forward_button_rect = pygame.Rect(back_x, button_y, NAV_BUTTON_SIZE[0], NAV_BUTTON_SIZE[1])
                self.draw_button_with_effect(
                    self.forward_button, self.forward_button_rect,
                    self.forward_btn_pressed, self.forward_button_rect.collidepoint(mouse_pos), mouse_pos
                )

        if self._fade_in_start_ms is not None:
            elapsed = pygame.time.get_ticks() - self._fade_in_start_ms
            if elapsed >= FADE_IN_DURATION_MS:
                self._fade_in_start_ms = None
            else:
                alpha = int(255 * (1.0 - elapsed / FADE_IN_DURATION_MS))
                if alpha > 0:
                    # рисуем затемнение между сценами
                    self._fade_overlay.set_alpha(alpha)
                    self.screen.blit(self._fade_overlay, (0, 0))

        pygame.display.flip()

    # основной игровой цикл: обработка событий, отрисовка, проверка конца игры
    def run(self, on_menu=None):
        while self.is_running:
            self.handle_events(on_menu=on_menu)
            self.draw()
            self.clock.tick(60)

        self.stop_all_game_audio()

        if self.game_ended:
            if self.play_ending_video:
                play_ending_video(
                    self.screen, self.clock,
                    os.path.join(self.base_dir, 'car_ending.mp4')
                )
                self.play_ending_video = False
            play_credits_video(
                self.screen, self.clock,
                os.path.join(self.base_dir, 'credits.mp4')
            )
            return 'ended'
        return 'menu'


# главная функция с главным меню и циклом игры
def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('Dexter - The Game')
    clock = pygame.time.Clock()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    load_music(base_dir)

    asset_dir = find_assets_dir()
    background, play_img, title_img, exit_img, font_path = load_assets(asset_dir)

    base_font = pygame.font.Font(font_path, 56)

    # загрузка шрифтов для игры
    game_fonts_dir = os.path.join(base_dir, 'game_fonts')
    font_names = pygame.font.Font(os.path.join(game_fonts_dir, 'YDKJ_The_Ride2_0.ttf'), 48)
    font_dialogues = pygame.font.Font(os.path.join(game_fonts_dir, 'Caslon Antique.ttf'), 36)

    btn_w, btn_h = 900, 220
    start_y = 360
    gap = 5

    state = {'current': 'menu', 'game': None, 'is_first_game': True}

    def on_play():
        state['game'] = Game(screen, clock, font_names, font_dialogues, base_dir, state['is_first_game'])
        state['is_first_game'] = False
        state['current'] = 'game'

    def on_menu():
        stop_all_audio()
        load_music(base_dir)
        state['current'] = 'menu'

    def on_credits():
        state['current'] = 'credits'

    def on_quit():
        pygame.quit()
        sys.exit()

    # создание кнопок главного меню
    btn_play = Button('ИГРАТЬ', (-90, start_y, btn_w, btn_h), base_font, image=play_img, callback=on_play)
    btn_credits = Button('ТИТРЫ', (-90, start_y + btn_h + gap, btn_w, btn_h), base_font, image=title_img, callback=on_credits)
    btn_quit = Button('ВЫХОД', (-90, start_y + 2 * (btn_h + gap), btn_w, btn_h), base_font, image=exit_img, callback=on_quit)

    buttons = [btn_play, btn_credits, btn_quit]

    # главный цикл игры с меню и состояниями
    while True:
        if state['current'] == 'menu':
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                for b in buttons:
                    b.handle_event(ev)

            screen.blit(background, (0, 0))
            # отображение кнопок главного меню с загруженными изображениями
            for b in buttons:
                b.draw(screen)
            pygame.display.flip()
            clock.tick(60)

        elif state['current'] == 'game':
            if state['game']:
                state['game'].run(on_menu=on_menu)
                stop_all_audio()
                load_music(base_dir)
                state['current'] = 'menu'

        elif state['current'] == 'credits':
            credits_path = os.path.join(base_dir, 'credits.mp4')
            play_credits_video(screen, clock, credits_path)
            stop_all_audio()
            load_music(base_dir)
            state['current'] = 'menu'

        elif state['current'] == 'quit':
            pygame.quit()
            sys.exit()


if __name__ == '__main__':
    main()

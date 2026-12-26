import os
from pathlib import Path
import time

os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
import main as game
from main import pygame

root = Path(__file__).resolve().parent


def test_game():
    pygame.init()
    screen = pygame.display.set_mode((game.WIDTH, game.HEIGHT))
    game.load_assets(game.find_assets_dir())
    game.load_music(str(root))
    fonts = [pygame.font.Font(str(root / "game_fonts" / name), size)
             for name, size in [("YDKJ_The_Ride2_0.ttf", 48), ("Caslon Antique.ttf", 36)]]
    session = game.Game(screen, pygame.time.Clock(), *fonts, str(root), True)
    session.load_pause_menu_assets()
    assert session.scenes and session.get_current_dialogue()
    session.next_dialogue()
    session.previous_dialogue()
    assert session.current_scene_idx == session.current_dialogue_idx == 0
    for i, scene in enumerate(session.scenes):
        session.load_scene(i)
        session.draw()
        for entry in [scene, *scene.get("dialogues", [])]:
            for key in ("voice", "sfx", "background"):
                if key in entry:
                    assert (root / entry[key]).is_file(), entry[key]
    sounds = list((root / "audio_ogg").glob("*.ogg"))
    assert sounds
    for sound in sounds:
        assert pygame.mixer.Sound(str(sound)).get_length() > 0, sound
    for name in ("credits.mp4", "car_ending.mp4"):
        player = game.MediaPlayer(str(root / name), ff_opts={"an": True})
        try:
            deadline = time.monotonic() + 10
            while player.get_frame()[0] is None:
                assert time.monotonic() < deadline, name
                time.sleep(0.01)
        finally:
            player.close_player()
    print(f"Passed {len(session.scenes)} scenes, {len(sounds)} sounds and both video openings")


if __name__ == "__main__":
    try:
        test_game()
    finally:
        pygame.quit()

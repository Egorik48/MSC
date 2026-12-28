import arcade
from arcade import Camera2D

SCREEN_WIDTH = 30 * 16
SCREEN_HEIGHT = 20 * 16
SCREEN_TITLE = "Начало"
PLAYER_SPEED = 2
PLAYER_JUMP = 11
GRAVITY = 1
CAMERA_LERP = 0.12


class Man_with_Guitar(arcade.Sprite):
    """Чел с гитарой"""

    def __init__(self, ):
        super().__init__(scale=1.5)
        self.texture = arcade.load_texture('map/only_person/frame_001.png').flip_left_right()
        self.center_x = 1024 * 2 + 390 * 4
        self.center_y = 32 * 2
        self.run_pics = []  # список кадров персонажа

        for i in range(2, 10):  # загружаем кадры, кроме первого (1 кадр не игра на гитаре)
            self.run_pics.append(arcade.load_texture(f'map/only_person/frame_00{i}.png').flip_left_right())

        self.animation_timer = 0  # таймер для переключения кадров
        self.frame_duration = 0.05  # скорость смены кадров
        self.frame = 0

    def update_animation(self, delta_time: float = 1 / 60, *args,
                         **kwargs) -> None:  # для визуала
        self.animation_timer += delta_time

        # если прошло достаточно времени - переключаем кадр
        if self.animation_timer >= self.frame_duration:
            self.animation_timer = 0
            self.frame = self.frame + 1 if self.frame + 1 != 8 else 0
            self.texture = self.run_pics[self.frame]


class Hero(arcade.Sprite):
    """Игрок"""

    def __init__(self, ):
        super().__init__('map/player/right0.png', scale=0.3)
        self.center_x = 24 * 2
        self.center_y = 32 * 2
        self.duration = 'right'  # значение показывает, в какую сторону повёрнуть персонаж.

        self.frame = 0  # текущее значение кадра анимации
        self.animation_timer = 0  # таймер для переключения кадров
        self.frame_duration = 0.05  # скорость смены кадров

        self.run_pics = []  # список кадров персонажа
        for i in range(4):
            self.run_pics.append(arcade.load_texture(f'map/player/right{i}.png'))
            self.run_pics.append(arcade.load_texture(f'map/player/left{i}.png'))

    def update_animation(self, delta_time: float = 1 / 60, *args,
                         **kwargs) -> None:  # для визуала (при передвижении мы перняем кадр персонажа)
        if self.change_x < 0:  # если персонаж пошёл налево
            self.duration = 'left'
        elif self.change_x > 0:  # если персонаж пошёл направо
            self.duration = 'right'
        else:
            return  # если персонаж не двигается или прыгнуль, то кадр не меняем

        self.animation_timer += delta_time

        # если прошло достаточно времени - переключаем кадр
        if self.animation_timer >= self.frame_duration:
            self.animation_timer = 0
            self.frame = (self.frame + 1) % 4
            self.texture = self.run_pics[2 * self.frame + (1 if self.duration == 'left' else 0)]


class ZeroWindow(arcade.Window):
    def __init__(self, width, height, title):
        super().__init__(width, height, title, center_window=True)
        arcade.set_background_color(arcade.color.WHITE)

        self.background_music = arcade.load_sound('map/music/background.mp3').play(
            loop=True, volume=0.7)  # пока игрок не пройдёт уровень, всё время будет играть фоновая музыка

        self.hit_music = arcade.load_sound('map/music/hit.mp3')  # звук удара (проигрыша)
        self.music_end = arcade.load_sound('map/music/end.mp3')  # звук конца уровня
        self.start_play = False  # проигрывание анимации чела с гитарой

        self.world_camera = Camera2D()  # камера
        self.gui_camera = Camera2D()  # камера

    def setup(self):
        self.player_spritelist = arcade.SpriteList()
        self.player = Hero()
        self.people = Man_with_Guitar()
        self.player_spritelist.append(self.player)
        self.player_spritelist.append(self.people)

        self.tile_map = arcade.load_tilemap('map/map.tmx', scaling=2)  # загрузка карты
        self.scene = arcade.Scene.from_tilemap(self.tile_map)  # контейнер для всех спрайтов в игре
        self.physics_engine = arcade.PhysicsEnginePlatformer(self.player, walls=self.scene["walls"],
                                                             gravity_constant=GRAVITY)

    def on_draw(self):
        self.clear()
        self.world_camera.use()
        self.scene.draw()
        self.player_spritelist.draw()
        self.gui_camera.use()

    def on_update(self, dt):
        self.player.update(dt)
        self.player.update_animation(dt)
        self.physics_engine.update()

        if self.start_play:
            self.people.update_animation(dt)

        # эта часть про передвижение камеры персонажа
        target = (self.player.center_x, self.player.center_y)
        cx, cy = self.world_camera.position
        smooth = (cx + (target[0] - cx) * CAMERA_LERP,
                  cy + (target[1] - cy) * CAMERA_LERP)

        half_w = self.world_camera.viewport_width / 2
        half_h = self.world_camera.viewport_height / 2
        # Ограничим, чтобы за края уровня не выглядывало небо
        world_w = 120 * 16 * 2
        world_h = 20 * 16 * 2
        cam_x = max(half_w, min(world_w - half_w, smooth[0]))
        cam_y = max(half_h, min(world_h - half_h, smooth[1]))

        self.world_camera.position = (cam_x, cam_y)

        """При столкновении персонажа с могилами, он отлетает в начало (можно сказать, что он умер и воскресился)"""
        if arcade.check_for_collision_with_list(self.player, self.scene['dead']):
            arcade.play_sound(self.hit_music)
            self.player.center_x = 24 * 2
            self.player.center_y = 32 * 2
            self.player.texture = arcade.load_texture('map/player/right0.png')

        # когда персонаж завершает уровень, мир замерзает и рпоигрывается музыка
        if not self.start_play and arcade.check_for_collision_with_list(self.player, self.scene['end']):
            self.start_play = True
            arcade.stop_sound(self.background_music)
            self.music_end.play(volume=0.5, loop=True)

    def on_key_press(self, key, modifiers):
        """Движение персонажа"""
        if key == arcade.key.UP:
            if self.physics_engine.can_jump():
                self.player.change_y = PLAYER_JUMP
        elif key == arcade.key.DOWN:
            self.player.change_y = -PLAYER_SPEED
        elif key == arcade.key.LEFT:
            self.player.change_x = -PLAYER_SPEED
        elif key == arcade.key.RIGHT:
            self.player.change_x = PLAYER_SPEED

    def on_key_release(self, key, modifiers):
        if key in [arcade.key.LEFT, arcade.key.RIGHT]:
            self.player.change_x = 0


def setup_game(width=1220, height=850, title="Аркадный Бегун"):
    game = ZeroWindow(width, height, title)
    game.setup()
    return game


def main():
    setup_game(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
    arcade.run()


if __name__ == "__main__":
    main()

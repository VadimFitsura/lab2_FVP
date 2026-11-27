import argparse
import math
from dataclasses import dataclass, replace

import pygame

WIDTH = 1200
HEIGHT = 700
FPS = 60
PPM = 90.0
WORLD_WIDTH = WIDTH / PPM
WALL = 0.12
FLOOR = 600
DT = 1.0 / 240.0
PLAYFIELD = WORLD_WIDTH - 2 * WALL

BG = (16, 22, 32)
GRID = (30, 40, 55)
TEXT = (226, 234, 244)
MUTED = (150, 166, 186)
FLOOR_COLOR = (100, 120, 145)
INK = (16, 23, 32)

DEFAULTS = {
    "A": {"w": 1.6, "h": 1.0, "mass": 4.0, "vx": 3.2, "color": (79, 195, 247)},
    "B": {"w": 1.0, "h": 1.5, "mass": 1.5, "vx": -1.8, "color": (255, 183, 77)},
}


@dataclass
class Body:
    name: str
    w: float
    h: float
    mass: float
    x: float
    vx: float
    color: tuple[int, int, int]

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def energy(self) -> float:
        return 0.5 * self.mass * self.vx**2

    @property
    def momentum(self) -> float:
        return self.mass * self.vx


def ask_number(prompt, default, minimum=None, maximum=None):
    while True:
        raw = input(f"{prompt} [{default:g}]: ").strip().replace(",", ".")
        if not raw:
            value = default
        else:
            try:
                value = float(raw)
            except ValueError:
                print("  Введите число.")
                continue
        if not math.isfinite(value):
            print("  Введите конечное число.")
            continue
        if minimum is not None and value < minimum:
            print(f"  Минимум: {minimum:g}.")
            continue
        if maximum is not None and value > maximum:
            print(f"  Максимум: {maximum:g}.")
            continue
        return value


def read_body(name, max_width):
    default = DEFAULTS[name]
    print(f"\nТело {name}")
    width = ask_number(
        "  Ширина, м", min(default["w"], max_width), 0.2, max_width
    )
    height = ask_number("  Высота, м", default["h"], 0.2, 4.0)
    mass = ask_number("  Масса, кг", default["mass"], 0.1)
    vx = ask_number(
        "  Начальная скорость, м/с", default["vx"], -30.0, 30.0
    )
    return Body(name, width, height, mass, 0.0, vx, default["color"])


def read_bodies():
    print("Параметры тел (Enter — значение по умолчанию).")
    first = read_body("A", PLAYFIELD - 1.5)
    second = read_body("B", PLAYFIELD - 1.0 - first.w)
    first.x = WALL + 0.3
    second.x = WORLD_WIDTH - WALL - 0.3 - second.w
    return [first, second]


class World:
    def __init__(self, bodies):
        self.initial = [replace(body) for body in bodies]
        self.reset()

    def reset(self):
        self.bodies = [replace(body) for body in self.initial]
        self.collisions = 0

    def step(self, dt):
        for body in self.bodies:
            body.x += body.vx * dt

        for body in self.bodies:
            if body.x < WALL:
                body.x = WALL
                body.vx = abs(body.vx)
            elif body.right > WORLD_WIDTH - WALL:
                body.x = WORLD_WIDTH - WALL - body.w
                body.vx = -abs(body.vx)

        first, second = self.bodies
        overlap = first.right - second.x
        if overlap > 0:
            if first.vx > second.vx:
                m1, m2 = first.mass, second.mass
                v1, v2 = first.vx, second.vx
                first.vx = ((m1 - m2) * v1 + 2 * m2 * v2) / (m1 + m2)
                second.vx = ((m2 - m1) * v2 + 2 * m1 * v1) / (m1 + m2)
                self.collisions += 1

            total = first.mass + second.mass
            first.x -= overlap * second.mass / total
            second.x += overlap * first.mass / total

        for body in self.bodies:
            body.x = min(max(body.x, WALL), WORLD_WIDTH - WALL - body.w)


class App:
    def __init__(self, bodies):
        pygame.init()
        pygame.display.set_caption("Лабораторная работа № 2")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.world = World(bodies)
        self.paused = False
        self.accumulator = 0.0
        self.font = pygame.font.SysFont("segoeui,arial", 18)
        self.small = pygame.font.SysFont("segoeui,arial", 15)
        self.bold = pygame.font.SysFont("segoeui,arial", 16, bold=True)
        self.pause_font = pygame.font.SysFont("segoeui,arial", 44, bold=True)

    def draw(self):
        screen = self.screen
        screen.fill(BG)

        for meter in range(1, int(WORLD_WIDTH)):
            x = round(meter * PPM)
            pygame.draw.line(screen, GRID, (x, 0), (x, FLOOR))

        left = round(WALL * PPM)
        right = round((WORLD_WIDTH - WALL) * PPM)
        pygame.draw.rect(screen, (34, 46, 62), (0, 0, left, FLOOR))
        pygame.draw.rect(
            screen, (34, 46, 62), (right, 0, WIDTH - right, FLOOR)
        )
        pygame.draw.line(screen, FLOOR_COLOR, (left, 0), (left, FLOOR), 3)
        pygame.draw.line(
            screen, FLOOR_COLOR, (right, 0), (right, FLOOR), 3
        )
        pygame.draw.rect(
            screen, (9, 13, 20), (0, FLOOR, WIDTH, HEIGHT - FLOOR)
        )
        pygame.draw.line(
            screen, FLOOR_COLOR, (0, FLOOR), (WIDTH, FLOOR), 3
        )

        for body in self.world.bodies:
            self.draw_arrow(body)
            self.draw_body(body)

        self.draw_hud()

        hint = self.small.render(
            "Пробел — пауза · R — сброс · Esc — выход", True, MUTED
        )
        screen.blit(
            hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 22))
        )

        if self.paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            pause = self.pause_font.render("ПАУЗА", True, TEXT)
            screen.blit(
                pause, pause.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            )

        pygame.display.flip()

    def draw_body(self, body):
        rect = pygame.Rect(
            round(body.x * PPM),
            FLOOR - round(body.h * PPM),
            round(body.w * PPM),
            round(body.h * PPM),
        )
        pygame.draw.rect(self.screen, body.color, rect, border_radius=10)
        edge = tuple(min(255, channel + 40) for channel in body.color)
        pygame.draw.rect(self.screen, edge, rect, 2, border_radius=10)

        label = self.bold.render(
            f"{body.name}  {body.mass:g} кг", True, INK
        )
        if (
            label.get_width() <= rect.width
            and label.get_height() <= rect.height
        ):
            self.screen.blit(label, label.get_rect(center=rect.center))

    def draw_arrow(self, body):
        if abs(body.vx) < 1e-6:
            return

        center_x = round((body.x + body.w / 2) * PPM)
        y = FLOOR - round(body.h * PPM) - 24
        length = min(100, 18 + abs(body.vx) * 18)
        direction = 1 if body.vx > 0 else -1
        end_x = round(center_x + direction * length)

        pygame.draw.line(
            self.screen, body.color, (center_x, y), (end_x, y), 3
        )
        pygame.draw.polygon(
            self.screen,
            body.color,
            [
                (end_x, y),
                (end_x - direction * 10, y - 6),
                (end_x - direction * 10, y + 6),
            ],
        )
        label = self.small.render(f"{body.vx:+.2f} м/с", True, body.color)
        self.screen.blit(
            label,
            label.get_rect(center=((center_x + end_x) // 2, y - 16)),
        )

    def draw_hud(self):
        y = 12
        for body in self.world.bodies:
            line = (
                f"{body.name}: m = {body.mass:g} кг, "
                f"{body.w:.1f} × {body.h:.1f} м, "
                f"v = {body.vx:+.2f} м/с"
            )
            self.screen.blit(
                self.font.render(line, True, body.color), (16, y)
            )
            y += 25

        energy = sum(body.energy for body in self.world.bodies)
        momentum = sum(body.momentum for body in self.world.bodies)
        line = (
            f"ΣE = {energy:.2f} Дж,  Σp = {momentum:+.2f} кг·м/с,  "
            f"столкновений: {self.world.collisions}"
        )
        self.screen.blit(self.font.render(line, True, MUTED), (16, y))

    def run(self, max_frames=0):
        running = True
        frame = 0

        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.1)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        self.paused = not self.paused
                        self.accumulator = 0.0
                    elif event.key == pygame.K_r:
                        self.world.reset()
                        self.accumulator = 0.0

            if not self.paused:
                self.accumulator += dt
                while self.accumulator >= DT:
                    self.world.step(DT)
                    self.accumulator -= DT

            self.draw()
            frame += 1
            if max_frames and frame >= max_frames:
                running = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=0)
    args = parser.parse_args()

    app = App(read_bodies())
    try:
        app.run(args.frames)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()

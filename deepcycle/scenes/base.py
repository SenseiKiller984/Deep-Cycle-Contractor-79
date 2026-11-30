"""Scene base class and shared key bindings."""

import pygame

KEYS_LEFT = (pygame.K_LEFT, pygame.K_a)
KEYS_RIGHT = (pygame.K_RIGHT, pygame.K_d)
KEYS_UP = (pygame.K_UP, pygame.K_w, pygame.K_SPACE)
KEYS_DOWN = (pygame.K_DOWN, pygame.K_s)


class Scene:
    def __init__(self, app):
        self.app = app

    def enter(self):
        pass

    def exit(self):
        pass

    def handle(self, events):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass

import math
import os

import pygame


def _load_image(path: str, size: tuple[int, int] | None = None) -> pygame.Surface:
	if os.path.exists(path):
		image = pygame.image.load(path).convert_alpha()
	else:
		fallback_size = size or (64, 64)
		image = pygame.Surface(fallback_size, pygame.SRCALPHA)
		image.fill((35, 52, 88, 230))
		pygame.draw.rect(image, (255, 90, 90), image.get_rect(), 2)
	if size is not None:
		# Keep pixels crisp for this retro UI style.
		image = pygame.transform.scale(image, size)
	return image


def _draw_neon_background(screen: pygame.Surface, now: float) -> None:
	width, height = screen.get_size()

	gradient = pygame.Surface((width, height))
	for y in range(height):
		t = y / max(1, height - 1)
		r = int(12 + 52 * t)
		g = int(8 + 20 * t)
		b = int(30 + 88 * t)
		pygame.draw.line(gradient, (r, g, b), (0, y), (width, y))
	screen.blit(gradient, (0, 0))

	haze = pygame.Surface((width, int(height * 0.35)), pygame.SRCALPHA)
	haze.fill((120, 40, 190, 45))
	screen.blit(haze, (0, int(height * 0.25)))

	skyline_y = int(height * 0.58)
	for i in range(23):
		w = 26 + (i % 6) * 17
		h = 66 + (i % 8) * 21
		x = int(i * (width / 20)) - 15
		y = skyline_y - h
		color_shift = int(10 * math.sin(now * 1.6 + i * 0.7))
		color = (28 + color_shift, 26 + (i % 2) * 3, 66 + color_shift)
		rect = pygame.Rect(x, y, w, h)
		pygame.draw.rect(screen, color, rect)
		for strip in range(3, h - 2, 11):
			line_color = (95, 190, 255, 65 + (strip % 3) * 26)
			window_line = pygame.Surface((max(2, w - 6), 2), pygame.SRCALPHA)
			window_line.fill(line_color)
			screen.blit(window_line, (x + 3, y + strip))

	# Mid-ground neon strips, similar to distant signs.
	for i in range(14):
		x = int(i * (width / 12))
		w = 74 + (i % 4) * 14
		y = int(height * 0.47) + (i % 3) * 2
		for row in range(0, 50, 8):
			alpha = 110 if row % 16 == 0 else 75
			line = pygame.Surface((w, 2), pygame.SRCALPHA)
			line.fill((80, 170, 255, alpha))
			screen.blit(line, (x, y + row))

	floor_h = int(height * 0.27)
	floor_rect = pygame.Rect(0, height - floor_h, width, floor_h)
	pygame.draw.rect(screen, (67, 58, 122), floor_rect)
	pygame.draw.line(screen, (90, 82, 160), (0, height - floor_h), (width, height - floor_h), 2)

	for gy in range(height - floor_h, height, 24):
		pygame.draw.line(screen, (88, 78, 152), (0, gy), (width, gy), 1)
	for gx in range(0, width, 34):
		pygame.draw.line(screen, (78, 70, 136), (gx, height - floor_h), (gx, height), 1)

	# A few light cones for street ambiance.
	for i in range(3):
		lx = int(width * (0.12 + i * 0.24))
		top = int(height * 0.53)
		cone = pygame.Surface((130, 150), pygame.SRCALPHA)
		pygame.draw.polygon(cone, (255, 185, 120, 32), [(65, 0), (0, 150), (130, 150)])
		screen.blit(cone, (lx - 65, top))

	vignette = pygame.Surface((width, height), pygame.SRCALPHA)
	for i in range(7):
		pad = i * 18
		alpha = 28 - i * 3
		pygame.draw.rect(vignette, (0, 0, 0, alpha), (pad, pad, width - 2 * pad, height - 2 * pad), 20)
	screen.blit(vignette, (0, 0))


def show_main_menu(screen: pygame.Surface, clock: pygame.time.Clock, assets_root: str) -> tuple[int, int] | None:
	width, height = screen.get_size()

	logo_path = os.path.join(assets_root, "menu", "5 Logo", "Logo3.png")
	button_path = os.path.join(assets_root, "menu", "6 Buttons", "1", "1_01.png")
	button_hover_path = os.path.join(assets_root, "menu", "6 Buttons", "1", "1_04.png")
	play_icon_path = os.path.join(assets_root, "menu", "3 Icons", "Icons", "Icon_34.png")
	cursor_path = os.path.join(assets_root, "mouse", "1.png")
	menu_music_path = os.path.join(assets_root, "menu", "menu.mp3")

	logo = _load_image(logo_path, (1080, 336))
	play_button = _load_image(button_path, (118, 118))
	play_button_hover = _load_image(button_hover_path, (126, 126))
	level_button_red = _load_image(button_hover_path, (192, 56))
	level_button_gray = _load_image(button_hover_path, (192, 56))
	level_button_gray = level_button_gray.copy()
	level_button_gray.fill((120, 120, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
	play_icon = _load_image(play_icon_path, (22, 22))
	cursor_img = _load_image(cursor_path, (34, 34))

	title_font = pygame.font.SysFont("lucidaconsole", 82, bold=True)
	subtitle_font = pygame.font.SysFont("lucidaconsole", 58, bold=True)
	level_font = pygame.font.SysFont("lucidaconsole", 26, bold=True)
	hint_font = pygame.font.SysFont("lucidaconsole", 24, bold=True)

	running = True
	start_requested = False
	play_rect = pygame.Rect(0, 0, 1, 1)
	difficulty_rects: list[pygame.Rect] = []
	difficulties = ["EASY", "NORMAL", "HARD", "EXTREM"]
	selected_difficulty = 1
	volume = 10
	volume_dragging = False
	pygame.mouse.set_visible(False)
	if os.path.exists(menu_music_path):
		try:
			pygame.mixer.music.load(menu_music_path)
			pygame.mixer.music.set_volume(volume / 100.0)
			pygame.mixer.music.play(-1)
		except pygame.error:
			pass

	while running:
		clock.tick(60)
		now = pygame.time.get_ticks() / 1000.0
		volume_track_rect = pygame.Rect(width - 258, height - 34, 170, 12)
		pygame.mixer.music.set_volume(volume / 100.0)

		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				pygame.mixer.music.stop()
				pygame.mouse.set_visible(True)
				return None
			if event.type == pygame.KEYDOWN:
				if event.key == pygame.K_ESCAPE:
					pygame.mixer.music.stop()
					pygame.mouse.set_visible(True)
					return None
				if event.key in (pygame.K_RETURN, pygame.K_SPACE):
					start_requested = True
				if event.key in (pygame.K_1, pygame.K_KP1):
					selected_difficulty = 0
				if event.key in (pygame.K_2, pygame.K_KP2):
					selected_difficulty = 1
				if event.key in (pygame.K_3, pygame.K_KP3):
					selected_difficulty = 2
				if event.key in (pygame.K_4, pygame.K_KP4):
					selected_difficulty = 3
				if event.key in (pygame.K_LEFT, pygame.K_MINUS, pygame.K_KP_MINUS):
					volume = max(0, volume - 5)
				if event.key in (pygame.K_RIGHT, pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
					volume = min(100, volume + 5)
			if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
				mx, my = event.pos
				for i, rect in enumerate(difficulty_rects):
					if rect.collidepoint(mx, my):
						selected_difficulty = i
				if play_rect.collidepoint(mx, my):
					start_requested = True
				if volume_track_rect.collidepoint(mx, my):
					volume_dragging = True
					volume = int(((mx - volume_track_rect.left) / max(1, volume_track_rect.width)) * 100)
					volume = max(0, min(100, volume))
			if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
				volume_dragging = False
			if event.type == pygame.MOUSEMOTION and volume_dragging:
				mx, _ = event.pos
				volume = int(((mx - volume_track_rect.left) / max(1, volume_track_rect.width)) * 100)
				volume = max(0, min(100, volume))

		_draw_neon_background(screen, now)

		logo_rect = logo.get_rect(midtop=(width // 2, 26))
		screen.blit(logo, logo_rect)

		title = title_font.render("CyberPulse", False, (236, 238, 246))
		title_shadow = title_font.render("CyberPulse", False, (32, 48, 86))
		title_pos = (logo_rect.centerx - title.get_width() // 2, logo_rect.y + 74)
		screen.blit(title_shadow, (title_pos[0] + 5, title_pos[1] + 5))
		screen.blit(title, title_pos)

		difficulty_rects = []
		btn_y = logo_rect.y + 297
		spacing = 220
		start_x = width // 2 - (spacing * 3) // 2
		for i, label in enumerate(difficulties):
			x = start_x + i * spacing
			btn_surface = level_button_red if i == selected_difficulty else level_button_gray
			btn_rect = btn_surface.get_rect(center=(x, btn_y))
			difficulty_rects.append(btn_rect)
			screen.blit(btn_surface, btn_rect)
			text_color = (245, 245, 245) if i == selected_difficulty else (220, 230, 245)
			label_img = level_font.render(label, False, text_color)
			label_rect = label_img.get_rect(center=(btn_rect.centerx, btn_rect.centery + 1))
			screen.blit(label_img, label_rect)

		mouse_pos = pygame.mouse.get_pos()
		play_surface = play_button_hover
		bob = int(2.5 * math.sin(now * 5.0))
		play_rect = play_surface.get_rect(center=(width // 2, int(height * 0.78) + bob))
		screen.blit(play_surface, play_rect)

		icon_rect = play_icon.get_rect(center=(play_rect.centerx + 2, play_rect.centery + 1))
		screen.blit(play_icon, icon_rect)

		pulse = 160 + int(80 * (0.5 + 0.5 * math.sin(now * 3.2)))
		hint = hint_font.render("CLICK PLAY OR PRESS ENTER", False, (pulse, 225, 255))
		hint_rect = hint.get_rect(midtop=(width // 2, play_rect.bottom + 22))
		screen.blit(hint, hint_rect)

		cursor_rect = cursor_img.get_rect(center=mouse_pos)
		screen.blit(cursor_img, cursor_rect)

		volume_knob_x = volume_track_rect.left + int(volume_track_rect.width * (volume / 100.0))
		volume_knob_rect = pygame.Rect(0, 0, 18, 26)
		volume_knob_rect.center = (volume_knob_x, volume_track_rect.centery)
		label = hint_font.render(f"VOL {volume:02d}", False, (235, 240, 255))
		screen.blit(label, (volume_track_rect.left - 90, volume_track_rect.top - 6))
		pygame.draw.rect(screen, (30, 34, 66), volume_track_rect, border_radius=6)
		pygame.draw.rect(screen, (110, 170, 255), (volume_track_rect.left, volume_track_rect.top, volume_knob_x - volume_track_rect.left, volume_track_rect.height), border_radius=6)
		pygame.draw.rect(screen, (235, 235, 245), volume_track_rect, 2, border_radius=6)
		pygame.draw.rect(screen, (250, 210, 120), volume_knob_rect, border_radius=6)
		pygame.draw.rect(screen, (20, 20, 20), volume_knob_rect, 2, border_radius=6)

		pygame.display.flip()

		if start_requested:
			fade = pygame.Surface((width, height))
			fade.fill((0, 0, 0))
			for alpha in range(0, 255, 24):
				fade.set_alpha(alpha)
				screen.blit(fade, (0, 0))
				pygame.display.flip()
				clock.tick(60)
				pygame.mixer.music.stop()
			pygame.mouse.set_visible(True)
			return selected_difficulty, volume

	pygame.mouse.set_visible(True)
	pygame.mixer.music.stop()
	return selected_difficulty, volume

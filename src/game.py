import math
import os
import random

import pygame

from entities import Bullet, Enemy, EnemyBullet, Player, XpDrop
from game_utils import BASE_BPM, BASE_FPS, HEIGHT, WIDTH, estimate_bpm_from_audio, load_image, project_root, split_sprite_strip
from menu import show_main_menu


class Game:
	def __init__(self):
		pygame.init()
		pygame.mixer.init()
		pygame.display.set_caption("DJ Cyborg Arena")
		self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
		self.clock = pygame.time.Clock()

		self.root = project_root()
		self.assets = os.path.join(self.root, "assets")

		self.font = pygame.font.SysFont("consolas", 22)
		self.font_big = pygame.font.SysFont("consolas", 42, bold=True)
		self.card_title_font = pygame.font.SysFont("consolas", 28, bold=True)
		self.card_desc_font = pygame.font.SysFont("consolas", 19)
		self.card_icon_size = (28, 28)

		self.floor_tile = load_image(os.path.join(self.assets, "tiles", "Frame_45.png"), (32, 32))
		self.arena_corner = load_image(os.path.join(self.assets, "tiles", "Frame_46.png"), (32, 32))
		self.arena_edge = load_image(os.path.join(self.assets, "tiles", "Frame_47.png"), (32, 32))
		self.table_image = load_image(os.path.join(self.assets, "menu", "Logo2.png"), (190, 120))
		player_idle = split_sprite_strip(os.path.join(self.assets, "player", "Idle.png"), (58, 58))
		player_walk = split_sprite_strip(os.path.join(self.assets, "player", "Walk.png"), (58, 58))
		gun_img = load_image(os.path.join(self.assets, "gun", "5_1.png"), (18, 14))
		self.enemy_walk_frames = split_sprite_strip(os.path.join(self.assets, "ennemies", "Walk1.png"), (54, 54))
		self.enemy_walk_frames.extend(split_sprite_strip(os.path.join(self.assets, "ennemies", "Walk2.png"), (54, 54)))
		self.enemy_attack_frames = split_sprite_strip(os.path.join(self.assets, "ennemies", "Cyborg_attack1.png"), (54, 54))
		self.enemy_attack_frames.extend(split_sprite_strip(os.path.join(self.assets, "ennemies", "Cyborg_attack2.png"), (54, 54)))
		self.enemy_attack_frames.extend(split_sprite_strip(os.path.join(self.assets, "ennemies", "Cyborg_attack3.png"), (54, 54)))
		self.enemy_hurt_frames = split_sprite_strip(os.path.join(self.assets, "ennemies", "Cyborg_hurt.png"), (54, 54))
		self.enemy_death_frames = split_sprite_strip(os.path.join(self.assets, "ennemies", "Cyborg_death.png"), (54, 54))
		self.drop_image = load_image(os.path.join(self.assets, "ennemies", "drop.png"), (18, 18))
		self.enemy_gun_image = load_image(os.path.join(self.assets, "ennemies", "gun_ennemi.png"), (16, 12))
		self.enemy_bullet_image = load_image(os.path.join(self.assets, "ennemies", "bullet_ennemi.png"), (10, 10))
		self.cursor_image = load_image(os.path.join(self.assets, "mouse", "1.png"), (34, 34))

		self.cyborg_death_sound: pygame.mixer.Sound | None = None
		cyborg_death_path = os.path.join(self.assets, "ennemies", "cyborg_death.mp3")
		if os.path.exists(cyborg_death_path):
			try:
				self.cyborg_death_sound = pygame.mixer.Sound(cyborg_death_path)
				self.cyborg_death_sound.set_volume(0.10)
			except pygame.error:
				self.cyborg_death_sound = None

		self.player_hurt_sound: pygame.mixer.Sound | None = None
		hurt_sound_path = os.path.join(self.assets, "player", "hurt_sound.mp3")
		if os.path.exists(hurt_sound_path):
			try:
				self.player_hurt_sound = pygame.mixer.Sound(hurt_sound_path)
				self.player_hurt_sound.set_volume(0.10)
			except pygame.error:
				self.player_hurt_sound = None
		self.player_hurt_sfx_cooldown = 0.0

		self.player = Player(player_idle, player_walk, gun_img)
		self.bullets: list[Bullet] = []
		self.enemy_bullets: list[EnemyBullet] = []
		self.enemies: list[Enemy] = []
		self.xp_drops: list[XpDrop] = []
		self.shockwaves: list[tuple[pygame.Vector2, float, float]] = []

		self.level = 1
		self.score = 0
		self.base_enemy_count = 6
		self.state = "PLAY"
		self.game_over_reason = ""
		self.game_over_until = 0.0
		self.upgrade_title = ""
		self.upgrade_tip = ""

		self.music_path: str | None = None
		self.bpm = 125
		self.difficulty = 1
		self.music_volume = 0.10
		self.wave_xp = 0
		self.wave_xp_needed = 4
		self.sim_time = 0.0
		self.camera_zoom = 1.35
		self.round_index = 1
		self.round_duration = 60.0
		self.round_time_left = self.round_duration
		self.spawn_timer = 0.0
		self.spawn_interval = 1.1
		self.giant_spawned_this_round = False
		self.wall_thickness = self.arena_edge.get_height()
		self.arena_bounds = pygame.Rect(
			self.wall_thickness,
			self.wall_thickness,
			WIDTH - self.wall_thickness * 2,
			HEIGHT - self.wall_thickness * 2,
		)

		self.mix_table_rect = self.table_image.get_rect(midtop=(WIDTH // 2, 28))
		icons_root = os.path.join(self.assets, "menu", "3 Icons", "Icons")
		self.upgrade_icons: dict[str, pygame.Surface] = {
			"Points de vie (HP)": load_image(os.path.join(icons_root, "Icon_01.png"), self.card_icon_size),
			"Attaque": load_image(os.path.join(icons_root, "Icon_16.png"), self.card_icon_size),
			"Defense": load_image(os.path.join(icons_root, "Icon_40.png"), self.card_icon_size),
			"Vitesse": load_image(os.path.join(icons_root, "Icon_12.png"), self.card_icon_size),
			"Esquive": load_image(os.path.join(icons_root, "Icon_14.png"), self.card_icon_size),
			"Chance": load_image(os.path.join(icons_root, "Icon_09.png"), self.card_icon_size),
			"Critique (taux)": load_image(os.path.join(icons_root, "Icon_29.png"), self.card_icon_size),
			"Degats critiques": load_image(os.path.join(icons_root, "Icon_16.png"), self.card_icon_size),
			"Resistance": load_image(os.path.join(icons_root, "Icon_08.png"), self.card_icon_size),
			"Armure": load_image(os.path.join(icons_root, "Icon_05.png"), self.card_icon_size),
			"Cadence +": load_image(os.path.join(icons_root, "Icon_33.png"), self.card_icon_size),
			"Sonic Damage +": load_image(os.path.join(icons_root, "Icon_16.png"), self.card_icon_size),
			"Move Speed +": load_image(os.path.join(icons_root, "Icon_12.png"), self.card_icon_size),
			"Overdrive Rounds": load_image(os.path.join(icons_root, "Icon_13.png"), self.card_icon_size),
			"Wide Spread": load_image(os.path.join(icons_root, "Icon_29.png"), self.card_icon_size),
			"Resonance Burst": load_image(os.path.join(icons_root, "Icon_37.png"), self.card_icon_size),
			"Piercing Bass": load_image(os.path.join(icons_root, "Icon_38.png"), self.card_icon_size),
			"Echo Trigger": load_image(os.path.join(icons_root, "Icon_32.png"), self.card_icon_size),
			"Vamp Bass": load_image(os.path.join(icons_root, "Icon_30.png"), self.card_icon_size),
			"Life Up": load_image(os.path.join(icons_root, "Icon_01.png"), self.card_icon_size),
		}

		self.stat_cards = self._build_stat_cards()
		self.upgrades = self._build_upgrades()
		self.current_upgrade_options: list[dict] = []
		self.card_rects: list[pygame.Rect] = []

		self.wave_xp_needed = self.xp_needed_for_level(self.level)
		self.start_round(reset_round_number=True)

	def _build_upgrades(self) -> list[dict]:
		return [
			{
				"name": "Cadence +",
				"desc": "+20% fire rate",
				"apply": lambda: setattr(self.player, "fire_rate", self.player.fire_rate * 1.2),
			},
			{
				"name": "Sonic Damage +",
				"desc": "+25% bullet damage",
				"apply": lambda: setattr(self.player, "bullet_damage", self.player.bullet_damage * 1.25),
			},
			{
				"name": "Move Speed +",
				"desc": "+12% movement speed",
				"apply": lambda: setattr(self.player, "speed", self.player.speed * 1.12),
			},
			{
				"name": "Overdrive Rounds",
				"desc": "+30% bullet speed",
				"apply": lambda: setattr(self.player, "bullet_speed", self.player.bullet_speed * 1.3),
			},
			{
				"name": "Wide Spread",
				"desc": "+1 projectile and spread",
				"apply": self._upgrade_multishot,
			},
			{
				"name": "Resonance Burst",
				"desc": "bullets create sonic blast",
				"apply": self._upgrade_aoe,
			},
			{
				"name": "Piercing Bass",
				"desc": "bullets pierce one enemy",
				"apply": lambda: setattr(self.player, "pierce", self.player.pierce + 1),
			},
			{
				"name": "Echo Trigger",
				"desc": "30% chance to fire echo shot",
				"apply": lambda: setattr(self.player, "echo_chance", min(0.9, self.player.echo_chance + 0.3)),
			},
			{
				"name": "Vamp Bass",
				"desc": "heal 8% of hit damage",
				"apply": lambda: setattr(self.player, "life_steal", min(0.4, self.player.life_steal + 0.08)),
			},
			{
				"name": "Life Up",
				"desc": "+20 max hp and full heal",
				"apply": self._upgrade_life,
			},
		]

	def _build_stat_cards(self) -> list[dict]:
		return [
			{"name": "Points de vie (HP)", "desc": "+20 hp max et soin", "apply": self._upgrade_life},
			{"name": "Attaque", "desc": "+1 degat offensif", "apply": lambda: setattr(self.player, "attack_stat", self.player.attack_stat + 1)},
			{"name": "Defense", "desc": "+1 mitigation melee", "apply": lambda: setattr(self.player, "defense", self.player.defense + 1)},
			{"name": "Vitesse", "desc": "+8% vitesse de deplacement", "apply": lambda: setattr(self.player, "speed", self.player.speed * 1.08)},
			{"name": "Esquive", "desc": "+2% chance d esquive", "apply": lambda: setattr(self.player, "evasion", min(0.45, self.player.evasion + 0.02))},
			{"name": "Chance", "desc": "+2% chance de bonus XP", "apply": lambda: setattr(self.player, "luck", min(0.5, self.player.luck + 0.02))},
			{"name": "Critique (taux)", "desc": "+3% chance de crit", "apply": lambda: setattr(self.player, "crit_rate", min(0.85, self.player.crit_rate + 0.03))},
			{"name": "Degats critiques", "desc": "+0.15 multiplicateur crit", "apply": lambda: setattr(self.player, "crit_damage", min(4.0, self.player.crit_damage + 0.15))},
			{"name": "Resistance", "desc": "+1 resist globale", "apply": lambda: setattr(self.player, "resistance", self.player.resistance + 1)},
			{"name": "Armure", "desc": "+1 reduction de degats", "apply": lambda: setattr(self.player, "armor", self.player.armor + 1)},
		]

	def _upgrade_multishot(self) -> None:
		self.player.multishot += 1
		self.player.spread_deg = min(32, self.player.spread_deg + 8)

	def _upgrade_aoe(self) -> None:
		self.player.aoe_radius = min(120, self.player.aoe_radius + 26)

	def _upgrade_life(self) -> None:
		self.player.max_hp += 20
		self.player.hp = self.player.max_hp

	def xp_needed_for_level(self, level: int) -> int:
		return 4 + (max(1, level) - 1) * 2

	def _refresh_round_scaling(self) -> None:
		self.spawn_interval = max(0.22, 1.10 - (self.round_index - 1) * 0.07 - (self.level - 1) * 0.05)

	def _spawn_position_far_from_player(self, min_distance: float = 240.0) -> pygame.Vector2:
		for _ in range(24):
			side = random.choice(["top", "bottom", "left", "right"])
			if side == "top":
				pos = pygame.Vector2(random.randint(self.arena_bounds.left + 20, self.arena_bounds.right - 20), self.arena_bounds.top - 30)
			elif side == "bottom":
				pos = pygame.Vector2(random.randint(self.arena_bounds.left + 20, self.arena_bounds.right - 20), self.arena_bounds.bottom + 30)
			elif side == "left":
				pos = pygame.Vector2(self.arena_bounds.left - 30, random.randint(self.arena_bounds.top + 20, self.arena_bounds.bottom - 20))
			else:
				pos = pygame.Vector2(self.arena_bounds.right + 30, random.randint(self.arena_bounds.top + 20, self.arena_bounds.bottom - 20))

			if (pos - self.player.pos).length() >= min_distance:
				return pos

		return pygame.Vector2(self.arena_bounds.left - 30, self.arena_bounds.top - 30)

	def _play_player_hurt_sound(self) -> None:
		if self.player_hurt_sound is not None and self.player_hurt_sfx_cooldown <= 0.0:
			self.player_hurt_sound.play()
			self.player_hurt_sfx_cooldown = 0.12

	def _apply_damage_to_player(self, raw_damage: float, is_projectile: bool = False) -> None:
		if random.random() < self.player.evasion:
			return
		reduction = self.player.defense * 0.015 + self.player.resistance * 0.012 + self.player.armor * 0.02
		if is_projectile:
			reduction += self.player.resistance * 0.008
		reduction = min(0.78, reduction)
		final_damage = max(1.0, raw_damage * (1.0 - reduction))
		self.player.hp -= final_damage
		self._play_player_hurt_sound()

	def _clear_combat_entities(self) -> None:
		self.enemies.clear()
		self.bullets.clear()
		self.enemy_bullets.clear()
		self.xp_drops.clear()
		self.shockwaves.clear()

	def draw_cursor(self) -> None:
		mouse_pos = pygame.mouse.get_pos()
		cursor_rect = self.cursor_image.get_rect(center=(mouse_pos[0], mouse_pos[1] - 4))
		self.screen.blit(self.cursor_image, cursor_rect)

	def _make_enemy(self, pos: pygame.Vector2, kind: str) -> Enemy:
		base_hp = 36 + self.level * 8 + self.round_index * 5
		base_speed = 88 + self.level * 7 + self.round_index * 4

		if kind == "ranged":
			return Enemy(
				pos,
				self.enemy_walk_frames,
				hp=base_hp * 0.82,
				speed=base_speed * 1.08,
				attack_frames=None,
				hurt_frames=self.enemy_hurt_frames,
				death_frames=self.enemy_death_frames,
				size_scale=0.95,
				contact_damage=6,
				ranged=True,
				shoot_interval=max(0.48, 1.45 - self.round_index * 0.04),
				projectile_speed=280 + self.round_index * 8,
				projectile_damage=8 + self.level * 1.2 + self.round_index * 0.8,
				preferred_range=230,
				xp_value=1,
				kind="ranged",
			)

		if kind == "heavy":
			return Enemy(
				pos,
				self.enemy_walk_frames,
				hp=base_hp * 2.2,
				speed=base_speed * 0.64,
				attack_frames=self.enemy_attack_frames,
				hurt_frames=self.enemy_hurt_frames,
				death_frames=self.enemy_death_frames,
				size_scale=1.45,
				contact_damage=15,
				ranged=False,
				xp_value=2,
				kind="heavy",
			)

		if kind == "giant":
			return Enemy(
				pos,
				self.enemy_walk_frames,
				hp=base_hp * 7.0,
				speed=base_speed * 0.54,
				attack_frames=self.enemy_attack_frames,
				hurt_frames=self.enemy_hurt_frames,
				death_frames=self.enemy_death_frames,
				size_scale=2.1,
				contact_damage=24,
				ranged=False,
				xp_value=6,
				kind="giant",
			)

		return Enemy(
			pos,
			self.enemy_walk_frames,
			hp=base_hp,
			speed=base_speed,
			attack_frames=self.enemy_attack_frames,
			hurt_frames=self.enemy_hurt_frames,
			death_frames=self.enemy_death_frames,
			size_scale=1.0,
			contact_damage=9,
			ranged=False,
			xp_value=1,
			kind="basic",
		)

	def _pick_enemy_kind(self) -> str:
		range_weight = min(0.42, 0.12 + self.round_index * 0.02 + self.level * 0.01)
		heavy_weight = min(0.35, 0.08 + self.round_index * 0.025 + self.level * 0.01)
		roll = random.random()
		if roll < range_weight:
			return "ranged"
		if roll < range_weight + heavy_weight:
			return "heavy"
		return "basic"

	def spawn_enemy(self) -> None:
		pos = self._spawn_position_far_from_player()
		enemy_kind = self._pick_enemy_kind()
		self.enemies.append(self._make_enemy(pos, enemy_kind))

	def start_round(self, reset_round_number: bool = False) -> None:
		if reset_round_number:
			self.round_index = 1
		else:
			self.round_index += 1

		self.round_time_left = self.round_duration
		self.spawn_timer = 0.0
		self.giant_spawned_this_round = False
		self._refresh_round_scaling()

		self._clear_combat_entities()

		if self.round_index % 5 == 0:
			self.giant_spawned_this_round = True
			giant_pos = self._spawn_position_far_from_player(280.0)
			self.enemies.append(self._make_enemy(giant_pos, "giant"))

		initial_count = 3 + self.round_index
		for _ in range(initial_count):
			self.spawn_enemy()

	def pick_upgrade_options(self) -> None:
		self.current_upgrade_options = random.sample(self.upgrades, k=3)
		self.upgrade_title = "STAGE CLEAR - CHOOSE UPGRADE"
		self.upgrade_tip = "Non-stat upgrades appear at the end of each stage"
		self.card_rects = []

	def pick_levelup_options(self) -> None:
		self.current_upgrade_options = random.sample(self.stat_cards, k=3)
		self.upgrade_title = "LEVEL UP - CHOOSE A STAT"
		self.upgrade_tip = "Stats cards appear when your XP bar is full"
		self.card_rects = []

	def load_music(self, path: str) -> bool:
		try:
			pygame.mixer.music.load(path)
			pygame.mixer.music.set_volume(self.music_volume)
			pygame.mixer.music.play(-1)
			self.music_path = path
			calculated_bpm = estimate_bpm_from_audio(path)
			if calculated_bpm is not None:
				self.bpm = max(60, min(220, int(round(calculated_bpm))))
			return True
		except pygame.error:
			return False

	def music_path_for_difficulty(self, difficulty: int) -> str:
		music_files = ["easy.mp3", "normal.mp3", "hard.mp3", "extrem.mp3"]
		index = max(0, min(len(music_files) - 1, difficulty))
		return os.path.join(self.assets, "music", music_files[index])

	def draw_arena(self, target: pygame.Surface | None = None) -> None:
		target = target or self.screen
		target.fill((5, 7, 18))

		inner = self.arena_bounds
		tile_w = self.floor_tile.get_width()
		tile_h = self.floor_tile.get_height()
		for y in range(inner.top, inner.bottom, tile_h):
			for x in range(inner.left, inner.right, tile_w):
				target.blit(self.floor_tile, (x, y))

		# Fill the border ring with the edge sprite.
		edge_size = self.arena_edge.get_width()
		for x in range(inner.left + edge_size, inner.right - edge_size, edge_size):
			target.blit(self.arena_edge, (x, inner.top))
			target.blit(pygame.transform.rotate(self.arena_edge, 180), (x, inner.bottom - edge_size))
		for y in range(inner.top + edge_size, inner.bottom - edge_size, edge_size):
			target.blit(pygame.transform.rotate(self.arena_edge, 90), (inner.left, y))
			target.blit(pygame.transform.rotate(self.arena_edge, 270), (inner.right - edge_size, y))

		# Corners rotate depending on their position.
		corner_size = self.arena_corner.get_width()
		target.blit(self.arena_corner, (inner.left, inner.top))
		target.blit(pygame.transform.rotate(self.arena_corner, 270), (inner.right - corner_size, inner.top))
		target.blit(pygame.transform.rotate(self.arena_corner, 180), (inner.right - corner_size, inner.bottom - corner_size))
		target.blit(pygame.transform.rotate(self.arena_corner, 90), (inner.left, inner.bottom - corner_size))

		# Darken the outer empty areas a bit so the arena reads as a contained room.
		mask = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		mask.fill((0, 0, 0, 90))
		pygame.draw.rect(mask, (0, 0, 0, 0), inner)
		target.blit(mask, (0, 0))

	def draw_player(self, now: float, target: pygame.Surface | None = None) -> None:
		target = target or self.screen
		body = self.player.image
		body_rect = body.get_rect(center=(self.player.pos.x, self.player.pos.y))
		target.blit(body, body_rect)

		mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
		direction = mouse_pos - self.player.pos
		if direction.length_squared() == 0:
			direction = pygame.Vector2(1, 0)
		direction = direction.normalize()
		angle = -math.degrees(math.atan2(direction.y, direction.x))
		side = -1 if mouse_pos.x < self.player.pos.x else 1
		gun_source = pygame.transform.flip(self.player.gun_image, False, True) if side < 0 else self.player.gun_image
		gun = pygame.transform.rotozoom(gun_source, angle, 1.0)
		# Slightly asymmetric anchor: tighter on right, farther on left for better visual balance.
		side_anchor_x = 7 if side > 0 else -19
		gun_center = self.player.pos + pygame.Vector2(side_anchor_x, 2) + direction * 5
		gun_rect = gun.get_rect(center=(gun_center.x, gun_center.y + 2))
		target.blit(gun, gun_rect)

	def _camera_offset(self) -> tuple[int, int]:
		scaled_w = int(WIDTH * self.camera_zoom)
		scaled_h = int(HEIGHT * self.camera_zoom)
		offset_x = int(WIDTH * 0.5 - self.player.pos.x * self.camera_zoom)
		offset_y = int(HEIGHT * 0.5 - self.player.pos.y * self.camera_zoom)
		offset_x = max(WIDTH - scaled_w, min(0, offset_x))
		offset_y = max(HEIGHT - scaled_h, min(0, offset_y))
		return offset_x, offset_y

	def draw_ui(self) -> None:
		hp_ratio = self.player.hp / max(1.0, self.player.max_hp)
		hp_w = 360
		hp_rect_bg = pygame.Rect(22, 22, hp_w, 22)
		hp_rect_fg = pygame.Rect(22, 22, int(hp_w * hp_ratio), 22)
		pygame.draw.rect(self.screen, (20, 20, 20), hp_rect_bg, border_radius=8)
		pygame.draw.rect(self.screen, (0, 230, 150), hp_rect_fg, border_radius=8)
		pygame.draw.rect(self.screen, (240, 240, 240), hp_rect_bg, 2, border_radius=8)

		xp_ratio = self.wave_xp / max(1, self.wave_xp_needed)
		xp_bg = pygame.Rect(22, 52, hp_w, 14)
		xp_fg = pygame.Rect(22, 52, int(hp_w * xp_ratio), 14)
		pygame.draw.rect(self.screen, (18, 18, 18), xp_bg, border_radius=6)
		pygame.draw.rect(self.screen, (110, 170, 255), xp_fg, border_radius=6)
		pygame.draw.rect(self.screen, (240, 240, 240), xp_bg, 2, border_radius=6)

		minutes = int(max(0.0, self.round_time_left)) // 60
		seconds = int(max(0.0, self.round_time_left)) % 60
		round_text = self.font.render(f"ROUND {self.round_index}  {minutes:02d}:{seconds:02d}", True, (240, 240, 240))
		self.screen.blit(round_text, (WIDTH - round_text.get_width() - 22, 22))

	def create_shockwave(self, position: pygame.Vector2, base_radius: float) -> list[Enemy]:
		if self.player.aoe_radius <= 0:
			return []
		radius = max(base_radius, float(self.player.aoe_radius))
		self.shockwaves.append((pygame.Vector2(position), radius, 0.18))
		killed_enemies: list[Enemy] = []
		for enemy in self.enemies:
			if enemy.is_dying:
				continue
			if (enemy.pos - position).length() <= radius:
				if enemy.take_damage(self.player.bullet_damage * 0.45):
					killed_enemies.append(enemy)
		return killed_enemies

	def update_play(self, dt: float, now: float) -> None:
		self.player_hurt_sfx_cooldown = max(0.0, self.player_hurt_sfx_cooldown - dt)
		keys = pygame.key.get_pressed()
		tempo_ratio = self.bpm / BASE_BPM
		# Make high BPM much more punishing than a simple linear multiplier.
		player_scale = tempo_ratio ** 1.70
		world_scale = tempo_ratio ** 2.15
		if self.difficulty == 2:
			player_scale *= 1.22
			world_scale *= 1.50
		elif self.difficulty == 3:
			player_scale *= 2.10
			world_scale *= 4.20

		scaled_dt_player = dt * min(9.0, player_scale)
		scaled_dt_world = dt * min(12.0, world_scale)
		self.sim_time += scaled_dt_world

		self.round_time_left -= dt
		if self.round_time_left <= 0:
			self.player.hp = self.player.max_hp
			self.state = "UPGRADE"
			self.pick_upgrade_options()
			self._clear_combat_entities()
			return

		self.spawn_timer += dt
		while self.spawn_timer >= self.spawn_interval:
			self.spawn_timer -= self.spawn_interval
			self.spawn_enemy()

		self.player.move(scaled_dt_player, keys, self.arena_bounds)
		self.player.update_animation(scaled_dt_player)

		mouse_pressed = pygame.mouse.get_pressed()[0]
		if mouse_pressed:
			target = pygame.Vector2(pygame.mouse.get_pos())
			self.bullets.extend(self.player.shoot(self.sim_time, target))

		for bullet in self.bullets:
			bullet.update(scaled_dt_world)

		self.bullets = [
			b
			for b in self.bullets
			if b.lifetime > 0 and self.arena_bounds.collidepoint(b.pos.x, b.pos.y)
		]

		for enemy in self.enemies:
			enemy.update(scaled_dt_world, self.player.pos)
			if enemy.is_dying:
				continue
			enemy.pos.x = max(self.arena_bounds.left + enemy.radius, min(self.arena_bounds.right - enemy.radius, enemy.pos.x))
			enemy.pos.y = max(self.arena_bounds.top + enemy.radius, min(self.arena_bounds.bottom - enemy.radius, enemy.pos.y))

			enemy_shot = enemy.try_shoot(self.sim_time, self.player.pos)
			if enemy_shot is not None:
				self.enemy_bullets.append(enemy_shot)

			if (enemy.pos - self.player.pos).length() <= (enemy.radius + self.player.radius):
				enemy.trigger_attack()
				if enemy.hit_cooldown <= 0:
					self._apply_damage_to_player(enemy.contact_damage, is_projectile=False)
					enemy.hit_cooldown = 0.7

		for enemy_bullet in self.enemy_bullets:
			enemy_bullet.update(scaled_dt_world)

		active_enemy_bullets: list[EnemyBullet] = []
		for enemy_bullet in self.enemy_bullets:
			if enemy_bullet.lifetime <= 0:
				continue
			if not self.arena_bounds.collidepoint(enemy_bullet.pos.x, enemy_bullet.pos.y):
				continue
			if (enemy_bullet.pos - self.player.pos).length() <= (enemy_bullet.radius + self.player.radius):
				self._apply_damage_to_player(enemy_bullet.damage, is_projectile=True)
				continue
			active_enemy_bullets.append(enemy_bullet)
		self.enemy_bullets = active_enemy_bullets

		for bullet in list(self.bullets):
			for enemy in list(self.enemies):
				if enemy.is_dying:
					continue
				if (enemy.pos - bullet.pos).length() <= (enemy.radius + bullet.radius):
					died = enemy.take_damage(bullet.damage)
					if self.player.life_steal > 0:
						self.player.hp = min(self.player.max_hp, self.player.hp + bullet.damage * self.player.life_steal)

					if self.player.aoe_radius > 0:
						wave_kills = self.create_shockwave(enemy.pos, self.player.aoe_radius)
						for wave_enemy in wave_kills:
							self.score += 10
							self.xp_drops.append(XpDrop(pos=pygame.Vector2(wave_enemy.pos), value=max(1, wave_enemy.xp_value)))
							if self.cyborg_death_sound is not None:
								self.cyborg_death_sound.play()

					if died:
						self.score += 10
						self.xp_drops.append(XpDrop(pos=pygame.Vector2(enemy.pos), value=max(1, enemy.xp_value)))
						if self.cyborg_death_sound is not None:
							self.cyborg_death_sound.play()

					if bullet.pierce > 0:
						bullet.pierce -= 1
					else:
						if bullet in self.bullets:
							self.bullets.remove(bullet)
						break

		alive_enemies: list[Enemy] = []
		for enemy in self.enemies:
			if enemy.is_dying:
				if not enemy.animation_done:
					alive_enemies.append(enemy)
			elif enemy.hp > 0:
				alive_enemies.append(enemy)
		self.enemies = alive_enemies

		remaining_drops: list[XpDrop] = []
		for drop in self.xp_drops:
			if drop.can_collect(self.player.pos, self.player.radius):
				gained_xp = drop.value + (1 if random.random() < self.player.luck else 0)
				self.wave_xp = min(self.wave_xp_needed, self.wave_xp + gained_xp)
			else:
				remaining_drops.append(drop)
		self.xp_drops = remaining_drops

		updated_waves = []
		for center, radius, ttl in self.shockwaves:
			ttl -= scaled_dt_world
			if ttl > 0:
				updated_waves.append((center, radius, ttl))
		self.shockwaves = updated_waves

		if self.player.hp <= 0:
			self.state = "GAME_OVER"
			self.game_over_until = now + 1.2
			self.game_over_reason = "You were overwhelmed by cyborgs"
			return

		if self.wave_xp >= self.wave_xp_needed:
			self.state = "LEVEL_UP"
			self.pick_levelup_options()
			return

	def apply_difficulty(self, difficulty: int) -> None:
		self.difficulty = max(0, min(3, difficulty))
		music_path = self.music_path_for_difficulty(self.difficulty)
		if os.path.exists(music_path):
			self.load_music(music_path)
		else:
			self.music_path = None

	def apply_volume(self, volume_percent: int) -> None:
		self.music_volume = max(0.0, min(1.0, volume_percent / 100.0))
		pygame.mixer.music.set_volume(self.music_volume)

	def draw_play(self, now: float) -> None:
		world = pygame.Surface((WIDTH, HEIGHT))
		self.draw_arena(world)

		for center, radius, ttl in self.shockwaves:
			alpha = int(255 * (ttl / 0.18))
			wave = pygame.Surface((int(radius * 2), int(radius * 2)), pygame.SRCALPHA)
			pygame.draw.circle(wave, (120, 220, 255, alpha), (int(radius), int(radius)), int(radius), width=3)
			world.blit(wave, (center.x - radius, center.y - radius))

		for bullet in self.bullets:
			color = (90, 235, 255)
			pygame.draw.circle(world, color, (int(bullet.pos.x), int(bullet.pos.y)), bullet.radius)

		for enemy_bullet in self.enemy_bullets:
			bullet_rect = self.enemy_bullet_image.get_rect(center=(enemy_bullet.pos.x, enemy_bullet.pos.y))
			world.blit(self.enemy_bullet_image, bullet_rect)

		for enemy in self.enemies:
			rect = enemy.image.get_rect(center=(enemy.pos.x, enemy.pos.y))
			world.blit(enemy.image, rect)
			if enemy.ranged and not enemy.is_dying:
				direction = self.player.pos - enemy.pos
				if direction.length_squared() > 0:
					direction = direction.normalize()
					angle = -math.degrees(math.atan2(direction.y, direction.x))
					side = -1 if self.player.pos.x < enemy.pos.x else 1
					gun_source = pygame.transform.flip(self.enemy_gun_image, False, True) if side < 0 else self.enemy_gun_image
					gun = pygame.transform.rotozoom(gun_source, angle, max(0.8, enemy.size_scale * 0.8))
					side_anchor_x = 6 if side > 0 else -14
					gun_center = enemy.pos + pygame.Vector2(side_anchor_x, 1) + direction * 4
					gun_rect = gun.get_rect(center=(gun_center.x, gun_center.y))
					world.blit(gun, gun_rect)

		for drop in self.xp_drops:
			drop_rect = self.drop_image.get_rect(center=(drop.pos.x, drop.pos.y))
			world.blit(self.drop_image, drop_rect)

		self.draw_player(now, world)
		scaled_world = pygame.transform.scale(world, (int(WIDTH * self.camera_zoom), int(HEIGHT * self.camera_zoom)))
		self.screen.blit(scaled_world, self._camera_offset())
		self.draw_ui()

	def draw_upgrade(self) -> None:
		self.draw_arena(self.screen)

		panel = pygame.Surface((WIDTH - 180, HEIGHT - 160), pygame.SRCALPHA)
		panel.fill((5, 10, 22, 230))
		self.screen.blit(panel, (90, 80))
		title = self.font_big.render(self.upgrade_title or "CHOOSE UPGRADE", True, (240, 240, 255))
		self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 120))

		self.card_rects = []
		card_w, card_h = 300, 260
		start_x = (WIDTH - (3 * card_w + 2 * 30)) // 2
		y = 220
		is_stage_cards = self.state == "UPGRADE"
		if is_stage_cards:
			card_bg_color = (86, 62, 18)
			card_border_color = (255, 212, 96)
			title_color = (255, 230, 150)
			desc_color = (255, 244, 210)
			icon_bg_color = (58, 42, 14)
			icon_border_color = (255, 212, 96)
		else:
			card_bg_color = (30, 42, 78)
			card_border_color = (130, 180, 255)
			title_color = (130, 230, 255)
			desc_color = (240, 240, 240)
			icon_bg_color = (18, 28, 56)
			icon_border_color = (120, 190, 255)

		for i, option in enumerate(self.current_upgrade_options):
			rect = pygame.Rect(start_x + i * (card_w + 30), y, card_w, card_h)
			self.card_rects.append(rect)
			pygame.draw.rect(self.screen, card_bg_color, rect, border_radius=14)
			pygame.draw.rect(self.screen, card_border_color, rect, 2, border_radius=14)

			icon_bg_rect = pygame.Rect(0, 0, 48, 48)
			icon_bg_rect.center = (rect.centerx, rect.y + 40)
			pygame.draw.circle(self.screen, icon_bg_color, icon_bg_rect.center, 24)
			pygame.draw.circle(self.screen, icon_border_color, icon_bg_rect.center, 24, 2)
			card_icon = self.upgrade_icons.get(option["name"])
			if card_icon is not None:
				icon_rect = card_icon.get_rect(center=icon_bg_rect.center)
				self.screen.blit(card_icon, icon_rect)

			title_words = option["name"].split()
			split_idx = max(1, (len(title_words) + 1) // 2)
			title_lines = [" ".join(title_words[:split_idx]), " ".join(title_words[split_idx:])]
			if not title_lines[1]:
				title_lines = [title_lines[0]]

			title_y = rect.y + 76
			for line in title_lines[:2]:
				title_img = self.card_title_font.render(line, True, title_color)
				self.screen.blit(title_img, (rect.centerx - title_img.get_width() // 2, title_y))
				title_y += title_img.get_height() + 4

			desc_words = option["desc"].split()
			split_idx = max(1, (len(desc_words) + 1) // 2)
			desc_lines = [" ".join(desc_words[:split_idx]), " ".join(desc_words[split_idx:])]
			if not desc_lines[1]:
				desc_lines = [desc_lines[0]]

			desc_y = rect.y + 162
			for line in desc_lines[:2]:
				desc_img = self.card_desc_font.render(line, True, desc_color)
				self.screen.blit(desc_img, (rect.centerx - desc_img.get_width() // 2, desc_y))
				desc_y += desc_img.get_height() + 2

		tip = self.font.render(self.upgrade_tip or "Pick a card", True, (255, 255, 255))
		self.screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, HEIGHT - 92))

	def apply_upgrade(self, index: int) -> None:
		if 0 <= index < len(self.current_upgrade_options):
			self.current_upgrade_options[index]["apply"]()
			if self.state == "LEVEL_UP":
				self.level += 1
				self.base_enemy_count += 1
				self.player.hp = min(self.player.max_hp, self.player.hp + self.player.max_hp * 0.2)
				self.wave_xp = 0
				self.wave_xp_needed = self.xp_needed_for_level(self.level)
				self._refresh_round_scaling()
			elif self.state == "UPGRADE":
				self.player.hp = min(self.player.max_hp, self.player.hp + self.player.max_hp * 0.1)
				self.start_round(reset_round_number=False)
			self.state = "PLAY"

	def draw_game_over(self) -> None:
		self.draw_play(pygame.time.get_ticks() / 1000.0)
		overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
		overlay.fill((0, 0, 0, 170))
		self.screen.blit(overlay, (0, 0))

		t1 = self.font_big.render("GAME OVER", True, (255, 90, 90))
		t2 = self.font.render(self.game_over_reason, True, (230, 230, 230))
		t3 = self.font.render("Press R to restart | Esc to quit", True, (230, 230, 230))
		self.screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, HEIGHT // 2 - 80))
		self.screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, HEIGHT // 2 - 28))
		self.screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, HEIGHT // 2 + 14))

	def restart(self) -> None:
		self.player.hp = self.player.max_hp
		self.player.pos = pygame.Vector2(WIDTH * 0.5, HEIGHT * 0.7)
		self.player.last_shot = -1000.0
		self.player.fire_rate = 3.2
		self.player.bullet_speed = 620.0
		self.player.bullet_damage = 22.0
		self.player.bullet_size = 3
		self.player.multishot = 1
		self.player.spread_deg = 0
		self.player.pierce = 0
		self.player.aoe_radius = 0
		self.player.echo_chance = 0.0
		self.player.life_steal = 0.0
		self.sim_time = 0.0
		self.level = 1
		self.score = 0
		self.player.attack_stat = 0
		self.player.defense = 0
		self.player.resistance = 0
		self.player.armor = 0
		self.player.evasion = 0.0
		self.player.luck = 0.0
		self.player.crit_rate = 0.08
		self.player.crit_damage = 1.6
		self.wave_xp = 0
		self.wave_xp_needed = self.xp_needed_for_level(self.level)
		self.state = "PLAY"
		self.start_round(reset_round_number=True)

	def run(self) -> None:
		pygame.mouse.set_visible(False)
		while True:
			menu_result = show_main_menu(self.screen, self.clock, self.assets)
			if menu_result is None:
				pygame.mouse.set_visible(True)
				pygame.quit()
				return
			selected_difficulty, selected_volume = menu_result
			self.apply_difficulty(selected_difficulty)
			self.apply_volume(selected_volume)
			self.restart()
			pygame.mouse.set_visible(True)

			running = True
			while running:
				dt = self.clock.tick(BASE_FPS) / 1000.0
				now = pygame.time.get_ticks() / 1000.0

				for event in pygame.event.get():
					if event.type == pygame.QUIT:
						running = False
						menu_result = None
						break

					if event.type == pygame.KEYDOWN:
						if event.key == pygame.K_ESCAPE:
							running = False
							break

						if event.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
							self.bpm = min(220, self.bpm + 5)
						if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
							self.bpm = max(60, self.bpm - 5)

						if self.state in ("UPGRADE", "LEVEL_UP"):
							if event.key in (pygame.K_1, pygame.K_KP1):
								self.apply_upgrade(0)
							if event.key in (pygame.K_2, pygame.K_KP2):
								self.apply_upgrade(1)
							if event.key in (pygame.K_3, pygame.K_KP3):
								self.apply_upgrade(2)

					if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
						if self.state in ("UPGRADE", "LEVEL_UP"):
							for i, rect in enumerate(self.card_rects):
								if rect.collidepoint(event.pos):
									self.apply_upgrade(i)

				if not running:
					break

				if self.state == "PLAY":
					self.update_play(dt, now)
					self.draw_play(now)
				elif self.state in ("UPGRADE", "LEVEL_UP"):
					self.draw_upgrade()
				elif self.state == "GAME_OVER":
					self.draw_game_over()
					if now >= self.game_over_until:
						running = False
						break

				pygame.display.flip()

			if menu_result is None or not running:
				continue

		pygame.mouse.set_visible(True)
		pygame.quit()
from dataclasses import dataclass
import random

import pygame

from game_utils import HEIGHT, WIDTH, clamp


@dataclass
class Bullet:
	pos: pygame.Vector2
	vel: pygame.Vector2
	damage: float
	radius: int
	lifetime: float
	pierce: int = 0

	def update(self, dt: float) -> None:
		self.pos += self.vel * dt
		self.lifetime -= dt


@dataclass
class EnemyBullet:
	pos: pygame.Vector2
	vel: pygame.Vector2
	damage: float
	radius: int
	lifetime: float

	def update(self, dt: float) -> None:
		self.pos += self.vel * dt
		self.lifetime -= dt


@dataclass
class XpDrop:
	pos: pygame.Vector2
	value: int
	radius: int = 14

	def can_collect(self, player_pos: pygame.Vector2, player_radius: int) -> bool:
		return (self.pos - player_pos).length() <= (self.radius + player_radius)


class Enemy:
	def __init__(
		self,
		pos: pygame.Vector2,
		walk_frames: list[pygame.Surface],
		hp: float,
		speed: float,
		attack_frames: list[pygame.Surface] | None = None,
		hurt_frames: list[pygame.Surface] | None = None,
		death_frames: list[pygame.Surface] | None = None,
		size_scale: float = 1.0,
		contact_damage: float = 8.0,
		ranged: bool = False,
		shoot_interval: float = 1.4,
		projectile_speed: float = 260.0,
		projectile_damage: float = 10.0,
		preferred_range: float = 220.0,
		xp_value: int = 1,
		kind: str = "basic",
	):
		self.pos = pygame.Vector2(pos)
		self.size_scale = size_scale
		self.walk_frames = self._scale_frames(walk_frames, self.size_scale)
		self.attack_frames = self._scale_frames(attack_frames or walk_frames, self.size_scale)
		self.hurt_frames = self._scale_frames(hurt_frames or walk_frames, self.size_scale)
		self.death_frames = self._scale_frames(death_frames or walk_frames, self.size_scale)
		self.frame_time = 0.0
		self.frame_idx = 0
		self.animation_done = False
		self.state = "walk"
		self.kind = kind
		self.radius = max(16, int(22 * self.size_scale))
		self.hp = hp
		self.max_hp = hp
		self.speed = speed
		self.contact_damage = contact_damage
		self.ranged = ranged
		self.shoot_interval = shoot_interval
		self.projectile_speed = projectile_speed
		self.projectile_damage = projectile_damage
		self.preferred_range = preferred_range
		self.xp_value = xp_value
		self.last_shot_time = random.uniform(-shoot_interval, 0.0)
		self.hit_cooldown = 0.0

	def _scale_frames(self, frames: list[pygame.Surface], scale: float) -> list[pygame.Surface]:
		if abs(scale - 1.0) < 1e-3:
			return [frame.copy() for frame in frames]
		scaled: list[pygame.Surface] = []
		for frame in frames:
			w = max(1, int(frame.get_width() * scale))
			h = max(1, int(frame.get_height() * scale))
			scaled.append(pygame.transform.scale(frame, (w, h)))
		return scaled

	def update(self, dt: float, target_pos: pygame.Vector2) -> None:
		if self.state != "death":
			direction = target_pos - self.pos
			distance = direction.length()
			if distance > 0:
				direction = direction.normalize()
				if self.ranged:
					if distance < self.preferred_range * 0.72:
						self.pos -= direction * self.speed * dt
					elif distance > self.preferred_range * 1.18:
						self.pos += direction * self.speed * dt
				else:
					self.pos += direction * self.speed * dt

		self._advance_animation(dt)
		if self.state in ("attack", "hurt") and self.animation_done:
			self.state = "walk"
			self.frame_idx = 0
			self.frame_time = 0.0
			self.animation_done = False

		self.hit_cooldown = max(0.0, self.hit_cooldown - dt)

	def try_shoot(self, now: float, target_pos: pygame.Vector2) -> EnemyBullet | None:
		if not self.ranged or self.state == "death":
			return None
		if now - self.last_shot_time < self.shoot_interval:
			return None

		direction = target_pos - self.pos
		if direction.length_squared() == 0:
			return None
		direction = direction.normalize()

		self.last_shot_time = now
		spawn_pos = self.pos + direction * (self.radius + 6)
		return EnemyBullet(
			pos=pygame.Vector2(spawn_pos),
			vel=direction * self.projectile_speed,
			damage=self.projectile_damage,
			radius=max(4, int(5 * self.size_scale)),
			lifetime=3.2,
		)

	def _advance_animation(self, dt: float) -> None:
		frames = self._frames_for_state()
		if not frames:
			return

		delay = 0.08 if self.state == "attack" else 0.1
		self.frame_time += dt
		if self.frame_time < delay:
			return

		self.frame_time = 0.0
		if self.state in ("attack", "hurt", "death"):
			if self.frame_idx < len(frames) - 1:
				self.frame_idx += 1
			else:
				self.animation_done = True
		else:
			self.frame_idx = (self.frame_idx + 1) % len(frames)

	def _frames_for_state(self) -> list[pygame.Surface]:
		if self.state == "attack":
			return self.attack_frames
		if self.state == "hurt":
			return self.hurt_frames
		if self.state == "death":
			return self.death_frames
		return self.walk_frames

	def take_damage(self, amount: float) -> bool:
		if self.state == "death":
			return False
		self.hp -= amount
		if self.hp <= 0:
			self.state = "death"
			self.frame_idx = 0
			self.frame_time = 0.0
			self.animation_done = False
			return True

		self.state = "hurt"
		self.frame_idx = 0
		self.frame_time = 0.0
		self.animation_done = False
		return False

	def trigger_attack(self) -> None:
		if self.state == "death":
			return
		if self.state != "attack":
			self.state = "attack"
			self.frame_idx = 0
			self.frame_time = 0.0
			self.animation_done = False

	@property
	def is_dying(self) -> bool:
		return self.state == "death"

	@property
	def image(self) -> pygame.Surface:
		frames = self._frames_for_state()
		idx = min(self.frame_idx, len(frames) - 1)
		return frames[idx]


class Player:
	def __init__(self, idle_frames: list[pygame.Surface], walk_frames: list[pygame.Surface], gun_image: pygame.Surface):
		self.pos = pygame.Vector2(WIDTH * 0.5, HEIGHT * 0.7)
		self.idle_frames = idle_frames
		self.walk_frames = walk_frames
		self.gun_image = gun_image
		self.speed = 220.0
		self.max_hp = 100.0
		self.hp = self.max_hp
		self.fire_rate = 3.2
		self.bullet_speed = 620.0
		self.bullet_damage = 22.0
		self.bullet_size = 3
		self.last_shot = -1000.0
		self.radius = 24
		self.multishot = 1
		self.spread_deg = 0
		self.pierce = 0
		self.aoe_radius = 0
		self.echo_chance = 0.0
		self.life_steal = 0.0
		self.attack_stat = 0
		self.defense = 0
		self.resistance = 0
		self.armor = 0
		self.evasion = 0.0
		self.luck = 0.0
		self.crit_rate = 0.08
		self.crit_damage = 1.6
		self.is_moving = False
		self._active_frames = self.idle_frames
		self._frame_time = 0.0
		self._frame_idx = 0

	def move(self, dt: float, keys: pygame.key.ScancodeWrapper, bounds: pygame.Rect | None = None) -> None:
		direction = pygame.Vector2(0, 0)
		if keys[pygame.K_w] or keys[pygame.K_z]:
			direction.y -= 1
		if keys[pygame.K_s]:
			direction.y += 1
		if keys[pygame.K_a] or keys[pygame.K_q]:
			direction.x -= 1
		if keys[pygame.K_d]:
			direction.x += 1

		if direction.length_squared() > 0:
			direction = direction.normalize()
			self.pos += direction * self.speed * dt
			self.is_moving = True
		else:
			self.is_moving = False

		if bounds is None:
			self.pos.x = clamp(self.pos.x, 40, WIDTH - 40)
			self.pos.y = clamp(self.pos.y, 40, HEIGHT - 40)
		else:
			body = self.image
			half_w = max(1, body.get_width() // 2)
			half_h = max(1, body.get_height() // 2)
			bottom_margin = half_h + max(2, int(self.radius * 0.35))
			self.pos.x = clamp(self.pos.x, bounds.left + half_w, bounds.right - half_w)
			self.pos.y = clamp(self.pos.y, bounds.top + half_h, bounds.bottom - bottom_margin)

	def update_animation(self, dt: float) -> None:
		frames = self.walk_frames if self.is_moving else self.idle_frames
		if frames != self._active_frames:
			self._active_frames = frames
			self._frame_time = 0.0
			self._frame_idx = 0

		frame_delay = 0.1 if self.is_moving else 0.18
		self._frame_time += dt
		if self._frame_time >= frame_delay:
			self._frame_time = 0.0
			self._frame_idx = (self._frame_idx + 1) % len(self._active_frames)

	@property
	def image(self) -> pygame.Surface:
		return self._active_frames[self._frame_idx]

	def can_shoot(self, now: float) -> bool:
		return now - self.last_shot >= (1.0 / self.fire_rate)

	def shoot(self, now: float, target: pygame.Vector2) -> list[Bullet]:
		if not self.can_shoot(now):
			return []
		self.last_shot = now

		direction = target - self.pos
		if direction.length_squared() == 0:
			direction = pygame.Vector2(1, 0)
		direction = direction.normalize()
		base_damage = self.bullet_damage * (1.0 + self.attack_stat * 0.03)
		base_lifetime = 1.3

		bullets: list[Bullet] = []
		count = max(1, self.multishot)
		for idx in range(count):
			if count == 1:
				angle_offset = 0
			else:
				angle_offset = -self.spread_deg * 0.5 + (self.spread_deg / (count - 1)) * idx
			shot_dir = direction.rotate(angle_offset)
			is_crit = random.random() < self.crit_rate
			damage = base_damage * (self.crit_damage if is_crit else 1.0)
			bullet = Bullet(
				pos=pygame.Vector2(self.pos),
				vel=shot_dir * self.bullet_speed,
				damage=damage,
				radius=self.bullet_size,
				lifetime=base_lifetime,
				pierce=self.pierce,
			)
			bullets.append(bullet)

			if random.random() < self.echo_chance:
				echo_dir = shot_dir.rotate(random.uniform(-7, 7))
				bullets.append(
					Bullet(
						pos=pygame.Vector2(self.pos),
						vel=echo_dir * self.bullet_speed * 0.92,
						damage=damage * 0.7,
						radius=max(4, self.bullet_size - 1),
						lifetime=max(0.8, base_lifetime * 0.85),
						pierce=0,
					)
				)

		return bullets
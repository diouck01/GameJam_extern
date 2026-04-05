import audioop
import os
import wave

import pygame


WIDTH, HEIGHT = 1280, 720
BASE_FPS = 60
BASE_BPM = 120


def project_root() -> str:
	return os.path.dirname(os.path.dirname(__file__))


def clamp(value: float, minimum: float, maximum: float) -> float:
	return max(minimum, min(value, maximum))


def load_image(path: str, size: tuple[int, int] | None = None) -> pygame.Surface:
	if os.path.exists(path):
		image = pygame.image.load(path).convert_alpha()
	else:
		image = pygame.Surface((64, 64), pygame.SRCALPHA)
		image.fill((255, 0, 100, 200))
		pygame.draw.rect(image, (255, 255, 255), image.get_rect(), 2)

	if size is not None:
		image = pygame.transform.smoothscale(image, size)
	return image


def split_sprite_strip(path: str, size: tuple[int, int] | None = None) -> list[pygame.Surface]:
	if not os.path.exists(path):
		fallback = load_image(path, size)
		return [fallback]

	strip = pygame.image.load(path).convert_alpha()
	frame_height = strip.get_height()
	frame_count = max(1, strip.get_width() // max(1, frame_height))
	frame_width = strip.get_width() // frame_count
	frames: list[pygame.Surface] = []
	for index in range(frame_count):
		frame = strip.subsurface((index * frame_width, 0, frame_width, frame_height)).copy()
		if size is not None:
			frame = pygame.transform.scale(frame, size)
		frames.append(frame)
	return frames


def choose_music_file() -> str | None:
	import tkinter as tk
	from tkinter import filedialog

	root = tk.Tk()
	root.withdraw()
	root.attributes("-topmost", True)
	path = filedialog.askopenfilename(
		title="Choisir une musique techno",
		filetypes=[
			("Audio", "*.mp3 *.wav *.ogg *.flac"),
			("Tous les fichiers", "*.*"),
		],
	)
	root.destroy()
	return path or None


def estimate_bpm_from_audio(path: str) -> float | None:
	try:
		mixer_info = pygame.mixer.get_init()
		if mixer_info is None:
			return None
		sample_rate, sample_size, channels = mixer_info
		sample_width = max(1, abs(sample_size) // 8)
		raw_audio: bytes | None = None

		try:
			sound = pygame.mixer.Sound(path)
			raw_audio = sound.get_raw() if hasattr(sound, "get_raw") else None
		except pygame.error:
			raw_audio = None

		if raw_audio is None and path.lower().endswith(".wav"):
			with wave.open(path, "rb") as wav_file:
				sample_rate = wav_file.getframerate()
				channels = wav_file.getnchannels()
				sample_width = wav_file.getsampwidth()
				raw_audio = wav_file.readframes(wav_file.getnframes())

		if not raw_audio:
			return None

		if channels > 1:
			raw_audio = audioop.tomono(raw_audio, sample_width, 1, 1)

		if sample_width != 2:
			raw_audio = audioop.lin2lin(raw_audio, sample_width, 2)
			sample_width = 2

		frame_duration = 0.04
		frame_size = max(1, int(sample_rate * frame_duration))
		energy: list[float] = []
		for start in range(0, len(raw_audio) - frame_size + 1, frame_size):
			chunk = raw_audio[start : start + frame_size]
			if len(chunk) < frame_size:
				break
			energy.append(float(audioop.rms(chunk, sample_width)))

		if len(energy) < 8:
			return None

		window = 4
		smoothed: list[float] = []
		for i in range(len(energy)):
			left = max(0, i - window)
			right = min(len(energy), i + window + 1)
			smoothed.append(sum(energy[left:right]) / (right - left))

		mean_energy = sum(smoothed) / len(smoothed)
		centered = [value - mean_energy for value in smoothed]

		min_bpm = 70
		max_bpm = 180
		min_lag = max(1, int((60.0 / max_bpm) / frame_duration))
		max_lag = max(min_lag, int((60.0 / min_bpm) / frame_duration))

		best_lag = 0
		best_score = float("-inf")
		for lag in range(min_lag, min(max_lag, len(centered) - 1) + 1):
			score = 0.0
			for i in range(len(centered) - lag):
				score += centered[i] * centered[i + lag]
			if score > best_score:
				best_score = score
				best_lag = lag

		if best_lag <= 0:
			return None

		bpm = 60.0 / (best_lag * frame_duration)
		while bpm < 70.0:
			bpm *= 2.0
		while bpm > 180.0:
			bpm /= 2.0
		return bpm
	except Exception:
		return None
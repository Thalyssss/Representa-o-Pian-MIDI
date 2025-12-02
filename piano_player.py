import pygame
import mido
import math
import sys
import os
import random


try:
    import FreeSimpleGUI as sg
except ImportError:
    try:
        import PySimpleGUI as sg
    except ImportError:
        print("ERRO: Instale a biblioteca: pip install FreeSimpleGUI")
        sys.exit(1)

# ================= CONFIGURAÇÕES =================
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 650
FPS = 60

# Cores
BG_COLOR = (15, 15, 20)
KEY_WHITE = (230, 230, 230)
KEY_BLACK = (20, 20, 20)
NOTE_COLOR = (0, 180, 255)       
WAIT_COLOR = (255, 60, 60)       
PARTIAL_COLOR = (255, 165, 0)    
HIT_COLOR_PERFECT = (255, 215, 0)
HIT_COLOR_GOOD = (0, 255, 0)

# Configuração Piano
MIDI_FIRST = 21 
MIDI_LAST = 108
STOP_LINE_OFFSET = 0.05
CHORD_TOLERANCE = 0.05 

# ================= SISTEMA DE PARTÍCULAS E TEXTO =================
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-6, -2)
        self.life = 255
        self.size = random.randint(3, 6)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 8
        self.size -= 0.1

    def draw(self, screen):
        if self.life > 0 and self.size > 0:
            s = pygame.Surface((int(self.size), int(self.size)), pygame.SRCALPHA)
            r, g, b = self.color
            s.fill((r, g, b, int(self.life)))
            screen.blit(s, (self.x, self.y))

class FloatingText:
    def __init__(self, text, x, y, color):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.life = 255
        self.y_offset = 0

    def update(self):
        self.y_offset -= 1
        self.life -= 5

    def draw(self, screen, font):
        if self.life > 0:
            shadow = font.render(self.text, True, (0,0,0))
            shadow.set_alpha(self.life)
            screen.blit(shadow, (self.x + 2, self.y + self.y_offset + 2))
            surf = font.render(self.text, True, self.color)
            surf.set_alpha(self.life)
            screen.blit(surf, (self.x, self.y + self.y_offset))

# ================= LÓGICA MIDI =================
BLACK_SEMITONES = {1, 3, 6, 8, 10}

def is_black(note):
    return (note % 12) in BLACK_SEMITONES

def build_keys(width, height):
    white_notes = [n for n in range(MIDI_FIRST, MIDI_LAST+1) if not is_black(n)]
    white_w = width / len(white_notes)
    key_h = 120
    
    white_rects = {}
    x = 0
    for n in white_notes:
        white_rects[n] = pygame.Rect(x, height - key_h, math.ceil(white_w), key_h)
        x += white_w
        
    black_rects = {}
    for n in range(MIDI_FIRST, MIDI_LAST+1):
        if is_black(n):
            prev = n - 1
            while prev not in white_rects: prev -= 1
            ref = white_rects[prev]
            bw = ref.width * 0.65
            bh = key_h * 0.65
            bx = ref.x + ref.width - (bw/2)
            black_rects[n] = pygame.Rect(bx, height - key_h, bw, bh)
            
    return white_rects, black_rects

class NoteObject:
    def __init__(self, note, start_time, duration):
        self.note = note
        self.start = start_time
        self.end = start_time + duration
        self.duration = duration
        self.hit = False

def load_midi_file(filename):
    if not filename or filename == "Modo Teste":
        dummy_notes = []
        t = 2.0
        
        for n in range(60, 65):
            dummy_notes.append(NoteObject(n, t, 0.4))
            t += 0.4
        
        
    
        t += 1.0
        dummy_notes.append(NoteObject(60, t, 2.0)) # C4
        dummy_notes.append(NoteObject(64, t, 2.0)) # E4
        dummy_notes.append(NoteObject(67, t, 2.0)) # G4
        
        return dummy_notes, t + 4.0

    print(f"Lendo {filename}...")
    try:
        mid = mido.MidiFile(filename)
    except Exception as e:
        sg.popup_error(f"Erro no MIDI:\n{e}")
        return load_midi_file(None)
    
    notes = []
    current_time = 0
    active_notes = {}
    
    for msg in mid:
        current_time += msg.time
        if msg.type == 'note_on' and msg.velocity > 0:
            active_notes[msg.note] = current_time
        elif (msg.type == 'note_off') or (msg.type == 'note_on' and msg.velocity == 0):
            if msg.note in active_notes:
                start = active_notes.pop(msg.note)
                duration = current_time - start
                notes.append(NoteObject(msg.note, start, duration))
    
    notes.sort(key=lambda x: x.start)
    total_duration = current_time if current_time > 0 else 10
    return notes, total_duration

def get_midi_ports():
    try:
        ports = mido.get_input_names()
        return ports if ports else ["Nenhum piano encontrado"]
    except:
        return ["Erro driver MIDI"]


def start_game(midi_file, midi_port_name, speed):
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    base_name = os.path.basename(midi_file) if midi_file else 'Teste'
    pygame.display.set_caption(f"Synthesia Clone - {base_name}")
    clock = pygame.time.Clock()
    
    font_feedback = pygame.font.SysFont("Arial", 16, bold=True)

    white_keys, black_keys = build_keys(WINDOW_WIDTH, WINDOW_HEIGHT)
    song_notes, total_duration = load_midi_file(midi_file)
    
    in_port = None
    if midi_port_name and "Nenhum" not in midi_port_name:
        try:
            in_port = mido.open_input(midi_port_name)
        except: pass

    song_time = 0.0
    user_pressed = set() 
    target_y = WINDOW_HEIGHT - 120
    is_paused_waiting = False
    pixels_per_second = int(speed)

    particles = []
    floating_texts = []
    
    
    current_chord_group = []

    running = True
    while running:
        dt_ms = clock.tick(FPS)
        dt_sec = dt_ms / 1000.0

        # --- LÓGICA DE DETECÇÃO DE ACORDES E PAUSA ---
        
        remaining_notes = [n for n in song_notes if not n.hit]
        
        current_chord_group = []
        should_pause = False
        
        if remaining_notes:
            first_note = remaining_notes[0]
            
            # 2. Agrupa notas que começam praticamente juntas (forma o acorde)
            
            current_chord_group = [n for n in remaining_notes if abs(n.start - first_note.start) < CHORD_TOLERANCE]
            
            
            if first_note.start <= (song_time + STOP_LINE_OFFSET):
                should_pause = True
                song_time = first_note.start 
                
                
                
                needed_pitches = {n.note for n in current_chord_group}
                
               
                
                if needed_pitches.issubset(user_pressed):
                    
                    for n_obj in current_chord_group:
                        n_obj.hit = True
                        
                        
                        k_rect = white_keys.get(n_obj.note) or black_keys.get(n_obj.note)
                        if k_rect:
                            for _ in range(15):
                                particles.append(Particle(k_rect.centerx, target_y, HIT_COLOR_PERFECT))
                            floating_texts.append(FloatingText("Perfect!", k_rect.centerx - 20, target_y - 50, HIT_COLOR_PERFECT))
                    
                    should_pause = False 
        
        is_paused_waiting = should_pause
        
       
        if not is_paused_waiting:
            song_time += dt_sec

        
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: running = False
        
        if in_port:
            for msg in in_port.iter_pending():
                
                if msg.type == 'note_on' and msg.velocity > 0:
                    user_pressed.add(msg.note)
                elif (msg.type == 'note_off') or (msg.type == 'note_on' and msg.velocity == 0):
                    user_pressed.discard(msg.note)

        
        screen.fill(BG_COLOR)

        
        pygame.draw.rect(screen, (50, 50, 60), (0, target_y, WINDOW_WIDTH, 10))

        
        
        def draw_piano_keys(keys_dict, is_black_key):
            for n, rect in keys_dict.items():
                col = KEY_BLACK if is_black_key else KEY_WHITE
                
                # Se o usuário está apertando a tecla
                if n in user_pressed:
                    col = (100, 200, 255) 
                
                
                if is_paused_waiting:
                    # Se esta nota faz parte do acorde atual
                    in_chord = any(cn.note == n for cn in current_chord_group)
                    if in_chord:
                        if n in user_pressed:
                            col = PARTIAL_COLOR 
                        else:
                            col = WAIT_COLOR 

                
                radius = 3 if is_black_key else 5
                pygame.draw.rect(screen, col, rect, border_bottom_left_radius=radius, border_bottom_right_radius=radius)
                
                
                if not is_black_key:
                    pygame.draw.rect(screen, (255,255,255), (rect.x, rect.y, rect.width, 10)) # Glossy topo
                    pygame.draw.rect(screen, (100,100,100), rect, 1, border_bottom_left_radius=5, border_bottom_right_radius=5)
                else:
                    pygame.draw.rect(screen, (60,60,60), (rect.x + 2, rect.y, rect.width - 4, 15), border_radius=2)

        draw_piano_keys(white_keys, False)
        draw_piano_keys(black_keys, True)

        
        for note_obj in song_notes:
            if note_obj.hit: continue
            
            time_diff = note_obj.start - song_time
            y_pos = target_y - (time_diff * pixels_per_second)
            height = note_obj.duration * pixels_per_second
            rect_y = y_pos - height
            
            if rect_y < WINDOW_HEIGHT and (rect_y + height) > -50:
                color = NOTE_COLOR
                
                
                if is_paused_waiting and note_obj in current_chord_group:
                    if note_obj.note in user_pressed:
                        color = PARTIAL_COLOR 
                    else:
                        color = WAIT_COLOR 

                if is_black(note_obj.note):
                    if note_obj.note in black_keys:
                        k = black_keys[note_obj.note]
                        pygame.draw.rect(screen, color, (k.x, rect_y, k.width, height), border_radius=4)
                        lighter = [min(c + 60, 255) for c in color]
                        pygame.draw.rect(screen, lighter, (k.x + 4, rect_y, k.width - 8, height), border_radius=4)
                else:
                    if note_obj.note in white_keys:
                        k = white_keys[note_obj.note]
                        pygame.draw.rect(screen, color, (k.x+2, rect_y, k.width-4, height), border_radius=4)
                        lighter = [min(c + 60, 255) for c in color]
                        pygame.draw.rect(screen, lighter, (k.x+6, rect_y, k.width-12, height), border_radius=4)

        
        for p in particles[:]:
            p.update()
            p.draw(screen)
            if p.life <= 0: particles.remove(p)

        for ft in floating_texts[:]:
            ft.update()
            ft.draw(screen, font_feedback)
            if ft.life <= 0: floating_texts.remove(ft)

        
        progress = min(song_time / total_duration, 1.0)
        pygame.draw.rect(screen, (40, 40, 40), (0, 0, WINDOW_WIDTH, 10))
        pygame.draw.rect(screen, (0, 200, 100), (0, 0, WINDOW_WIDTH * progress, 10))

        pygame.display.flip()

    if in_port: in_port.close()
    pygame.quit()

# ================= MENU =================
def launcher():
    sg.theme('DarkGrey13')
    midi_ports = get_midi_ports()
    
    layout = [
        [sg.Text('Synthesia Clone (Educacional)', font=('Helvetica', 18, 'bold'))],
        [sg.HorizontalSeparator()],
        [sg.Text('Arquivo MIDI:', size=(15,1)), sg.Input(key='-FILE-'), sg.FileBrowse('Buscar', file_types=(("MIDI", "*.mid"),))],
        [sg.Text('Piano MIDI:', size=(15,1)), sg.Combo(midi_ports, default_value=midi_ports[0], key='-PORT-', size=(40,1))],
        [sg.Text('Velocidade:', size=(15,1)), sg.Slider(range=(100, 500), default_value=200, orientation='h', key='-SPEED-')],
        [sg.VPush()],
        [sg.Button('TOCAR AGORA', size=(20, 2), button_color=('white', '#007ACC'), font=('Helvetica', 12, 'bold')), sg.Button('Sair')]
    ]

    window = sg.Window('Launcher', layout, size=(600, 300))

    while True:
        event, values = window.read()
        if event in (sg.WIN_CLOSED, 'Sair'): break
        
        if event == 'TOCAR AGORA':
            f, p, s = values['-FILE-'], values['-PORT-'], values['-SPEED-']
            window.close()
            start_game(f, p, s)
            break
    window.close()

if __name__ == "__main__":
    launcher()
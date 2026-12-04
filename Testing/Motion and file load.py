import pygame
import sys
import copy
import json
from pygame._sdl2 import Window
from pathlib import Path
import itertools
import math

pygame.init()
font = pygame.font.Font(None, 28)

screen = pygame.display.set_mode((0, 0), pygame.NOFRAME | pygame.DOUBLEBUF)

pygame.display.set_caption("Physics")

clock = pygame.time.Clock()

windowRect = screen.get_rect()
centerPos = ((windowRect.left + windowRect.right) // 2, (windowRect.top + windowRect.bottom) // 2)
centerPosX, centerPosY = centerPos

mass = 10

v = [25.0, 25.0]
a = [-25.0, -9.81]
timeScale = 0.0
elapsedTime = 0.0

dt = 0
save_status = None
save_status_until = 0
saves_dir = Path(__file__).resolve().parent.parent / "Saves"
saves_dir.mkdir(parents=True, exist_ok=True)
             
             
             
                    
class Body:
    def __init__(self, dy, dx, radius, mass, v, a, color=(255, 255, 255)):
        self.dx = centerPosX + dx
        self.dy = centerPosY + dy

        self.vx = v[0]
        self.vy = v[1]

        self.ax = a[0]
        self.ay = a[1]

        self.mass = mass
        self.r = radius
        self.color = color
        
    @staticmethod
    def handle_collisions(objects, restitution=1.0):
        for c1, c2 in itertools.combinations(objects,2):
            dx = c2.dx - c1.dx
            dy = c2.dy - c1.dy
            dist_sq = dx * dx + dy * dy
            rad_sum = c1.r + c2.r
            
            if dist_sq <= rad_sum * rad_sum:
                dist = math.sqrt(dist_sq)
                
                if dist == 0:
                    nx, ny = 1, 0
                    overlap = rad_sum
                else:
                    nx = dx / dist
                    ny = dy / dist
                    overlap = rad_sum - dist
                
                total_mass = c1.mass + c2.mass
                c1.dx -= nx * (overlap * (c2.mass / total_mass))
                c1.dy -= ny * (overlap * (c2.mass / total_mass))
                c2.dx += nx * (overlap * (c1.mass / total_mass))
                c2.dy += ny * (overlap * (c1.mass / total_mass))
                
                rvx = c2.vx - c1.vx
                rvy = c2.vy - c1.vy
                vel_along_normal = rvx * nx + rvy * ny
                
                if vel_along_normal > 0:
                    continue
                
                J = -(1 + restitution) * vel_along_normal
                J /= (1 / c1.mass) + (1 / c2.mass)
                
                Jx = J * nx
                Jy = J * ny
                
                c1.vx -= Jx / c1.mass
                c1.vy -= Jy / c1.mass
                c2.vx += Jx / c2.mass
                c2.vy += Jy / c2.mass
                
                
    def update(self, dt):
            self.vx += self.ax * dt
            self.vy += self.ay * dt
            
            self.dx += self.vx * dt
            self.dy -= self.vy * dt
            
            Body.handle_collisions(objects)
    
            pygame.draw.circle(screen, self.color, (self.dx, self.dy), self.r)
            
        

objects = []

dragging = False
dragOffset = (0, 0)





import tkinter as tk
from tkinter import filedialog

# Initialize tkinter and hide its root window
root = tk.Tk()
root.withdraw()
root.attributes('-topmost', True)  # Bring dialog to the front

class FileHandler:
    loaded = None
    # Open file explorer dialog
    def load():
        global objects, initial_objects, elapsedTime, save_status, save_status_until

        file_path = filedialog.askopenfilename(
            title='Select Data File',
            initialdir=str(saves_dir),
            filetypes=[
                ('JSON files', '*.json *.JSON'),
            ],
        )

        if file_path:
            save_status = 'Loading...'
            status_surface = font.render(save_status, True, (255, 255, 255))
            screen.blit(status_surface, (10, windowRect.height - status_surface.get_height() - 10))
            pygame.display.flip()

            with open(file_path, 'r') as f:
                data = json.load(f)

            loaded_objects = []
            for item in data['objects']:
                obj = Body(
                    item['y'],
                    item['x'],
                    item['radius'],
                    item.get('mass', mass),
                    item['v'],
                    item['a'],
                    tuple(item.get('rgb', (255, 255, 255))),
                )
                loaded_objects.append(obj)

            objects = loaded_objects
            initial_objects = copy.deepcopy(objects)
            elapsedTime = 0.0
            FileHandler.loaded = file_path
            save_status = 'Loaded!'
            save_status_until = pygame.time.get_ticks() + 1200

    def save():
        global initial_objects, save_status, save_status_until

        if FileHandler.loaded == None: 
            file_path = filedialog.asksaveasfilename(
                title='Save Data File',
                initialdir=str(saves_dir),
                defaultextension='.JSON',
                filetypes=[
                    ('JSON files', '*.json *.JSON'),
                ],
            )
        else:
            file_path = FileHandler.loaded

        if file_path:
            save_status = 'Saving...'
            status_surface = font.render(save_status, True, (255, 255, 255))
            screen.blit(status_surface, (10, windowRect.height - status_surface.get_height() - 10))
            pygame.display.flip()

            data = {'objects': []}
            for obj in initial_objects:
                if not isinstance(obj, Body):
                    continue

                data['objects'].append({
                    'x': obj.dx - centerPosX,
                    'y': obj.dy - centerPosY,
                    'radius': obj.r,
                    'mass': obj.mass,
                    'v': [obj.vx, obj.vy],
                    'a': [obj.ax, obj.ay],
                    'rgb': list(obj.color),
                })

            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            FileHandler.loaded = file_path
            save_status = 'Saved!'
            save_status_until = pygame.time.get_ticks() + 1200

initial_objects = copy.deepcopy(objects)
properties_open = False
selected_body = None



class Properties:
    fields = [('x', 'dx'), ('y', 'dy'), ('vx', 'vx'), ('vy', 'vy'),
              ('ax', 'ax'), ('ay', 'ay'), ('radius', 'r'), ('mass', 'mass')]
    window = None
    body = None
    variables = []
    entries = []
    sliders = []
    updating_values = False

    @classmethod
    def persist(cls, body):
        if body in objects:
            index = objects.index(body)
            if index < len(initial_objects):
                initial_objects[index] = copy.deepcopy(body)

    @classmethod
    def refresh(cls):
        if cls.window is None or not cls.window.winfo_exists() or cls.body is None:
            return

        is_running = timeScale != 0.0 or elapsedTime != 0.0
        cls.updating_values = True
        for (_, attribute), variable, entry in zip(cls.fields, cls.variables, cls.entries):
            value = getattr(cls.body, attribute)
            if attribute == 'dx':
                value -= centerPosX
            elif attribute == 'dy':
                value -= centerPosY
            if is_running:
                variable.set(format(value, '.6g') if isinstance(value, float) else str(value))
            entry.configure(state='readonly' if is_running else 'normal')
        cls.updating_values = False
        for slider in cls.sliders:
            slider.configure(state='disabled' if is_running else 'normal')

    @classmethod
    def show(cls, body):
        cls.body = body
        cls.variables = []
        cls.entries = []
        cls.sliders = []
        if cls.window is not None and cls.window.winfo_exists():
            cls.window.destroy()

        cls.window = tk.Toplevel(root)
        cls.window.title('Object properties')
        cls.window.attributes('-topmost', True)
        cls.window.resizable(False, False)

        for row, (name, attribute) in enumerate(cls.fields):
            tk.Label(cls.window, text=name).grid(row=row, column=0, padx=10, pady=5, sticky='w')
            property_value = getattr(body, attribute)
            if attribute == 'dx':
                property_value -= centerPosX
            elif attribute == 'dy':
                property_value -= centerPosY
            if isinstance(property_value, float) and property_value.is_integer():
                property_value = int(property_value)
            variable = tk.StringVar(value=str(property_value))
            cls.variables.append(variable)
            entry = tk.Entry(
                cls.window,
                textvariable=variable,
                width=20,
                validate='key',
                validatecommand=(
                    cls.window.register(
                        lambda proposed: (
                            all(char in '0123456789.-' for char in proposed)
                            and proposed.count('.') <= 1
                            and proposed.count('-') <= 1
                            and ('-' not in proposed or proposed.startswith('-'))
                        )
                    ),
                    '%P',
                ),
            )
            entry.grid(row=row, column=1, padx=10, pady=5)
            cls.entries.append(entry)

            def update_property(*_, variable=variable, attr=attribute):
                if cls.updating_values or timeScale != 0.0 or elapsedTime != 0.0:
                    return
                try:
                    number = float(variable.get())
                    if attr == 'r':
                        if number == 0:
                            variable.set(str(body.r))
                        else:
                            body.r = max(1, int(number))
                    elif attr == 'mass':
                        body.mass = max(0, number)
                    elif attr == 'dx':
                        body.dx = number + centerPosX
                    elif attr == 'dy':
                        body.dy = number + centerPosY
                    else:
                        setattr(body, attr, number)
                    cls.persist(body)
                except ValueError:
                    pass

            variable.trace_add('write', update_property)

        slider_width = 220
        slider_height = 22
        slider_canvases = []
        channel_colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255))

        def draw_channel_slider(canvas, index):
            canvas.delete('all')
            for value in range(256):
                color = tuple(component * value // 255 for component in channel_colors[index])
                x0 = value * slider_width // 256
                x1 = (value + 1) * slider_width // 256
                canvas.create_rectangle(
                    x0, 2, x1, slider_height - 2,
                    fill='#%02x%02x%02x' % color, outline=''
                )
            handle_x = round(body.color[index] * (slider_width - 1) / 255)
            canvas.create_line(handle_x, 0, handle_x, slider_height, fill='white', width=3)
            canvas.create_line(handle_x, 0, handle_x, slider_height, fill='black', width=1)

        def set_channel(event, index):
            if timeScale != 0.0 or elapsedTime != 0.0:
                return
            value = round(max(0, min(slider_width - 1, event.x)) * 255 / (slider_width - 1))
            color = list(body.color)
            color[index] = value
            body.color = tuple(color)
            cls.persist(body)
            for canvas_index, canvas in enumerate(slider_canvases):
                draw_channel_slider(canvas, canvas_index)

        for channel_index, channel_name in enumerate(('R', 'G', 'B')):
            tk.Label(cls.window, text=channel_name).grid(
                row=channel_index, column=2, padx=(15, 5), pady=5, sticky='w'
            )
            slider = tk.Canvas(
                cls.window, width=slider_width, height=slider_height,
                highlightthickness=0, cursor='hand2'
            )
            slider.grid(row=channel_index, column=3, padx=10, pady=5)
            slider_canvases.append(slider)
            cls.sliders.append(slider)
            draw_channel_slider(slider, channel_index)
            slider.bind('<Button-1>', lambda event, index=channel_index: set_channel(event, index))
            slider.bind('<B1-Motion>', lambda event, index=channel_index: set_channel(event, index))

        cls.window.bind('<Escape>', lambda _: cls.window.destroy())
        cls.window.protocol('WM_DELETE_WINDOW', cls.window.destroy)
        cls.window.focus_force()
        cls.refresh()


def create_Body():
    if timeScale != 0.0 or elapsedTime != 0.0:
        return

    mouse_x, mouse_y = pygame.mouse.get_pos()
    obj = Body(
        mouse_y - centerPosY,
        mouse_x - centerPosX,
        10,
        mass,
        v.copy(),
        [0.0, -9.81],
    )
    objects.append(obj)
    initial_objects.append(copy.deepcopy(obj))


running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_x, mouse_y = event.pos
            selected_body = None
            hit_body = False
            for obj in reversed(objects):
                if (mouse_x - obj.dx) ** 2 + (mouse_y - obj.dy) ** 2 <= obj.r ** 2:
                    hit_body = True
                    if timeScale == 0.0 and elapsedTime == 0.0:
                        selected_body = obj
                        dragging = True
                        dragOffset = (obj.dx - mouse_x, obj.dy - mouse_y)
                    break
            if not hit_body:
                create_Body()
        elif (
            event.type == pygame.MOUSEMOTION
            and dragging
            and selected_body is not None
            and timeScale == 0.0
            and elapsedTime == 0.0
        ):
            selected_body.dx = event.pos[0] + dragOffset[0]
            selected_body.dy = event.pos[1] + dragOffset[1]
            body_index = objects.index(selected_body)
            initial_body = initial_objects[body_index]
            initial_body.dx = selected_body.dx
            initial_body.dy = selected_body.dy
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            dragging = False
            selected_body = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            mouse_x, mouse_y = event.pos
            for obj in reversed(objects):
                if (mouse_x - obj.dx) ** 2 + (mouse_y - obj.dy) ** 2 <= obj.r ** 2:
                    selected_body = obj
                    Properties.show(obj)
                    break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                timeScale = 0.0 if timeScale != 0.0 else 1.0
                if timeScale != 0.0:
                    dragging = False
                    selected_body = None
            elif event.key == pygame.K_RIGHT:
                timeScale = 1.0
            elif event.key == pygame.K_LEFT:
                timeScale = -1.0
            elif event.key == pygame.K_r:
                elapsedTime = 0.0
                objects = copy.deepcopy(initial_objects)
                timeScale = 0.0
            elif event.key == pygame.K_l:
                FileHandler.load()
            elif event.key == pygame.K_s:
                FileHandler.save()
            elif event.key in (pygame.K_SPACE, pygame.K_n):
                create_Body()
        elif event.type == pygame.KEYUP and event.key in (pygame.K_RIGHT, pygame.K_LEFT):
            timeScale = 0.0

    screen.fill((10, 10, 10))

    dt = (clock.get_time() / 1000.0) * timeScale
    elapsedTime += dt

    for obj in objects:
        if dragging and obj is selected_body:
            pygame.draw.circle(screen, obj.color, (obj.dx, obj.dy), obj.r)
        else:
            obj.update(dt)

    Properties.refresh()

    if save_status:
        status_expired = (
            save_status in ('Saved!', 'Loaded!')
            and pygame.time.get_ticks() >= save_status_until
        )
        if status_expired:
            save_status = None
        else:
            status_surface = font.render(save_status, True, (255, 255, 255))
            screen.blit(status_surface, (10, windowRect.height - status_surface.get_height() - 10))
    pygame.display.flip()
    root.update()
    clock.tick(60)

pygame.quit()
sys.exit()